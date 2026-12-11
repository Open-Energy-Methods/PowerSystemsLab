import unittest
from dataclasses import replace
from protection_coordination import UP,DOWN,Unit,pickup,assess,pair,run,D,long_anchors

class Protection(unittest.TestCase):
    def test_source_tables(self):
        self.assertEqual(D['S']['nontrip_s'],[.02,.08,.14,.23,.35])
        self.assertEqual(D['S']['max_break_s'],[.08,.14,.2,.32,.5])
        self.assertEqual(D['G']['nontrip_s'][-1],.36)
    def test_pickup_uncertainty(self):
        self.assertEqual([pickup(i,1000) for i in (899,900,1000,1100,1101)],['below','uncertain','uncertain','uncertain','above'])
    def test_setting_validation(self):
        for args in ({'Ir':4100},{'tsd':.15},{'isd_mult':1.2},{'ii_mult':15.5},{'ig':799}):
            with self.assertRaises(ValueError):replace(UP,**args)
    def test_no_invented_timing(self):
        self.assertIsNone(assess(UP,10000)['max_break_s'])
        self.assertIsNone(assess(replace(UP,ii_mult=5),30000)['max_break_s'])
        self.assertIsNone(assess(UP,UP.Isd)['function'])
    def test_coordination(self):
        r=pair(UP,DOWN,57415)
        self.assertEqual(r['status'],'screen_pass')
        self.assertAlmostEqual(r['gap_s'],.09)
        self.assertEqual(pair(replace(UP,tsd=.2),DOWN,57415)['status'],'insufficient_margin')
        self.assertEqual(pair(replace(UP,zsi_restrained=False),DOWN,57415)['status'],'unresolved')
    def test_instantaneous(self):
        self.assertEqual(pair(replace(UP,ii_mult=5),replace(DOWN,ii_mult=5),57415)['status'],'insufficient_margin')
        self.assertEqual(assess(replace(DOWN,ii_mult=5,ii_mode='fast'),57415)['max_break_s'],.03)
    def test_long_anchors(self):
        self.assertEqual(len(long_anchors(UP)),1)
        self.assertEqual(long_anchors(UP)[0]['nominal_trip_s'],200)
        self.assertEqual(long_anchors(DOWN)[0]['min_trip_s'],80)
    def test_integration(self):
        d=run();self.assertEqual(d['cases'],12)
        self.assertEqual(d['variants']['reference_delay']['counts']['screen_pass'],12)
        self.assertEqual(d['variants']['upstream_0p2']['counts']['insufficient_margin'],12)
        self.assertEqual(d['variants']['upstream_zsi_unrestrained']['counts']['unresolved'],12)
        self.assertEqual(d['variants']['downstream_instantaneous']['counts']['screen_pass'],12)
        self.assertEqual(d['ups']['samples'][-1]['S_pickup'],'below')
        self.assertTrue(all(x['up_pickup']=='above' for x in d['ground']))
        self.assertTrue(d['thermal'][1]['screen_240mm2'])
        self.assertFalse(d['thermal'][-1]['screen_240mm2'])
