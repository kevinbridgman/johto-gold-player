"""Compatibility and reward contract of Riley's optional Water gym."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'build-tools'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import patch_riley_leader as riley

class RileyTests(unittest.TestCase):
 def test_team_is_six_gold_species_with_valid_levels_and_four_moves(self):
  self.assertEqual([s for _,s,_ in riley.TEAM],['GYARADOS','VAPOREON','QUAGSIRE','LANTURN','AZUMARILL','KINGDRA'])
  self.assertEqual((min(l for l,_,_ in riley.TEAM),max(l for l,_,_ in riley.TEAM)),(20,24))
  self.assertTrue(all(len(m)==4 and len(set(m))==4 for _,_,m in riley.TEAM))
 def test_badge_only_after_successful_battle_and_not_on_decline(self):
  s=riley.LEADER
  self.assertLess(s.index('checkevent '+riley.FLAG),s.index('startbattle'))
  self.assertLess(s.index('yesorno'),s.index('startbattle'))
  self.assertIn('iffalse .Declined',s)
  self.assertIn('startbattle\n\treloadmapafterbattle\n\tsetevent '+riley.FLAG,s)
  self.assertNotIn('setevent',s[s.index('.WonAlready:'):])
  self.assertNotIn('setflag ENGINE_',s)
  self.assertNotIn('BATTLETYPE_CANLOSE',s)
 def test_reapplying_is_rejected_before_writes(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);f=p/'gfx/sprites/cave_riley.2bpp';f.parent.mkdir(parents=True);f.write_bytes(b'old')
   with self.assertRaisesRegex(ValueError,'already applied'):riley.apply(p)
   self.assertEqual(f.read_bytes(),b'old')
 def test_portrait_guards_require_map_trainer_id_and_class(self):
  self.assertIn('GROUP_CAVE_RILEY_GYM',riley.CHECK)
  self.assertIn('MAP_CAVE_RILEY_GYM',riley.CHECK)
  self.assertIn('wOtherTrainerID',riley.CHECK)
  self.assertIn('CAVE_RILEY',riley.CHECK)
 def test_native_assets_have_expected_size_and_distinct_poses(self):
  import json
  p=Path(riley.__file__).with_name('riley_art.json');art=json.loads(p.read_text())
  self.assertEqual(len(art['portrait']),784)
  self.assertEqual(len(art['tidal_badge']),784)
  frames=bytes(art['overworld']);self.assertEqual(len(frames),384)
  self.assertEqual(len({frames[i:i+64] for i in range(0,384,64)}),6)
