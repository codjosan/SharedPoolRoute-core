"""Subset search with outward interval bounds for fixed-order reserve transitions."""
from dataclasses import dataclass
from fractions import Fraction
from heapq import heappush,heappop
from itertools import combinations,count
from engine import quote


@dataclass(frozen=True)
class Solution:
    split: tuple
    lower: object
    upper: object
    nodes: int

    @property
    def gap(self):
        return self.upper-self.lower


def upper_bound(engine,order,active,lo,hi,integer):
    # Each oriented output increases with input and output reserve, decreases
    # with input reserve. Propagate enclosures even when a later hop reverses.
    boxes = {}
    gross = 0
    for j in active:
        low,high = lo[j],hi[j]
        token = order.source
        for k in order.routes[j]:
            p = engine.pools[k]
            token,rev = p.direction(token)
            if k in boxes:
                a,b = boxes[k]
            else:
                x,y = engine.reserves[k]
                a,b = (x,x),(y,y)
            x,y = (b,a) if rev else (a,b)
            out_lo = quote(low,x[1],y[0],p.fee,integer)
            out_hi = min(y[1],quote(high,x[0],y[1],p.fee,integer))
            # Positive lower reserve after a swap is bounded directly using
            # y' = y*x/(x+adjusted); retained fee only affects the input leg.
            y_floor = Fraction(y[0]*10000*x[0],10000*x[0]+high*(10000-p.fee))
            if integer:
                y_floor = -(-y_floor.numerator//y_floor.denominator)
            new = ((x[0]+low,x[1]+high),(y_floor,y[1]-out_lo))
            boxes[k] = new[::-1] if rev else new
            low,high = out_lo,out_hi
        gross += high
    return gross-sum(order.gas[j] for j in active)


def solve(engine,order,integer=True,node_limit=10000,tolerance=0):
    order.validate(engine.pools)
    n = len(order.routes)
    if n>8 or node_limit<0 or tolerance<0:
        raise ValueError("maximum eight routes; nonnegative budget and tolerance required")
    A = order.amount if integer else Fraction(order.amount)
    best = None
    winner = None
    heap = []
    serial = count()

    def consider(allocation):
        nonlocal best,winner
        value = engine.simulate(order,allocation,integer).net
        if best is None or value>best:
            best,winner = value,tuple(allocation)

    def offer(active,lo,hi):
        sl,sh = sum(lo),sum(hi)
        if sl>A or sh<A:
            return
        low = [max(l,A-sh+h) for l,h in zip(lo,hi)]
        high = [min(h,A-sl+l) for l,h in zip(lo,hi)]
        trial = low.copy()
        remainder = A-sum(trial)
        for j in active:
            add = min(remainder,high[j]-low[j])
            trial[j] += add
            remainder -= add
        consider(trial)
        if low==high:
            return
        bound = upper_bound(engine,order,active,low,high,integer)
        if bound>best:
            heappush(heap,(-bound,next(serial),active,low,high))

    for k in range(1,n+1):
        for active in combinations(range(n),k):
            low = [int(integer and j in active) for j in range(n)]
            high = [A if j in active else 0 for j in range(n)]
            offer(active,low,high)
    nodes = 0
    while heap and -heap[0][0]>best+tolerance and nodes<node_limit:
        _,_,active,lo,hi = heappop(heap)
        j = max(active,key=lambda i:hi[i]-lo[i])
        mid = (lo[j]+hi[j])//2 if integer else (lo[j]+hi[j])/2
        left,right = hi.copy(),lo.copy()
        left[j],right[j] = mid,mid+int(integer)
        offer(active,lo,left)
        offer(active,right,hi)
        nodes += 1
    return Solution(winner,best,max(best,-heap[0][0]) if heap else best,nodes)
