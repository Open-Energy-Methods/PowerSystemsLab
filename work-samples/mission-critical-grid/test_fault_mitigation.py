import unittest
from campus import inputs
from fault_mitigation import literature,config,OPTIONS,native_fault
from generator_recovery import anchors,interp,integral,run
class Mitigation(unittest.TestCase):
    def test_paper(self):
        r=literature();self.assertAlmostEqual(r['reactor_ohm'],9.333333333333334)
        self.assertLess(r['after_mva'],r['before_mva'])
        self.assertEqual(len(r['tap_no_load']),9)
    def test_config(self):
        a=inputs();b,t=config(a,OPTIONS['reactor_1_lv8'])
        self.assertEqual(t,-1);self.assertEqual(b['lv_transformer']['vk_percent'],8)
        self.assertAlmostEqual(b['mv_feeder']['x_ohm_per_km'],2.1)
        self.assertEqual(a['mv_feeder']['x_ohm_per_km'],.1)
    def test_tie(self):
        a=inputs();op=native_fault(a);cl=native_fault(a,True)
        self.assertAlmostEqual(cl[0]['native_ka']/op[0]['native_ka'],2,places=7)
    def test_curve_anchors(self):
        a=anchors();self.assertEqual(interp(a,10),17703)
        for t,i in a:self.assertAlmostEqual(interp(a,t),i,places=7)
        self.assertAlmostEqual(integral(a,.001),a[0][1]**2*.001)
        with self.assertRaises(ValueError):interp(a,11)
    def test_curve_energy(self):
        d=run()
        self.assertTrue(all(r['reading_band_ac_i2t'][0]<=r['oem_curve_ac_i2t']<=r['reading_band_ac_i2t'][1] for r in d['rows']))
        self.assertGreater(d['rows'][-1]['oem_curve_ac_i2t'],d['rows'][-1]['fixed_field_ac_i2t'])
