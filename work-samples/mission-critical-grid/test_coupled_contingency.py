import unittest
import numpy as np
from coupled_contingency import *
class CoupledContingency(unittest.TestCase):
    def row(self,**kwargs):
        return dict(dict(H=1.5,T=1.,survivor=1,cap=2.5,delay=.02,policy='direct_priority',model='pq'),**kwargs)
    def test_pretrip(self):
        e,p,i=pretrip((.02,.06))
        np.testing.assert_allclose(p.real*S,[INITIAL/2]*2,atol=1e-10)
        self.assertAlmostEqual(p[0].imag,p[1].imag)
    def test_grid(self):
        self.assertEqual(len(cases()),576)
    def test_algebraic(self):
        rows=[self.row(model=m) for m in MODELS];c=parameters(rows);y=initial(c)
        v,p,q,i,b,it,err,ok=algebraic(y[:,3],schedule(0,c),c)
        self.assertTrue(all(ok));self.assertLess(max(err),1e-8)
        self.assertAlmostEqual(p[0]*S,INITIAL)
        self.assertGreater(v[2],v[0]);self.assertGreater(b[2],0)
        self.assertLess(i[2],i[0])
    def test_switch(self):
        c=parameters([self.row(policy='bridge15')]);s=schedule(.02,c)
        self.assertAlmostEqual(s[0][0],1.195)
        self.assertEqual(s[2][0],2)
        self.assertEqual(schedule(15.02,c)[2][0],1)
    def test_dynamic(self):
        rows=[self.row(),self.row(model=MODELS[-1],policy='bridge15')]
        a,_=simulate(rows);self.assertTrue(all(x['stopped_s'] is None for x in a))
        self.assertTrue(all(not x['strict_pass'] for x in a))
        self.assertGreater(a[0]['first_current_pu'],1)
        self.assertLess(a[1]['first_current_pu'],a[0]['first_current_pu'])
        q=reference(rows[0]);self.assertLess(abs(q['nadir']-a[0]['nadir']),.005)
        json.dumps(a,allow_nan=False)
