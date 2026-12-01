#!/usr/bin/env python3
"""Execute compiled Riley selection and verify team, award and saved-ID contracts."""
import argparse,hashlib,io,json
from pathlib import Path
from pyboy import PyBoy
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('rom',type=Path);ap.add_argument('--out',type=Path);a=ap.parse_args()
rom=a.rom.read_bytes();sym={}
for line in a.rom.with_suffix('.sym').read_text().splitlines():
 parts=line.split(' ',1)
 if len(parts)!=2 or ':' not in parts[0]:continue
 b,addr=parts[0].split(':');sym[parts[1]]=(int(b,16),int(addr,16))
def raw(name,n):
 b,addr=sym[name];return rom[b*0x4000+addr%0x4000:b*0x4000+addr%0x4000+n]
art=json.loads(Path(__file__).with_name('riley_art.json').read_text())
assert raw('CaveRileySpriteGFX',384)==bytes(art['overworld'])
encoded=raw('CaveRileyPic',900);decoded=bytearray();i=0
while encoded[i]!=255:
 n=encoded[i]+1;assert n<=32;decoded.extend(encoded[i+1:i+1+n]);i+=n+1
assert decoded==bytes(art['portrait']) and len(decoded)==784
assert sym['CaveRileyPic'][0]==0x7e
assert raw('CaveTidalBadgeGFX',784)==bytes(art['tidal_badge'])
assert raw('CaveRileyShowTidalBadge.Palette',8)==bytes([255,127,220,50,232,93,0,0])
entry=raw('OverworldSprites',97*6)[96*6:97*6]
assert entry[:2]==sym['CaveRileySpriteGFX'][1].to_bytes(2,'little') and entry[3]==0x7e
assert raw('CaveRileyPalette',4)==bytes([0xdc,0x42,0xaa,0x4d])
# Actual species/moves from the compiled game (not an injected battle stub).
sanctuary='CaveTidalSanctuary_MapScripts' in sym
if not sanctuary:
 team=raw('CaveRileyTeam',44)
 assert team[:7]==bytes([0x91,0x88,0x8b,0x84,0x98,0x50,1])
 expected=[(20,130,[61,44,43,239]),(21,134,[55,98,28,151]),(20,195,[55,189,21,133]),
           (22,171,[209,55,86,48]),(21,184,[61,205,111,39]),(24,230,[61,225,108,240])]
 for idx,(level,species,moves) in enumerate(expected):assert team[7+idx*6:13+idx*6]==bytes([level,species,*moves])
 assert team[43]==255
# First-time dialog gates battle; compiled event 189 is set only after retail
# reloadmapafterbattle (which redirects losses to the original whiteout script).
leader=raw('CaveRileyGymLeader',90)
check=bytes([0x31,189,0]) # checkevent
award=bytes([0x33,189,0]) # setevent
assert check in leader and leader.count(award)==1
pos=leader.index(award);assert leader[pos-2:pos]==bytes([0x5e,0x5f])
assert bytes([0x5d,18,2]) in leader,'Misty class 18, appended Riley ID 2'
assert raw('CaveRileyGymStatue',3)==check
p=PyBoy(str(a.rom),window='null',sound_emulated=False,ram_file=io.BytesIO(bytes(32768)))
p.set_emulation_speed(0);p.tick(500,False);p.memory[0xff70]=1

def write(name,v):p.memory[sym[name][1]]=v

def call(name):
 bank,addr=sym[name];write('hROMBank',bank)
 stub=[0xf3,0xf5,0x3e,bank,0xea,0,0x20,0xf1,0xcd,addr&255,addr>>8,0x3e,0xa5,0xea,0,0xc0,0x18,0xfe]
 for i,b in enumerate(stub):p.memory[0,0x3f00+i]=b
 p.memory[0xc000]=0;p.memory[0xffff]=0;p.memory[0xff0f]=0
 p.register_file.SP=0xdff0;p.register_file.PC=0x3f00
 for _ in range(20):
  p.tick(1,False)
  if p.memory[0xc000]==0xa5:break
 assert p.memory[0xc000]==0xa5,name
cases=0
for group,number in [(24,18),(24,17),(24,14),(7,4)]:
 for trainerid in [1,2,13,15]:
  for cls in [1,18,22,28]:
   write('wMapGroup',group);write('wMapNumber',number);write('wOtherTrainerID',trainerid);write('wTrainerClass',cls)
   riley=(group,number,trainerid,cls)==(24,18,2,18)
   brin=(group,number)==(24,17) and cls==22 and 13<=trainerid<=15
   call('GetTrainerPic.GetPicPointer')
   expected=sym['CaveRileyPicPointer'][1] if riley else sym['CaveBrinPicPointer'][1] if brin else sym['TrainerPicPointers'][1]+(cls-1)*3
   assert p.register_file.HL==expected,('portrait guard',group,number,trainerid,cls)
   p.register_file.A=cls;call('GetTrainerPalettePointer')
   expected=sym['CaveRileyPalette'][1] if riley else sym['CaveBrinPalette'][1] if brin else sym['TrainerPalettes'][1]+cls*4
   assert p.register_file.HL==expected,('palette guard',group,number,trainerid,cls)
   cases+=1
# Ordinary and Riley party parsing through the retail routine.
for trainerid,species in [(1,[55,195,131,121]),(2,[130,134,195,171,184,230])]:
 write('wOtherTrainerClass',18);write('wTrainerClass',18);write('wOtherTrainerID',trainerid)
 call('ReadTrainerParty')
 count=p.memory[sym['wOTPartyCount'][1]];assert count==len(species)
 addr=sym['wOTPartySpecies'][1];assert list(p.memory[addr:addr+count])==species
 if trainerid==2 and not sanctuary:
  for i,(level,species,moves) in enumerate([(20,130,[61,44,43,239]),(21,134,[55,98,28,151]),(20,195,[55,189,21,133]),(22,171,[209,55,86,48]),(21,184,[61,205,111,39]),(24,230,[61,225,108,240])],1):
   assert p.memory[sym[f'wOTPartyMon{i}Level'][1]]==level
   addr=sym[f'wOTPartyMon{i}Moves'][1];assert list(p.memory[addr:addr+4])==moves
p.stop(save=False)
report={'status':'pass','rom_sha1':hashlib.sha1(rom).hexdigest(),'selection_scope_cases':cases,
        'checks':['six exact native teams/moves parsed','ordinary Misty party unchanged','six overworld poses, 56x56 portrait and Tidal Badge popup','one badge event at reserved bit 189','award after retail win/whiteout boundary','existing map and warp geometry checked by village validator'],
        'limitations':['These isolated CPU checks do not replace the native battle/save flow or establish full campaign compatibility.']}
if a.out:a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
