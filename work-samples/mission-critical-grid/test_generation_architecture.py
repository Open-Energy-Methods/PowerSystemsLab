import unittest
from generation_architecture import *
class Architecture(unittest.TestCase):
    def row(self,**kw):
        return dict(dict(n=3,rating_mw=2.5,derate=.95,link=.06,H=1.5,T=1.,R=.05,action='retain'),**kw)
    def test_static(self):
        a=static(self.row())
        self.assertTrue(a['pre']['pass_capacity'])
        self.assertFalse(a['post_full']['pass_reserve'])
        self.assertTrue(a['post_inhibit']['pass_reserve'])
    def test_fault(self):
        a=self.row();self.assertAlmostEqual(fault(a,3)['bus_ka']/fault(a,2)['bus_ka'],1.5)
        self.assertLess(fault(a,3)['remote_ka'],fault(a,3)['bus_ka'])
        self.assertLess(fault_check(a),1e-8)
    def test_pretrip_equilibrium(self):
        a=self.row();c=parameters([a]);y=initial(c);c['k']=c['n']
        P,Q=load(0,c);v,i,s,err,ok=network(y[:,3],P,Q,c);self.assertTrue(ok[0]);self.assertAlmostEqual(v[0],1)
        dy,_=rhs(y,P,Q,c);np.testing.assert_allclose(dy,0,atol=1e-10)
    def test_dynamic(self):
        a=self.row(n=4);z,_=simulate([a]);r=reference(a)
        self.assertIsNone(z[0]['stop_s']);self.assertLess(abs(z[0]['nadir']-r['nadir']),.005)
        json.dumps(z,allow_nan=False)
