import unittest
import numpy as np
from generator_restoration import cases,parameters,loads,initial,rhs,simulate,demand_components,compare_reference

class Restoration(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(cases()),432)
    def test_initial_balance(self):
        c=parameters([cases()[0]])
        y=initial(1)
        self.assertAlmostEqual(rhs(0,y,c)[0,0],0)
        np.testing.assert_allclose(rhs(0,y,c)[0,1:5],0,atol=1e-12)
    def test_loads(self):
        r=dict(H=1.5,T=1.,droop=(.03,.05),mode='frequency_and_share',ramp=10,charge_delay=10)
        c=parameters([r]);u,v,b=demand_components()
        self.assertAlmostEqual(loads(0,c)[0][0],.4)
        self.assertAlmostEqual(loads(8,c)[0][0],.4+v+u/2)
        self.assertAlmostEqual(loads(25,c)[0][0],.4+v+u+.36/.95)
        self.assertAlmostEqual(loads(13,c)[1][0],0.)
    def test_restore_and_share(self):
        rows=[dict(H=1.5,T=.6,droop=(.03,.05),mode=m,ramp=10,charge_delay=10) for m in ('droop','frequency_and_share')]
        r,_=simulate(rows)
        self.assertGreater(abs(r[0]['final_hz']-50),.05)
        self.assertLess(abs(r[1]['final_hz']-50),.05)
        self.assertLess(r[1]['final_share_spread_pu'],.01)
        self.assertAlmostEqual(r[0]['battery_kwh'],r[1]['battery_kwh'])
        self.assertEqual(len(compare_reference(rows,r)),2)
