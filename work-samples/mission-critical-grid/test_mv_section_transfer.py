import unittest
import numpy as np
from scipy.integrate import quad
from mv_section_transfer import (
    cases, parameters, initial, schedule, network, simulate, reference,
    Z, TR, BAT, N, RATING, HORIZON, COOL_RAMP, VARIANTS, POLICIES)
from generation_architecture import P0,Q0,P1,Q1

class TransferTests(unittest.TestCase):
    def row(self, **kw):
        r=dict(delay=1.,ramp=3.,order='parallel',charge='resume',H=1.5,T=1.,R=.05,link=.06,derate=.95)
        r.update(kw);return r

    def test_grid(self):
        rows=cases()
        self.assertEqual(len(rows),2304)
        self.assertEqual(len({tuple(r.values()) for r in rows}),len(rows))

    def test_pre_event_equilibrium(self):
        c=parameters([self.row()])
        y=initial(c)
        s=np.array([[complex(P0,Q0)/2,0j]])
        a=network(y[:,3],s,c)
        self.assertTrue(a['ok'][0])
        self.assertAlmostEqual(a['mv'][0],1.,places=12)
        self.assertAlmostEqual(N*RATING*y[0,1],a['gp'][0].real,places=12)

    def test_break_before_make_and_final_load(self):
        for order in ('parallel','cool_first','ups_first'):
            for charge in ('inhibit','resume'):
                c=parameters([self.row(order=order,charge=charge)])
                s,connected,u,g=schedule(.9999,c)
                self.assertFalse(connected[0]);self.assertEqual(s[0,1],0j)
                s,connected,u,g=schedule(1.,c)
                self.assertTrue(connected[0])
                self.assertEqual(u[0],0.);self.assertEqual(g[0],0.)
                s,connected,u,g=schedule(HORIZON,c)
                self.assertTrue(connected[0]);self.assertEqual(u[0],1.);self.assertEqual(g[0],1.)
                self.assertAlmostEqual(s.sum(),complex(P0,Q0) if charge=='resume' else complex(P1,Q1),places=11)

    def test_deficit_integrals(self):
        for order in ('parallel','cool_first','ups_first'):
            for ramp in (0.,3.):
                c=parameters([self.row(order=order,ramp=ramp)])
                points=sorted(set([1.,float(c['ups_start'][0]),float(c['ups_start'][0]+ramp),float(c['cool_start'][0]),float(c['cool_start'][0]+COOL_RAMP)]))
                b=quad(lambda t:BAT*(1-schedule(t,c)[2][0])/3.6,0,20,points=points)[0]
                g=quad(lambda t:1-schedule(t,c)[3][0],0,20,points=points)[0]
                self.assertAlmostEqual(b,BAT*(c['ups_start'][0]+ramp/2)/3.6,places=11)
                self.assertAlmostEqual(g,c['cool_start'][0]+COOL_RAMP/2,places=11)

    def test_network_matches_symmetric_pr13(self):
        from mv_dynamic_resilience import network as prior
        r=self.row();c=parameters([r])
        s=np.array([[complex(P0,Q0)/2,complex(P0,Q0)/2]])
        e=np.array([1.04]);a=network(e,s,c)
        old=prior(e,s.sum(axis=1),dict(k=np.array([3]),s=np.array([2./.8]),link=np.array([r['link']]),zt=np.array([Z/2]),mva=np.array([TR])))
        self.assertTrue(a['ok'][0]);self.assertTrue(old['ok'][0])
        for x,y in [(a['mv'][0],old['mv'][0]),(a['lv'][0,0],old['v'][0]),(a['gp'][0],old['gp'][0]),(a['tr_i'][0,0],old['tr_i'][0]),(a['gen_i'][0],old['i'][0])]:
            self.assertAlmostEqual(x,y,places=11)

    def test_asymmetric_independent_complex_equations(self):
        from scipy.optimize import root
        c=parameters([self.row()]);s,_,_,_=schedule(2.5,c);e=1.04
        from coupled_generator import XM
        x=(XM+c['link'][0])/(3*2/.8)
        a=network(np.array([e]),s,c)
        def fun(z):
            v=z[:3]+1j*z[3:]
            i=s[0].conjugate()/v[1:].conjugate()
            eq=np.r_[v[0]+1j*x*sum(i)-e, v[1:]+Z*i-v[0]]
            return np.r_[eq.real,eq.imag]
        sol=root(fun,[1.,1.,1.,0.,0.,0.],tol=1e-11)
        self.assertTrue(sol.success)
        v=abs(sol.x[:3]+1j*sol.x[3:])
        self.assertTrue(np.allclose(v,np.r_[a['mv'][0],a['lv'][0]],atol=1e-10,rtol=0))

    def test_reference_and_swing(self):
        r=self.row(H=3.,T=.2)
        a,_=simulate([r])
        ref=reference(r)
        self.assertLess(abs(a[0]['nadir']-ref['nadir']),.01)
        self.assertLess(abs(a[0]['peak_hz']-ref['peak_hz']),.01)
        self.assertLess(a[0]['swing_error'],1e-8)
        self.assertLess(a[0]['network_error'],1e-8)

if __name__=='__main__':unittest.main()
