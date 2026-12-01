"""Guard the reward's unlock, catchability, and existing source IDs."""
import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'build-tools'));sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import patch_riley_sanctuary as mod
class SanctuaryTests(unittest.TestCase):
 def test_team_keeps_six_partners_with_damaging_and_coverage_moves(self):
  self.assertEqual([s for s,_,_ in mod.BOSS],['GYARADOS','VAPOREON','QUAGSIRE','LANTURN','AZUMARILL','KINGDRA'])
  self.assertTrue(all(len(moves)==4 for _,_,moves in mod.BOSS))
  self.assertTrue(all(item in ['LEFTOVERS','MINT_BERRY'] for _,item,_ in mod.BOSS))
 def test_all_legendaries_are_in_repeatable_land_encounters(self):
  species={sp for table in mod.ENCOUNTERS for _,sp in table}
  legends={'ARTICUNO','ZAPDOS','MOLTRES','RAIKOU','ENTEI','SUICUNE','LUGIA','HO_OH','MEWTWO','MEW','CELEBI'}
  self.assertTrue(legends<=species)
  self.assertEqual(len(species),21)
  self.assertTrue(all(1<=level<=100 for table in [*mod.ENCOUNTERS,mod.WATER] for level,_ in table))
 def test_open_path_uses_existing_badge_and_moves_without_disappearing(self):
  self.assertIn('checkevent EVENT_CAVE_RILEY_TIDAL_BADGE',mod.OPEN)
  self.assertIn('step UP\n\tstep UP\n\tstep LEFT',mod.OPEN)
  self.assertNotIn('disappear',mod.OPEN)
  self.assertNotIn('clearevent',mod.OPEN)
  self.assertNotIn('setflag ENGINE_',mod.OPEN)
 def test_reapplication_stops_before_changes(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'maps/CaveTidalSanctuary.asm';p.parent.mkdir();p.write_text('keep')
   with self.assertRaisesRegex(ValueError,'already applied'):mod.apply(Path(d))
   self.assertEqual(p.read_text(),'keep')
 def test_layout_is_bounded_and_has_a_return_ladder(self):
  b=mod.blocks();self.assertEqual(len(b),192);self.assertEqual(b[11*16+7],7)
  self.assertEqual(set(b[:16]),{1});self.assertTrue(all(b[y*16]==b[y*16+15]==1 for y in range(12)))
