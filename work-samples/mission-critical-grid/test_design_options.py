import unittest
from campus import inputs
from design_options import configure,OPTIONS
from utility_fault_screen import independent

class DesignOptions(unittest.TestCase):
    def test_isolation(self):
        a=inputs();b,t=configure(a,OPTIONS['boost_hv50_lv315'])
        self.assertEqual((b['hv_transformer']['mva'],b['lv_transformer']['mva'],t),(50,3.15,-1))
        self.assertEqual((a['hv_transformer']['mva'],a['lv_transformer']['mva']),(40,2.5))
    def test_fault_tradeoff(self):
        a=inputs()
        for name in ('hv_50_mva','hv_10pct_z','lv_3p15_mva'):
            b,_=configure(a,OPTIONS[name])
            self.assertGreater(independent(b,'lv','max'),independent(a,'lv','max'))
    def test_unknown_option(self):
        with self.assertRaises(ValueError):configure(inputs(),{'unexpected':1})
