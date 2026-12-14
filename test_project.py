from fractions import Fraction
import unittest

from cases import small_graph
from engine import Order,Pool,SharedPoolRoute
from oracle import optimum
from solver import solve
from regression_cases import CASES


class RoutingTests(unittest.TestCase):
    def test_independent_optima(self):
        for seed,amount,routes,gas,opt in CASES:
            with self.subTest(seed=seed):
                book,o = small_graph(seed)
                self.assertEqual((o.amount,o.routes,o.gas),(amount,routes,gas))
                self.assertEqual(optimum(book.pools,book.reserves,o),opt)
                s = solve(book,o)
                self.assertEqual((s.lower,s.upper),(opt,opt))
                self.assertEqual(book.execute(o,s.split).net,opt)

    def test_interruption_bounds(self):
        for seed in range(60):
            book,o = small_graph(seed)
            opt = optimum(book.pools,book.reserves,o)
            s = solve(book,o,node_limit=1)
            self.assertLessEqual(s.lower,opt)
            self.assertGreaterEqual(s.upper,opt)

    def test_fractional_known_optimum(self):
        book = SharedPoolRoute([Pool(0,1,100,100,0)]*2)
        order = Order(0,1,100,((0,),(1,)),(2,2))
        exact = Fraction(200,3)-4
        tol = Fraction(1,100)
        s = solve(book,order,integer=False,tolerance=tol)
        self.assertLessEqual(s.lower,exact)
        self.assertGreaterEqual(s.upper,exact)
        self.assertLessEqual(s.gap,tol)

    def test_shared_quotes(self):
        book = SharedPoolRoute([Pool(0,1,100,100,0),Pool(1,2,100,100,0),Pool(1,2,100,100,0)])
        o = Order(0,2,60,((0,1),(0,2)),(0,0))
        self.assertEqual(book.execute(o,(30,30)).gross,30)
        self.assertEqual(book.reserves[0],(160,63))

    def test_gas_switch(self):
        book = SharedPoolRoute([Pool(0,1,100,100,0)]*2)
        for size,count in [(4,1),(100,2)]:
            s = solve(book,Order(0,1,size,((0,),(1,)),(2,2)))
            self.assertEqual(sum(x>0 for x in s.split),count)
