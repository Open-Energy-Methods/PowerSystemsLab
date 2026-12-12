import unittest
from mv_dynamic_resilience import *
class MVResilience(unittest.TestCase):
    def row(self):return dict(n=5,r=1.5,mva=3.15,vk=10.,link=.06,derate=.95,H=1.5,T=1.,R=.05,action='inhibit80')
    def test_initial(self):
        c=parameters([self.row()]);y=initial(c);c['k']=c['n']
        a=network(y[:,3],load(0,c),c)
        v,send,i=transformer_pf(complex(P0,Q0)/2,tz(3.15,10),1.)
        self.assertAlmostEqual(a['v'][0],v)
        self.assertAlmostEqual(a['gp'][0].real,2*send.real)
        dy,_=rhs(y,load(0,c),c);np.testing.assert_allclose(dy,0,atol=1e-10)
    def test_reference(self):
        r=self.row();a,_=simulate([r]);b=reference(r)
        self.assertLess(abs(a[0]['nadir']-b['nadir']),.005)
        self.assertLess(abs(a[0]['final']['lv']-b['final_lv']),.001)
        json.dumps(a,allow_nan=False)
    def test_topology(self):
        def f(kind,n,r,event):return restore(kind,n,r,.95,.06,3.15,8.,'retain',event)
        self.assertEqual(f('common_radial',5,1.5,('tr',0))['served_blocks'],1)
        self.assertTrue(f('common_spare',5,1.5,('tr',0))['restored_all'])
        self.assertEqual(f('common_spare',5,1.5,('mv',0))['served_blocks'],0)
        self.assertFalse(f('dual_section',5,1.5,('mv',0))['restored_all'])
        self.assertTrue(f('dual_section',6,2,('mv',0))['restored_all'])
        self.assertFalse(f('dual_section',6,2,('lv',0))['restored_all'])
    def test_grid(self):self.assertEqual(len(cases()),1152)
