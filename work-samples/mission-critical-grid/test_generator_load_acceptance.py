import unittest
import numpy as np
from generator_load_acceptance import equilibrium,simulate
class LoadAcceptance(unittest.TestCase):
    def test_equal_droop(self):
        w,p=equilibrium(np.array([.2,.2]),np.array([2.5,2.5]),np.array([.05,.05]),2.4)
        self.assertAlmostEqual(w,-.02);np.testing.assert_allclose(p,[1.2,1.2])
    def test_unequal_droop(self):
        w,p=equilibrium(np.array([.2,.2]),np.array([2.5,2.5]),np.array([.03,.05]),2.4)
        self.assertAlmostEqual(w,-.015);np.testing.assert_allclose(p,[1.45,.95])
    def test_transient(self):
        a=simulate(2,2,[.03,.03],1.5,.6,False);b=simulate(2,2,[.03,.03],1.5,.6,True)
        self.assertAlmostEqual(a['target_mw'],b['target_mw'])
        self.assertGreater(b['nadir_hz'],a['nadir_hz'])
        self.assertLess(a['max_frequency_difference_hz'],.002)
    def test_infeasible(self):
        with self.assertRaises(ValueError):simulate(1,2,[.03],1.5,.6,False)
