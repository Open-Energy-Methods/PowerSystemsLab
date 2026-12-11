import math
import unittest
from ct_differential import im,step,phasor,differential,simulate,harmonic_cases
class CTDifferential(unittest.TestCase):
    def test_continuity(self):
        for sign in (-1,1):
            self.assertAlmostEqual(im(sign*.2,.2),sign*.02)
            self.assertAlmostEqual(im(sign*(.2+1e-10),.2),sign*.02,places=6)
    def test_implicit_balance(self):
        for u in (-200,-1,0,1,200):
            x,s=step(.19,u,1.,.2,.001)
            self.assertAlmostEqual(x-.19,.001*s,places=10)
            self.assertAlmostEqual(s+im(x,.2),u,places=10)
    def test_phasor(self):
        h=.000025;n=round(.02/h)
        v=[math.sqrt(2)*17*math.sin(2*math.pi*50*h*j) for j in range(n)]
        self.assertAlmostEqual(abs(phasor(v,h)),17,places=10)
        self.assertLess(abs(phasor(v,h,2)),1e-10)
    def test_ideal_differential(self):
        self.assertFalse(differential(10+2j,-10-2j,.3)['asserted'])
        self.assertTrue(differential(10+2j,0,.3)['asserted'])
    def test_burden_effect(self):
        a=simulate(57415,.01954,.1,1.,0.,0.)
        b=simulate(57415,.01954,1.,.2,-.6,math.pi/2)
        self.assertIsNone(a['saturation_ms'])
        self.assertIsNotNone(b['saturation_ms'])
        self.assertGreater(b['max_ratio'],a['max_ratio'])
    def test_harmonic_tradeoff(self):
        a=harmonic_cases()
        self.assertEqual([x['asserted_after_block'] for x in a],[True,True,False,False])
        self.assertAlmostEqual(a[1]['h2_ratio'],.05,places=10)
