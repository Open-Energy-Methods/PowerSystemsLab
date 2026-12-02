import math
import unittest
from equipment_protection import current_a,inverse_time,run

class EquipmentProtection(unittest.TestCase):
    def test_base_current(self):
        self.assertAlmostEqual(current_a(40,20),1154.7005383792516)
        self.assertAlmostEqual(current_a(2.5,.4),3608.43918243516)
    def test_relay(self):
        self.assertTrue(math.isinf(inverse_time(2500,2500,.1)))
        self.assertAlmostEqual(inverse_time(10000,2500,.1),.497975611,places=8)
    def test_screens(self):
        r=run();self.assertEqual([x['passes_nameplate_only'] for x in r['mv_candidates']],[False,True,True])
        self.assertEqual([x['passes_initial_current_only'] for x in r['lv_fault_rating_screen']],[False,True,True])
        self.assertLess(r['ups_battery_500ms_to_rated_ratio'],1)
        self.assertAlmostEqual(r['generator']['fixed_field_integrated']['trip_s'],r['generator']['fine_dt_integrated']['trip_s'],places=5)
        self.assertAlmostEqual(r['generator']['fixed_field_integrated']['trip_s'],.535217,places=5)
        self.assertTrue(r['generic_relay_coordination'][0]['meets_assumed_0p3s'])
        self.assertFalse(r['generic_relay_coordination'][-1]['meets_assumed_0p3s'])
