"""Three competing paths on small graphs; two paths traverse the common pool in opposite directions."""
import random
from engine import Pool,Order,SharedPoolRoute


def small_graph(seed):
    rng = random.Random(seed)
    pairs = ((0,1),(1,2),(2,3),(0,2),(1,3),(0,3))
    pools = [Pool(a,b,rng.randrange(8,120),rng.randrange(8,120),rng.choice((0,30,100)))
             for a,b in pairs]
    order = Order(0,3,rng.randrange(4,22),((0,1,2),(3,1,4),(5,)),tuple(rng.randrange(4) for _ in range(3)))
    return SharedPoolRoute(pools),order
