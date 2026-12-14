"""Ordered execution against a shared reserve map. Pool id is its tuple index."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Pool:
    a: int
    b: int
    x: int
    y: int
    fee: int = 30

    def __post_init__(self):
        if self.a == self.b or min(self.x,self.y) <= 0 or not 0 <= self.fee < 10000:
            raise ValueError("invalid pool")

    def direction(self, token):
        if token == self.a:
            return self.b,False
        if token == self.b:
            return self.a,True
        raise ValueError("route is disconnected")


def quote(amount, x, y, fee, integral):
    adjusted = amount*(10000-fee)
    denominator = 10000*x+adjusted
    if integral:
        return adjusted*y//denominator
    from fractions import Fraction
    return Fraction(adjusted*y,denominator)


@dataclass(frozen=True)
class Order:
    source: int
    target: int
    amount: int
    routes: tuple
    gas: tuple

    def validate(self,pools):
        if self.amount <= 0 or self.source == self.target or not self.routes:
            raise ValueError("invalid order")
        if len(self.routes) != len(self.gas) or any(g < 0 for g in self.gas):
            raise ValueError("invalid gas schedule")
        if len(set(self.routes)) != len(self.routes):
            raise ValueError("duplicate route")
        for route in self.routes:
            token = self.source
            visited = {token}
            for key in route:
                if not 0 <= key < len(pools):
                    raise ValueError("unknown pool")
                token,_ = pools[key].direction(token)
                if token in visited:
                    raise ValueError("route contains a cycle")
                visited.add(token)
            if token != self.target:
                raise ValueError("wrong destination")


@dataclass
class Fill:
    gross: object
    gas: int
    reserves: dict

    @property
    def net(self):
        return self.gross-self.gas


class SharedPoolRoute:
    def __init__(self,pools):
        self.pools = tuple(pools)
        self.reserves = [(p.x,p.y) for p in pools]
        self.wallet = {}
        self.gas_account = {}

    def simulate(self,order,split,integral=True):
        if len(split)!=len(order.routes) or sum(split)!=order.amount or min(split)<0:
            raise ValueError("invalid allocation")
        if integral and any(type(v) is not int for v in split):
            raise ValueError("integer execution requires integer amounts")
        changed = {}
        total = gas = 0
        for size,path,cost in zip(split,order.routes,order.gas):
            if size == 0:
                continue
            gas += cost
            token = order.source
            for key in path:
                pool = self.pools[key]
                token,reverse = pool.direction(token)
                a,b = changed.get(key,self.reserves[key])
                x,y = (b,a) if reverse else (a,b)
                out = quote(size,x,y,pool.fee,integral)
                new = (x+size,y-out)
                changed[key] = new[::-1] if reverse else new
                size = out
            total += size
        return Fill(total,gas,changed)

    def execute(self,order,split):
        order.validate(self.pools)
        fill = self.simulate(order,split)
        delta = {order.source:-order.amount, order.target:fill.gross}
        for key,(x,y) in fill.reserves.items():
            old_x,old_y = self.reserves[key]
            p = self.pools[key]
            delta[p.a] = delta.get(p.a,0)+x-old_x
            delta[p.b] = delta.get(p.b,0)+y-old_y
            if x*y < old_x*old_y or min(x,y)<=0:
                raise ArithmeticError("invalid reserve update")
        if any(delta.values()):
            raise ArithmeticError("token conservation failed")
        for key,pair in fill.reserves.items():
            self.reserves[key] = pair
        self.wallet[order.source] = self.wallet.get(order.source,0)-order.amount
        self.wallet[order.target] = self.wallet.get(order.target,0)+fill.net
        self.gas_account[order.target] = self.gas_account.get(order.target,0)+fill.gas
        return fill
