import unittest
from multi_source_faults import Branch,Source,solve,published,campus
class MultiSource(unittest.TestCase):
    def test_published(self):
        d=published();self.assertLess(max(d['relative_errors'].values()),.005)
    def test_shared_impedance(self):
        b=[Branch('common',0,1,1j)]
        s=[Source('a',0,1j,100),Source('b',0,1j,100)]
        r=solve(2,b,s,1)
        self.assertAlmostEqual(abs(r['fault']),100/1.5)
        self.assertAlmostEqual(abs(r['sources']['a']),100/3)
    def test_converter_superposition(self):
        r=solve(2,[Branch('line',0,1,1j)],[Source('v',0,1j,100),Source('c',1,None,injection=-10j)],1)
        self.assertAlmostEqual(abs(r['fault']),60)
        self.assertAlmostEqual(abs(r['contributions']['c']),10)
    def test_resistive_fault(self):
        r=solve(1,[],[Source('v',0,1j,100)],0,1)
        self.assertAlmostEqual(abs(r['fault']),100/2**.5)
    def test_campus(self):
        r=campus()['rows'];self.assertEqual(len(r),48)
        self.assertTrue(all(x['fault_ka']<=x['scalar_contribution_sum_ka']+1e-10 for x in r))
