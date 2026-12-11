import unittest
from generator_contingency import *
class Contingency(unittest.TestCase):
    def test_capacity(self):
        self.assertAlmostEqual(INITIAL,4.7102078726227345)
        self.assertGreater(plan('charge_only',2.5)[0],2.5)
        self.assertGreater(plan('battery_only',2.5)[0],2.5)
        self.assertLess(END,2.5*.95)
        self.assertGreater(END,2.375*.95)
    def test_bridge(self):
        pl,bat,it,t=plan('bridge15',2.5)
        self.assertAlmostEqual(pl,2.375)
        self.assertGreater(bat,BAT);self.assertEqual(it,3.);self.assertEqual(t,15)
    def test_uf(self):
        self.assertGreater(uf_cross(3.,.6,.03,2.5),uf_cross(1.5,.6,.03,2.5))
    def test_direct_and_bridge(self):
        r=dict(H=1.5,T=.6,R=.03,capacity_mw=2.5,trigger='trip',delay_s=.02,action_s=.02,uf_cross_s=.05)
        a,_=simulate([dict(r,policy='direct_priority'),dict(r,policy='bridge15')])
        self.assertTrue(all(x['stopped_s'] is None for x in a))
        json.dumps(a,allow_nan=False)
        self.assertGreater(a[1]['battery_kwh'],0)
        self.assertLess(a[1]['unserved_it_kwh'],a[0]['unserved_it_kwh'])
        self.assertAlmostEqual(a[1]['battery_kwh'],plan('bridge15',2.5)[1]*15/3.6,places=7)
