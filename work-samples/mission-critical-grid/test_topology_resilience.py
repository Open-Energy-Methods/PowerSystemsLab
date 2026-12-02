import unittest
from topology_resilience import state,run

class TopologyResilience(unittest.TestCase):
    def test_loss_of_both_sources(self):
        self.assertEqual(state([('source','A'),('source','B')])['unserved_it_mw'],24)
    def test_block_loss(self):
        self.assertEqual(state([('feeder','B01-A'),('lv_transformer','B01-B')])['unserved_it_mw'],1.5)
    def test_source_transfer(self):
        r=state([('source','A')]);self.assertTrue(r['coupler_closed']);self.assertEqual(r['utility_incomers'],1);self.assertEqual(r['unserved_it_mw'],0)
    def test_partition(self):
        d=run();self.assertEqual(d['unserved_histogram'],{0.0:2348,1.5:128,24.0:9})
