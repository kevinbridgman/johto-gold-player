#!/usr/bin/env python3
"""Validate compiled boss, collision gate, old-save repair, and all wild slots."""
import argparse,hashlib,io,json
from pathlib import Path
from collections import deque
from pyboy import PyBoy
from patch_riley_sanctuary import BOSS,ENCOUNTERS,WATER
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('rom',type=Path);ap.add_argument('--out',type=Path);a=ap.parse_args();rom=a.rom.read_bytes();sym={}
for l in a.rom.with_suffix('.sym').read_text().splitlines():
 q=l.split(' ',1)
 if len(q)==2 and ':' in q[0]:
  b,v=q[0].split(':');sym[q[1]]=(int(b,16),int(v,16))
def raw(n,size):
 b,v=sym[n];p=b*0x4000+v%0x4000;return rom[p:p+size]
def grid(n,w,h,coll):
 b=raw(n+'_Blocks',w*h);c=raw(coll,256*4)
 return {(x,y):c[b[y//2*w+x//2]*4+y%2*2+x%2] for y in range(h*2) for x in range(w*2)}
def reach(g,start,npcs):
 allowed={q for q,c in g.items() if c in (0,0x18,0x70,0x71,0x72)}-set(npcs);seen={start};todo=deque(seen)
 while todo:
  x,y=todo.popleft()
  for q in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
   if q in allowed and q not in seen:seen.add(q);todo.append(q)
 return seen
room=grid('CaveRileyGym',5,6,'TilesetEliteFourRoomColl')
assert (4,0) not in reach(room,(4,11),[(4,3),(2,7)]),'cannot bypass Riley'
assert {(4,0),(5,0),(4,3)}<=reach(room,(4,11),[(3,1),(2,7)])
for q in [(4,3),(4,2),(4,1),(3,1)]:assert room[q]==0,'step-aside route'
cave=grid('CaveTidalSanctuary',16,12,'TilesetCaveColl');seen=reach(cave,(15,23),[(18,21)])
assert len(seen)>350 and (15,22) in seen and (17,21) in seen
assert any(c==0x29 for c in cave.values()),'surf lake'
entry=raw('CaveTidalSanctuary_MapEvents',8);assert entry[2] in (1,2) and entry[:2]+entry[3:]==bytes([0,0,23,15,3,24,18])
e=raw('CaveRileyGym_MapEvents',23);assert e[2]==4 and e[13:23]==bytes([0,4,1,24,19,0,5,1,24,19])
# Canonical Gold species, move and item IDs for compiled ROM verification.
species={'GYARADOS':130,'VAPOREON':134,'QUAGSIRE':195,'LANTURN':171,'AZUMARILL':184,'KINGDRA':230,
 'DRAGONITE':149,'TYRANITAR':248,'ESPEON':196,'AMPHAROS':181,'RAIKOU':243,'HO_OH':250,'CELEBI':251,
 'SCIZOR':212,'HERACROSS':214,'SNORLAX':143,'ENTEI':244,'ZAPDOS':145,'MOLTRES':146,'MEW':151,
 'UMBREON':197,'HOUNDOOM':229,'GENGAR':94,'SUICUNE':245,'ARTICUNO':144,'LUGIA':249,'MEWTWO':150,'LAPRAS':131,'BLASTOISE':9}
items={'LEFTOVERS':146,'MINT_BERRY':84}
moves={'HYDRO_PUMP':56,'EARTHQUAKE':89,'HYPER_BEAM':63,'RAIN_DANCE':240,'SURF':57,'ICE_BEAM':58,'REST':156,'SLEEP_TALK':214,'THUNDER':87,'CONFUSE_RAY':109,'BELLY_DRUM':187,'DOUBLE_EDGE':38,'ROLLOUT':205,'DRAGONBREATH':225}
team=raw('CaveRileyTeam',50);assert team[:7]==bytes([0x91,0x88,0x8b,0x84,0x98,0x50,3]) and team[49]==255
for i,(sp,item,ms) in enumerate(BOSS):assert team[7+i*7:14+i*7]==bytes([100,species[sp],items[item],*[moves[m] for m in ms]])
p=PyBoy(str(a.rom),window='null',sound_emulated=False,ram_file=io.BytesIO(bytes(32768)));p.set_emulation_speed(0);p.tick(500,False);p.memory[0xff70]=1

def write(n,v):
 pos=sym[n][1]
 if isinstance(v,int):p.memory[pos]=v
 else:p.memory[pos:pos+len(v)]=v

def call(n):
 bank,addr=sym[n];write('hROMBank',bank);stub=[0xf3,0xf5,0x3e,bank,0xea,0,0x20,0xf1,0xcd,addr&255,addr>>8,0x3e,0xa5,0xea,0,0xc0,0x18,0xfe]
 for i,v in enumerate(stub):p.memory[0,0x3f00+i]=v
 p.memory[0xc000]=0;p.memory[0xffff]=p.memory[0xff0f]=0;p.register_file.SP=0xdff0;p.register_file.PC=0x3f00
 for _ in range(25):
  p.tick(1,False)
  if p.memory[0xc000]==0xa5:return
 raise AssertionError((n,hex(p.register_file.PC)))
# Real party reader, held items and max DVs; Misty's original party stays intact.
for ident in [1,2]:
 write('wMapGroup',24);write('wMapNumber',18);write('wOtherTrainerClass',18);write('wTrainerClass',18);write('wOtherTrainerID',ident);call('ReadTrainerParty')
 assert p.memory[sym['wOTPartyCount'][1]]==(6 if ident==2 else 4)
 if ident==2:
  for i,(sp,item,ms) in enumerate(BOSS,1):
   assert p.memory[sym[f'wOTPartyMon{i}Level'][1]]==100
   assert p.memory[sym[f'wOTPartyMon{i}Item'][1]]==items[item]
   addr=sym[f'wOTPartyMon{i}DVs'][1];assert list(p.memory[addr:addr+2])==[255,255]
 else:assert p.memory[sym['wOTPartyMon1Level'][1]]==42
 call('GetTrainerAttributes');assert p.memory[sym['wEnemyTrainerItem1'][1]]==(14 if ident==2 else 38)
# Scope of DVs and trainer healing items to Riley's exact encounter.
for group,num,ident,cls in [(24,18,2,18),(24,18,1,18),(24,19,2,18),(7,4,2,18),(24,18,2,22)]:
 for n,v in [('wMapGroup',group),('wMapNumber',num),('wOtherTrainerID',ident),('wOtherTrainerClass',cls)]:write(n,v)
 call('GetTrainerDVs');assert ((p.register_file.B,p.register_file.C)==(255,255))==((group,num,ident,cls)==(24,18,2,18))
# Every old upper gym position is safely recovered, with the win flag either way.
repairs=0
for flag in [0,32]:
 p.memory[sym['wEventFlags'][1]+189//8]=flag
 for y in range(12):
  for x in range(10):
   for n,v in [('wMapGroup',24),('wMapNumber',18),('wXCoord',x),('wYCoord',y)]:write(n,v)
   call('CaveShopSafeContinue');expected=(4,4) if y<4 else (x,y)
   assert (p.memory[sym['wXCoord'][1]],p.memory[sym['wYCoord'][1]])==expected;repairs+=1
# Execute native lookup/selection for every slot and time, controlling RNG only.
write('wMapGroup',24);write('wMapNumber',19);write('wPlayerTileCollision',0)
randbank,randaddr=sym['Random'];rolls=[0,30,60,80,90,95,99];wild=0
for time,table in enumerate(ENCOUNTERS):
 write('wTimeOfDay',time)
 for roll,(level,sp) in zip(rolls,table):
  for i,v in enumerate([0x3e,roll,0xc9]):p.memory[randbank,randaddr+i]=v
  call('ChooseWildEncounter');assert p.memory[sym['wTempWildMonSpecies'][1]]==species[sp] and p.memory[sym['wCurPartyLevel'][1]]==level;wild+=1
write('wPlayerTileCollision',0x29)
for roll,(level,sp) in zip([0,60,90],WATER):
 for i,v in enumerate([0x3e,roll,0xc9]):p.memory[randbank,randaddr+i]=v
 call('ChooseWildEncounter');assert p.memory[sym['wTempWildMonSpecies'][1]]==species[sp] and level<=p.memory[sym['wCurPartyLevel'][1]]<=level+4;wild+=1
p.stop(save=False)
r={'status':'pass','rom_sha1':hashlib.sha1(rom).hexdigest(),'old_gym_positions_checked':repairs,'native_wild_slots_checked':wild,'checks':['level-100 team/items/max DVs through retail party reader','Riley-only max DVs and trainer healing items','Misty unchanged','locked/unlocked paths and step-aside route','land loops, lake and return warp','all morning/day/night and surf encounters selected by retail code'],'limitations':['RNG is fixed only to select each encounter slot; full campaign and exhaustive balance unverified.']}
if a.out:a.out.write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
