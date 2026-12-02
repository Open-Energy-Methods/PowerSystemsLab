import unittest
from campus import inputs
from literature_sensitivity import equipment,path_demand,static_screen

class EquipmentTests(unittest.TestCase):
    def test_exact_points(self):
        a=inputs(); self.assertAlmostEqual(path_demand(a,.5)[2],.75/.963-.75)
        self.assertAlmostEqual(path_demand(a,1.)[2],1.5/.952-1.5)
        self.assertEqual(path_demand(a,0),(0,0,0))
        with self.assertRaises(ValueError):path_demand(a,.6)
    def test_static(self):
        s=static_screen(inputs())
        self.assertFalse(s['mv_full_rating_screen_pass'])
        self.assertAlmostEqual(s['mv_required_a'],1154.7005383792516)
        self.assertAlmostEqual(s['one_full_ups_loss_mw']-s['original_ups_loss_mw'],.4678159923763303)
        self.assertAlmostEqual(s['alternator_rebased_xdpp'],.12658227848101264)
        self.assertAlmostEqual(s['ideal_initial_ka'],35.63333692654722)
    def test_fault_table_not_waveform(self):
        e=equipment()['ups']['inverter_3ph_bypass_unavailable']
        self.assertEqual(len(e['time_ms']),len(e['battery_a']))
        self.assertEqual(e['battery_a'][-1],2160)
