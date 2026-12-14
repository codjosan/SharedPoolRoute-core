from fractions import Fraction

from engine import Order,Pool,SharedPoolRoute
from solver import solve


def main():
    book = SharedPoolRoute([Pool(0,1,100,100,0),Pool(0,1,100,100,0)])
    for size in (4,100):
        order = Order(0,1,size,((0,),(1,)),(2,2))
        result = solve(book,order)
        print(f"order {size}: split {result.split}, net {result.lower}, gap {result.gap}")
    shared = SharedPoolRoute([Pool(0,1,100,100,0),Pool(1,2,100,100,0),Pool(1,2,100,100,0)])
    o = Order(0,2,60,((0,1),(0,2)),(0,0))
    joint = shared.simulate(o,(30,30)).gross
    isolated = sum(shared.simulate(Order(0,2,30,(r,),(0,)),(30,)).gross for r in o.routes)
    print(f"independent {isolated}, shared {joint}, overstatement {isolated-joint}")
    r = solve(shared,o,integer=False,node_limit=300,tolerance=Fraction(1,100))
    print(f"continuous net interval [{float(r.lower):.8f}, {float(r.upper):.8f}]")


if __name__=="__main__":
    main()
