"""Independent exhaustive integer reference for small graphs."""
def allocations(total,n):
    if n==1:
        yield (total,)
        return
    for first in range(total+1):
        for rest in allocations(total-first,n-1):
            yield (first,*rest)


def net(pools,reserves,order,allocation):
    state = [list(pair) for pair in reserves]
    total = 0
    for route,fee,size in zip(order.routes,order.gas,allocation):
        if size==0:
            continue
        token = order.source
        for k in route:
            p = pools[k]
            side = int(token==p.b)
            token = (p.b,p.a)[side]
            incoming,available = state[k][side],state[k][1-side]
            new_output_reserve = -(-(available*incoming*10000)//
                                    (incoming*10000+size*(10000-p.fee)))
            state[k][side] += size
            state[k][1-side] = new_output_reserve
            size = available-new_output_reserve
        total += size-fee
    return total


def optimum(pools,reserves,order):
    return max(net(pools,reserves,order,a) for a in allocations(order.amount,len(order.routes)))
