import unittest
from sectionalised_generation import *
class Sectionalised(unittest.TestCase):
    def test_open(self):
        d=lv_pf((3,1),1.5,.02,.95,'inhibit',None)
        self.assertFalse(d['pass_pf']);self.assertTrue(d['flags']['active'])
    def test_tied(self):
        d=lv_pf((3,1),1.5,.02,.95,'inhibit',.002)
        self.assertAlmostEqual(d['units'][0]['p_mw'],d['units'][1]['p_mw'],places=9)
        self.assertGreater(d['tie_current_a'],0);self.assertGreater(d['tie_loss_kw'],0)
    def test_fault(self):
        a=lv_fault((3,2),1.5,.02,None);b=lv_fault((3,2),1.5,.02,.002)
        self.assertGreater(b[0]['initial_ka'],a[0]['initial_ka'])
        self.assertGreater(b[1]['initial_ka'],a[1]['initial_ka'])
        self.assertLess(max(x['initial_ka'] for x in b),abs(E/(genz(1.5,.02)/5))/1000)
    def test_mv(self):
        x=mv_fault(5,1.5,.02,3.15,6,11)
        y=mv_fault(5,1.5,.02,3.15,10,20)
        self.assertLess(y['lv_bus_ka'],x['lv_bus_ka'])
        self.assertAlmostEqual(x['mv_bus_ka']/y['mv_bus_ka'],20/11)
        v,s,i=transformer_pf(loads('retain'),tz(3.15,8),1)
        self.assertLess(v,1);self.assertGreater(s.real,loads('retain').real)
    def test_native(self):
        self.assertEqual(len(native_checks()),30)
