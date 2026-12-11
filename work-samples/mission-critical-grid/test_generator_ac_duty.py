import unittest
from generator_ac_duty import run,ac,energy
from literature_sensitivity import equipment

class GeneratorACDuty(unittest.TestCase):
    def test_fixed_field(self):
        r=run();self.assertAlmostEqual(r['initial_a']/1000,35.63333692654722,places=7)
        self.assertAlmostEqual(r['ac_at_50ms_a']/1000,21.392621830813155,places=7)
        self.assertAlmostEqual(r['rows'][2]['ac_i2t_a2s']/1e6,91.52116238441356,places=7)
        self.assertTrue(all(x['midpoint_relative_error']<1e-7 for x in r['rows']))
        self.assertGreater(r['oem_separately_excited_sustained_a'],r['rows'][2]['ac_at_end_a'])
    def test_invalid(self):
        m=equipment()['alternator']
        with self.assertRaises(ValueError):energy(m,0)
        with self.assertRaises(ValueError):ac(m,-1)
