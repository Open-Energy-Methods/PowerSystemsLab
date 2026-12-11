import math
import unittest
import numpy as np
from ac_solver import Branch,assemble,solve,injections,evaluate,jacobian,branch_power
from cases import two_bus,three_bus
from published import ct158_case,eaton,cable

class AC(unittest.TestCase):
    def test_two_bus_analytic(self):
        b,r=two_bus();v=r['voltage'];s=r['injection']*100
        self.assertAlmostEqual(abs(v[1]),.9950630645714081,places=9)
        self.assertAlmostEqual(np.angle(v[1],deg=True),-.2879014540033181,places=8)
        self.assertAlmostEqual(s[0].real,2.005857695355921,places=8)
        self.assertAlmostEqual(s[0].imag,.8140584688542095,places=8)
        self.assertLess(r['residual'],1e-10)

    def test_jacobian(self):
        b,r=three_bus(); y=assemble(3,b);v=r['voltage']; ns=np.array([1,2]);pq=np.array([2])
        x=np.r_[np.angle(v)[ns],abs(v)[pq]]
        def f(x):
            a=np.angle(v);m=abs(v);a[ns]=x[:2];m[pq]=x[2:]
            return evaluate(y,m*np.exp(1j*a),ns,pq)
        h=1e-6; eye=np.eye(3)
        fd=np.column_stack([(f(x+h*d)-f(x-h*d))/(2*h) for d in eye])
        np.testing.assert_allclose(jacobian(y,v,ns,pq),fd,atol=2e-8,rtol=1e-7)

    def test_tap_shunt_manufactured(self):
        # Independent terminal circuit currents, not Ybus stamping, generate exact injections.
        b=Branch(0,1,.02,.1,.04,1.05*np.exp(1j*.08))
        w=np.array([1.02+0j,.96*np.exp(-1j*.12)])
        u=w[0]/b.tap; i=(u-w[1])/complex(b.r,b.x)
        i0=(i+1j*b.b/2*u)/b.tap.conjugate()
        i1=-i+1j*b.b/2*w[1]
        sh=np.array([0j,.01+.03j])
        expected=w*np.conj(np.array([i0,i1])+sh*w)
        y=assemble(2,[b],sh)
        np.testing.assert_allclose(injections(y,w),expected,atol=1e-12)
        r=solve(y,['SLACK','PQ'],expected.real,expected.imag,[1.02,1])
        np.testing.assert_allclose(r['voltage'],w,atol=1e-9)
        np.testing.assert_allclose(branch_power(b,w),w*np.conj([i0,i1]),atol=1e-12)

    def test_balance(self):
        b,r=three_bus();v=r['voltage'];s=r['injection']
        total=sum(sum(branch_power(br,v)) for br in b)
        self.assertAlmostEqual(abs(s.sum()-total),0,places=10)
        self.assertAlmostEqual(abs(v[1]),1.01)
        self.assertAlmostEqual(s[1].real,.1)
        self.assertAlmostEqual(s[2].imag,-.1)
        self.assertGreater(total.real,0)

    def test_island_rejected(self):
        with self.assertRaisesRegex(ValueError,'island'):
            solve(assemble(3,[Branch(0,1,.1,.2)]),['SLACK','PQ','PQ'],[0,-.1,0],[0,0,0],[1,1,1])

    def test_invalid_branch(self):
        with self.assertRaises(ValueError): Branch(0,1,0,0).stamp()

    def test_nonconvergence(self):
        with self.assertRaises(RuntimeError):
            solve(assemble(2,[Branch(0,1,.5,1)]),['SLACK','PQ'],[0,-10],[0,-10],[1,1],max_iter=2)

class Historical(unittest.TestCase):
    def test_ct158_eight_targets(self):
        for closed,ref in [(False,(17.25,39.45,1.104,.773)),(True,(13.05,27.2,1.460,1.072))]:
            r=ct158_case(closed,1.1); alt=ct158_case(closed,1)
            for x,y in zip(r,ref): self.assertLess(abs(x-y)/y,.01)
            np.testing.assert_allclose(np.array(r[2:]),np.array(alt[2:])*1.1,rtol=1e-12)
            np.testing.assert_allclose(r[:2],alt[:2])

    def test_eaton_scalar(self):
        a=eaton()
        for k,v in [('rounded_f1_ka',23.720),('rounded_f2_ka',15.480),('direct_f1_ka',23.720),('direct_f2_ka',15.480)]:
            self.assertLess(abs(a[k]-v)/v,.001)

    def test_cable_rounding_and_pe(self):
        a=cable();self.assertEqual([round(x['i420_ka']) for x in a['rows']],[21,19,18])
        self.assertNotEqual([round(x['i400_ka']) for x in a['rows']],[21,19,18])
        self.assertAlmostEqual(a['pe_mm2'],103.840856,places=5)
        self.assertEqual(round(a['drop_pct'],2),.73)
        self.assertAlmostEqual(a['load310_A'],526.407598,places=5)
        self.assertLess(a['load300_A'],518);self.assertGreater(a['load310_A'],518)
