import argparse
import hashlib
import json
import random
from pathlib import Path
from time import perf_counter

from engine import Order,Pool,SharedPoolRoute
from solver import solve


def market(seed):
    rng = random.Random(seed)
    edges = [(i,(i+d)%24) for d in (1,2) for i in range(24)]
    edges += [(i,i+12) for i in range(12)]
    pools = [Pool(a,b,rng.randint(500,2000),rng.randint(500,2000)) for a,b in edges]
    return SharedPoolRoute(pools), {frozenset(edge):i for i,edge in enumerate(edges)}


def orders(seed,count,edges):
    rng = random.Random(seed+1)
    for _ in range(count):
        a = rng.randrange(24)
        step = rng.choice((-1,1))
        b,c,d = ((a+k*step)%24 for k in (1,2,3))
        def path(*tokens):
            return tuple(edges[frozenset(pair)] for pair in zip(tokens,tokens[1:]))
        # Half the graph orders visit a diameter pool.
        if rng.randrange(2):
            other = (a+12)%24
            d = (other+step)%24
            routes = (path(a,other,d),path(a,b,(b+12)%24))
        else:
            routes = (path(a,b,d),path(a,b,c,d))
        yield Order(a,d,rng.randint(4,24),routes,(1,2))


def benchmark(seed,count,output):
    book,edges = market(seed)
    digest = hashlib.sha256()
    gaps = []
    start = perf_counter()
    for seq,o in enumerate(orders(seed,count,edges)):
        answer = solve(book,o)
        fill = book.execute(o,answer.split)
        row = [seq,list(answer.split),fill.net,answer.upper,answer.gap,sorted(fill.reserves.items())]
        data = json.dumps(row,separators=(",",":")).encode()+b"\n"
        digest.update(data)
        if output:
            output.write(data)
        gaps.append(answer.gap)
    totals = {t:book.wallet.get(t,0)+book.gas_account.get(t,0) for t in range(24)}
    for p,(x,y) in zip(book.pools,book.reserves):
        totals[p.a] += x-p.x
        totals[p.b] += y-p.y
    if any(totals.values()):
        raise ArithmeticError("unbalanced closing ledger")
    return dict(orders=count,seed=seed,digest=digest.hexdigest(),maximum_gap=max(gaps,default=0),
                seconds=round(perf_counter()-start,3))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--orders",type=int,default=20000)
    parser.add_argument("--seed",type=int,default=872)
    parser.add_argument("--ledger",type=Path)
    args = parser.parse_args()
    if args.orders<0:
        parser.error("orders must be nonnegative")
    if args.ledger:
        with args.ledger.open("wb") as stream:
            result = benchmark(args.seed,args.orders,stream)
    else:
        result = benchmark(args.seed,args.orders,None)
    print(json.dumps(result))
