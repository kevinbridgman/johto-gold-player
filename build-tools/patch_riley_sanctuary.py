#!/usr/bin/env python3
"""Make Riley an optional level-100 boss guarding a persistent rare-Pokemon cave."""
import argparse
from pathlib import Path
from patch_cave_shop import once
from patch_cave_village import text

BOSS=[('GYARADOS','LEFTOVERS',('HYDRO_PUMP','EARTHQUAKE','HYPER_BEAM','RAIN_DANCE')),
      ('VAPOREON','LEFTOVERS',('SURF','ICE_BEAM','REST','SLEEP_TALK')),
      ('QUAGSIRE','MINT_BERRY',('EARTHQUAKE','SURF','ICE_BEAM','REST')),
      ('LANTURN','LEFTOVERS',('SURF','THUNDER','RAIN_DANCE','CONFUSE_RAY')),
      ('AZUMARILL','MINT_BERRY',('BELLY_DRUM','DOUBLE_EDGE','ROLLOUT','REST')),
      ('KINGDRA','MINT_BERRY',('SURF','DRAGONBREATH','ICE_BEAM','REST'))]
ENCOUNTERS=[[(55,'DRAGONITE'),(55,'TYRANITAR'),(50,'ESPEON'),(55,'AMPHAROS'),(65,'RAIKOU'),(70,'HO_OH'),(65,'CELEBI')],
            [(55,'SCIZOR'),(50,'HERACROSS'),(55,'SNORLAX'),(65,'ENTEI'),(65,'ZAPDOS'),(65,'MOLTRES'),(70,'MEW')],
            [(50,'UMBREON'),(55,'HOUNDOOM'),(55,'GENGAR'),(65,'SUICUNE'),(65,'ARTICUNO'),(70,'LUGIA'),(75,'MEWTWO')]]
WATER=[(55,'LAPRAS'),(55,'KINGDRA'),(60,'BLASTOISE')]

def blocks():
 b=[1]*(16*12)
 for y in range(1,11):
  for x in range(1,15):b[y*16+x]=2
 # Stone pillars and moss beds leave connected broad walking loops.
 for x,y in [(3,3),(4,3),(3,4),(4,4),(9,7),(10,7),(9,8),(10,8)]:b[y*16+x]=1
 for x,y in [(2,7),(3,7),(2,8),(3,8),(7,3),(8,3),(7,4),(8,4)]:b[y*16+x]=3
 for y in range(2,5):
  for x in range(11,14):b[y*16+x]=0x25
 b[11*16+7]=7 # visible ladder, bottom-right quadrant (15,23)
 return bytes(b)

OPEN='''CaveRileyOpenSanctuary:
\tapplymovement CAVERILEYGYM_RILEY, CaveRileyStepAside
\topentext
\twritetext CaveRileySanctuaryOpenText
\twaitbutton
\tclosetext
\tend
CaveRileyStepAside:
\tstep UP
\tstep UP
\tstep LEFT
\tturn_head DOWN
\tstep_end

CaveRileySanctuaryCallback:
\tcheckevent EVENT_CAVE_RILEY_TIDAL_BADGE
\tiffalse .Done
\tmoveobject CAVERILEYGYM_RILEY, 3, 1
.Done:
\tendcallback

CaveRileyGate:
\tcheckevent EVENT_CAVE_RILEY_TIDAL_BADGE
\tiftrue .Open
\topentext
\twritetext CaveRileyGateText
\twaitbutton
\tclosetext
\twarp CAVE_RILEY_GYM, 4, 4
.Open:
\tend

CaveRileyRematch:
\twritetext CaveRileyRematchText
\tyesorno
\tiffalse .No
\tclosetext
\twinlosstext CaveRileyGymDefeatedText, 0
\tloadtrainer MISTY, CAVE_RILEY
\tstartbattle
\treloadmapafterbattle
\tjumptext CaveRileyRematchDoneText
.No:
\tclosetext
\tend

'''
for name,parts in [
 ('CaveRileySanctuaryOpenText',[("You earned a path","to my sanctuary!"),("Rare partners live","past that ladder.","Go make some new","friends!")]),
 ('CaveRileyGateText',[("RILEY guards this","path. Defeat her","to enter!")]),
 ('CaveRileyRematchText',[("The sanctuary is","open to you!"),("Want a rematch?","All six partners","are level 100.")]),
 ('CaveRileyRematchDoneText',[("Making waves!","The sanctuary is","yours to explore.")]),
]:OPEN+=text(name,parts)

SANCTUARY='''\tobject_const_def
\tconst TIDALSANCTUARY_KEEPER
CaveTidalSanctuary_MapScripts:
\tdef_scene_scripts
\tdef_callbacks
CaveTidalSanctuaryKeeper:
\tjumptextfaceplayer CaveTidalSanctuaryText
CaveTidalSanctuary_MapEvents:
\tdb 0, 0
\tdef_warp_events
\twarp_event 15, 23, CAVE_RILEY_GYM, 3
\tdef_coord_events
\tdef_bg_events
\tdef_object_events
\tobject_event 18, 21, SPRITE_SAILOR, SPRITEMOVEDATA_STANDING_LEFT, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, CaveTidalSanctuaryKeeper, -1

'''+text('CaveTidalSanctuaryText',[("TIDAL SANCTUARY!","RILEY protects","rare #MON."),("Explore the floor.","Different partners","appear by morning,","day and night."),("Even legendary","#MON live here!","You can catch them","again and again."),("The lake holds","three more kinds.","SURF needs its","LEAGUE badge."),("No FLASH needed.","Stock up on BALLS","at the free MART.")])

# Continue repair happens before current objects/screen are instantiated.
MIGRATION='''\tcp MAP_CAVE_RILEY_GYM
\tjp z, .RileySafe
'''
REPAIR='''
.RileySafe:
\tld a, [wXCoord]
\tld b, a
\tld a, [wYCoord]
\tcp 4
\tret nc
\t; New north wall/chokepoint: every old upper-row save resumes south.
\tld a, 4
\tld [wXCoord], a
\tld [wYCoord], a
\tjp .Moved
'''
GUARD='''\tld a, [wMapGroup]
\tcp GROUP_CAVE_RILEY_GYM
\tjr nz, .OrdinaryRiley
\tld a, [wMapNumber]
\tcp MAP_CAVE_RILEY_GYM
\tjr nz, .OrdinaryRiley
\tld a, [wOtherTrainerID]
\tcp CAVE_RILEY
\tjr nz, .OrdinaryRiley
\tld a, [wOtherTrainerClass]
\tcp MISTY
\tjr nz, .OrdinaryRiley
'''

def apply(repo,dry_run=False):
 if (repo/'maps/CaveTidalSanctuary.asm').exists():raise ValueError('Sanctuary already applied')
 changes={}
 def edit(path,fn):changes[path]=fn((repo/path).read_text()).encode()
 def gym(s):
  s=once(s,'\tdef_callbacks\n','\tdef_callbacks\n\tcallback MAPCALLBACK_OBJECTS, CaveRileySanctuaryCallback\n')
  s=once(s,'\twritetext CaveRileyGymBadgeText\n\twaitbutton\n\tclosetext\n\tend','\twritetext CaveRileyGymBadgeText\n\twaitbutton\n\tclosetext\n\tsjump CaveRileyOpenSanctuary')
  s=once(s,'.WonAlready:\n\twritetext CaveRileyGymAfterText\n\twaitbutton\n\tclosetext\n\tend','.WonAlready:\n\tsjump CaveRileyRematch')
  a=s.index('CaveRileyGymChallengeText:');b=s.index('CaveRileyGymDefeatedText:',a)
  s=s[:a]+text('CaveRileyGymChallengeText',[("My six WATER-type","partners are all","level 100!"),("My fiercest fight!","challenge. Ready?")])+s[b:]
  a=s.index('CaveRileyGymGuideText:');b=s.index('CaveRileyGymGuideWonText:',a)
  s=s[:a]+text('CaveRileyGymGuideText',[("RILEY guards the","TIDAL SANCTUARY."),("Six foes. Lv100!","Bring your very","strongest team."),("She uses held gear","and FULL RESTORES.","Heal first!") ,("Victory opens the","ladder behind her.","Rare #MON wait!")])+s[b:]
  s=once(s,'\twarp_event 5, 11, NEW_BARK_CAVE, 6','\twarp_event 5, 11, NEW_BARK_CAVE, 6\n\twarp_event 4, 0, CAVE_TIDAL_SANCTUARY, 1\n\twarp_event 5, 0, CAVE_TIDAL_SANCTUARY, 1')
  s=once(s,'\tdef_coord_events\n','\tdef_coord_events\n\tcoord_event 4, 1, -1, CaveRileyGate\n')
  return s+OPEN
 edit('maps/CaveRileyGym.asm',gym)
 room=bytearray((repo/'maps/CaveRileyGym.blk').read_bytes());room[:10]=bytes([0,4,0x16,0,0,0,0,0x0a,0,0]);changes['maps/CaveRileyGym.blk']=bytes(room)
 def team(s):
  a=s.index('CaveRileyTeam:');b=s.index('\nLtSurgeGroup:',a)
  return s[:a]+'CaveRileyTeam:\n\tdb "RILEY@", TRAINERTYPE_ITEM_MOVES\n'+''.join('\tdb 100, '+sp+', '+item+', '+', '.join(moves)+'\n' for sp,item,moves in BOSS)+'\tdb -1\n'+s[b:]
 edit('data/trainers/parties.asm',team)
 edit('engine/battle/read_trainer_dvs.asm',lambda s:once(s,'GetTrainerDVs:\n','GetTrainerDVs:\n'+GUARD+'\tld bc, $ffff\n\tret\n.OrdinaryRiley:\n'))
 def attrs(s):
  a=s.index('GetTrainerAttributes:');b=s.index('INCLUDE "data/trainers/attributes.asm"',a)
  part=s[a:b];part=once(part,'\tld [wEnemyTrainerBaseReward], a\n\tret','\tld [wEnemyTrainerBaseReward], a\n'+GUARD+'\tld a, FULL_RESTORE\n\tld [wEnemyTrainerItem1], a\n\tld [wEnemyTrainerItem2], a\n.OrdinaryRiley:\n\tret')
  return s[:a]+part+s[b:]
 edit('engine/battle/read_trainer_attributes.asm',attrs)
 edit('constants/map_constants.asm',lambda s:once(s,'\tmap_const CAVE_RILEY_GYM,                              5,  6 ; 18\n\tendgroup','\tmap_const CAVE_RILEY_GYM,                              5,  6 ; 18\n\tmap_const CAVE_TIDAL_SANCTUARY,                       16, 12 ; 19\n\tendgroup'))
 edit('data/maps/maps.asm',lambda s:once(s,'\tassert_table_length NUM_NEW_BARK_MAPS','\tmap CaveTidalSanctuary, TILESET_CAVE, CAVE, LANDMARK_ROUTE_29, MUSIC_NATIONAL_PARK, FALSE, PALETTE_DAY, FISHGROUP_SHORE\n\tassert_table_length NUM_NEW_BARK_MAPS'))
 edit('data/maps/attributes.asm',lambda s:s+'\n\tmap_attributes CaveTidalSanctuary, CAVE_TIDAL_SANCTUARY, $01\n')
 edit('data/maps/blocks.asm',lambda s:s+'\nSECTION "Tidal Sanctuary Blocks", ROMX\nCaveTidalSanctuary_Blocks:\n\tINCBIN "maps/CaveTidalSanctuary.blk"\nENDSECTION\n')
 def scripts(s):
  # Expand village-specific current-script/current-screen refresh to the new cave.
  s=s.replace('cp MAP_CAVE_RILEY_GYM + 1','cp MAP_CAVE_TIDAL_SANCTUARY + 1')
  s=once(s,'\tcp MAP_CAVE_SUPPLY_MART\n\tjp z, .RefreshClerks','\tcp MAP_CAVE_SUPPLY_MART\n\tjp z, .RefreshClerks\n'+MIGRATION)
  s=once(s,'.RefreshClerks:\n',REPAIR+'\n.RefreshClerks:\n')
  s=once(s,'\tfarcall LoadObjectMasks\n\tfarcall InitializeVisibleSprites\n\tret\nENDSECTION','\tld a, [wMapNumber]\n\tcp MAP_CAVE_RILEY_GYM\n\tjr nz, .NoRileyCallback\n\tld hl, wEventFlags + EVENT_CAVE_RILEY_TIDAL_BADGE / 8\n\tbit EVENT_CAVE_RILEY_TIDAL_BADGE % 8, [hl]\n\tjr z, .NoRileyCallback\n\tld a, 5 ; final y=1 plus map-object coordinate padding\n\tld [wMap2Object + MAPOBJECT_Y_COORD], a\n\tld a, 7 ; final x=3 plus map-object coordinate padding\n\tld [wMap2Object + MAPOBJECT_X_COORD], a\n.NoRileyCallback:\n\tfarcall LoadObjectMasks\n\tfarcall InitializeVisibleSprites\n\tret\nENDSECTION')
  s=once(s,'\txor a\n\tret\n.Keep:\n\tld a, TRUE\n\tret\nCaveVillageContinueObjects::','\txor a\n\tld c, a ; FarCall returns the low BC byte in A\n\tret\n.Keep:\n\tld a, TRUE\n\tld c, a\n\tret\nCaveVillageContinueObjects::')
  return s+'\nSECTION "Tidal Sanctuary Scripts", ROMX\nINCLUDE "maps/CaveTidalSanctuary.asm"\nENDSECTION\n'
 edit('data/maps/scripts.asm',scripts)

 grass='\nTidalSanctuaryGrass:\n\tdef_grass_wildmons CAVE_TIDAL_SANCTUARY\n\tdb 10 percent, 10 percent, 10 percent\n'+''.join(''.join(f'\tdb {level}, {sp}\n' for level,sp in table) for table in ENCOUNTERS)+'\tend_grass_wildmons\n'
 water='\nTidalSanctuaryWater:\n\tdef_water_wildmons CAVE_TIDAL_SANCTUARY\n\tdb 5 percent\n'+''.join(f'\tdb {level}, {sp}\n' for level,sp in WATER)+'\tend_water_wildmons\n'
 edit('data/wild/johto_grass.asm',lambda s:once(s,'\tdb -1 ; end',grass+'\n\tdb -1 ; end'))
 edit('data/wild/johto_water.asm',lambda s:once(s,'\tdb -1 ; end',water+'\n\tdb -1 ; end'))
 changes['maps/CaveTidalSanctuary.asm']=SANCTUARY.encode();changes['maps/CaveTidalSanctuary.blk']=blocks()
 for path,data in changes.items():
  if not dry_run:(repo/path).write_bytes(data)
 return changes
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);p.add_argument('--dry-run',action='store_true');a=p.parse_args();apply(a.repo,a.dry_run)
