import unittest
from campus import inputs
from contingencies import index,case_network
from distribution_study import expanded,outages,network,solve
from utility_fault_screen import independent

class Distribution(unittest.TestCase):
    def setUp(self):self.a=inputs()
    def test_inventory(self):
        n=expanded(self.a)
        self.assertEqual((len(n.bus),len(n.trafo),len(n.line),len(n.load)),(68,34,32,32))
        self.assertEqual(len(set(outages(self.a))),71)
    def test_legacy_lv_outage_keys(self):
        for side in ('A','B'):
            n,frac,live=case_network(self.a,('lv_transformer',side),'restored')
            self.assertFalse(n.trafo.at[index(n.trafo,'T-B01-'+side),'in_service'])
            self.assertNotIn(index(n.bus,'B01-'+side+'-LV'),live)
            self.assertEqual(sum(frac),16)

    def test_remote_transformer(self):
        n,frac,live,_=network(self.a,('lv_transformer','B16-A'))
        self.assertFalse(n.trafo.at[index(n.trafo,'T-B16-A'),'in_service'])
        self.assertNotIn(index(n.bus,'B16-A-LV'),live)
        self.assertEqual(sum(frac),16)
        self.assertFalse(n.switch.closed.iloc[0])
    def test_mv_isolation(self):
        n,frac,live,_=network(self.a,('mv_bus','A'))
        self.assertFalse(n.switch.closed.iloc[0]);self.assertEqual(sum(frac),16)
        self.assertNotIn(index(n.bus,'B16-A-LV'),live)
    def test_tap_direction(self):
        low=solve(self.a,tap=1);high=solve(self.a,tap=-1)
        self.assertTrue(low['converged'] and high['converged'])
        self.assertGreater(high['min_vm_pu'],low['min_vm_pu'])
    def test_fault_order(self):
        for level in ('mv','feeder','lv'):
            self.assertGreater(independent(self.a,level,'max'),independent(self.a,level,'min'))
        self.assertLess(independent(self.a,'feeder','max'),independent(self.a,'mv','max'))
