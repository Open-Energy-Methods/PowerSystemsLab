import unittest
import numpy as np
from grounding import fault,direct_phase,phase,sequence,driving_point
from grounding_study import sensitivity
from campus import inputs

class Grounding(unittest.TestCase):
    def test_roundtrip(self):
        x=np.array([1+2j,3-4j,-2j]);np.testing.assert_allclose(sequence(phase(x)),x,atol=1e-12)
    def test_equal_sequence(self):
        z=.1+.4j;e=230
        a=fault(e,z,z,z,'ABC');b=fault(e,z,z,z,'BC');g=fault(e,z,z,z,'AG')
        self.assertAlmostEqual(max(abs(b['abc']))/max(abs(a['abc'])),np.sqrt(3)/2)
        self.assertAlmostEqual(abs(g['abc'][0]),abs(a['abc'][0]))
        self.assertLess(abs(g['abc'][1])+abs(g['abc'][2]),1e-9)
    def test_open_neutral(self):
        z=.1+.4j
        self.assertEqual(abs(fault(230,None,z,z,'AG')['ground']),0)
        np.testing.assert_allclose(fault(230,None,z,z,'BCG')['abc'],fault(230,None,z,z,'BC')['abc'])
    def test_boundary_constraints(self):
        for kind in ('ABC','BC','AG','BCG'):
            for zf in (0,.05+.03j):
                r=fault(230,.3+.2j,.1+.4j,.2+.3j,kind,zf)
                np.testing.assert_allclose(r['abc'],direct_phase(230,.3+.2j,.1+.4j,.2+.3j,kind,zf),atol=1e-9)
    def test_local_delta_block(self):
        # HV zero path excluded; LV shunt independent of upstream zero sequence.
        for h in (.1+1j,.8+5j):
            self.assertAlmostEqual(driving_point(2,[],[(0,h),(1,.02+.1j)],1),.02+.1j)
        self.assertIsNone(driving_point(2,[],[(0,1j)],1))
    def test_parallel_returns(self):
        self.assertAlmostEqual(driving_point(2,[(0,1,1j)],[(0,1j),(1,2j)],1),1j)
    def test_sensitivity(self):
        rows=sensitivity(inputs());self.assertEqual(len(rows),112)
        for level in ('feeder','lv'):
            x=[r['ground_a'] for r in rows if r['level']==level and r['case']=='min' and r['fault']=='AG' and r['rf_ohm']==0]
            self.assertTrue(all(a>b for a,b in zip(x,x[1:])))

