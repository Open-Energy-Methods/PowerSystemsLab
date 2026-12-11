import unittest
import numpy as np
from coupled_generator import *
class CoupledGenerator(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(cases()),192)
    def test_equilibrium(self):
        c=params([cases()[0]]);y=initial(c);v,p,i,err,ok=network(y[:,:2],y[:,8:10],c['x'],c['link'],load(0,c))
        self.assertTrue(ok[0]);self.assertAlmostEqual(abs(v[0]),1.)
        np.testing.assert_allclose(p.real*S,[[.2,.2]],atol=1e-10)
        dy,_=rhs(0,y,c);np.testing.assert_allclose(dy,0,atol=1e-10)
    def test_network_balance(self):
        c=params([cases()[0]]);x=c['x'];s=np.array([1.2+.4j])
        v,p,i,err,ok=network(np.array([[.15,-.03]]),np.array([[1.1,1.05]]),x,c['link'],s)
        self.assertTrue(ok[0]);self.assertAlmostEqual(p.real.sum(),s[0].real)
        self.assertAlmostEqual(p.imag.sum()-np.sum(c['link']*abs(i)**2),s[0].imag)
    def test_load(self):
        c=params([cases()[0]])
        self.assertAlmostEqual(load(90,c)[0].real*S,4.7102078726227345)
    def test_reference(self):
        r=dict(H=1.5,T=1.,link=(.02,.06),ramp=20,cooling_pf=.9,pulse_mvar=.6,mode='voltage_and_share')
        a,_=simulate([r]);b=reference(r)
        self.assertIsNone(a[0]['stopped_s'])
        self.assertLess(abs(a[0]['min_v']-b['min_v']),.001)
        self.assertLess(abs(a[0]['nadir']-b['nadir']),.005)
