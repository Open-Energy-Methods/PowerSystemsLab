import math
import unittest
from equipment_duty import duty,ratings,route,switchless
from distribution_study import network
from campus import inputs
from contingencies import index

class EquipmentDuty(unittest.TestCase):
    def test_energy_identity(self):
        d=duty(.1+1j,1000,.5)
        self.assertAlmostEqual(d['ik_a'],1000/math.sqrt(1.01))
        self.assertAlmostEqual(d['peak_a']/d['ik_a'],math.sqrt(2)*(1.02+.98*math.exp(-.3)))
        self.assertAlmostEqual(d['thermal_a']**2*.5,d['i2t_a2s'])
        self.assertAlmostEqual(d['breaking_ac_a'],d['ik_a'])
    def test_thermal_limit(self):
        a=duty(.1+1j,1000,.1);b=duty(.1+1j,1000,1.)
        self.assertGreater(a['thermal_a'],b['thermal_a'])
        self.assertGreater(b['i2t_a2s'],a['i2t_a2s'])
        self.assertAlmostEqual(ratings(a,'mv')['adiabatic_k143_mm2'],math.sqrt(a['i2t_a2s'])/143)
    def test_invalid(self):
        for z in (0j,1j,1+0j):
            with self.assertRaises(ValueError):duty(z,1000,.1)
    def test_paths(self):
        a=inputs()
        for outage,side,count in [(None,'A',3),(('hv_transformer','B'),'B',4),(('mv_bus','A'),'B',3)]:
            n,_,_,_=network(a,outage,tap=0);b=index(n.bus,'B01-'+side+'-LV')
            self.assertEqual(len(route(n,b)),count)

    def test_switch_contraction(self):
        n,_,_,_=network(inputs(),('hv_transformer','B'),tap=0)
        b=index(n.bus,'MV-B');m,mb=switchless(n,b)
        self.assertEqual(len(m.switch),0)
        self.assertEqual(mb,index(m.bus,'MV-A'))
        self.assertTrue(n.switch.closed.iloc[0])
        self.assertFalse(m.bus.at[b,'in_service'])
        self.assertEqual(m.line.at[index(m.line,'F01-B'),'from_bus'],mb)
