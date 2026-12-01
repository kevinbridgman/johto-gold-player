#!/usr/bin/env python3
"""Check compiled dry paths, reciprocal ladders, native encounters and saved IDs."""
import argparse
from collections import deque
import hashlib
import io
import json
from pathlib import Path
from pyboy import PyBoy
from patch_tidal_depths import FLOORS, WIDTH, HEIGHT, ENTRY, EXIT, STONES, CACHES, ENCOUNTERS, WATER

def symbols(path):
    result={}
    for line in path.read_text().splitlines():
        q=line.split(' ',1)
        if len(q)==2 and ':' in q[0]:
            b,v=q[0].split(':');result[q[1]]=(int(b,16),int(v,16))
    return result

def validate(path):
    rom=path.read_bytes();sym=symbols(path.with_suffix('.sym'))
    def raw(name,size):
        bank,addr=sym[name];offset=bank*0x4000+addr%0x4000
        return rom[offset:offset+size]
    collision=raw('TilesetCaveColl',256*4)
    sizes=[]
    for i,(name,_,_,_) in enumerate(FLOORS):
        data=raw(name+'_Blocks',WIDTH*HEIGHT)
        grid={(x,y):collision[data[y//2*WIDTH+x//2]*4+y%2*2+x%2] for y in range(HEIGHT*2) for x in range(WIDTH*2)}
        assert all(grid[x,y]==0x72 for x,y in [ENTRY,EXIT]), 'visible native ladders'
        npcs=set(([STONES[i]] if i<3 else [])+([CACHES[i]] if i in CACHES else [])+([(19,15)] if i in (1,3) else []))
        walkable={q for q,c in grid.items() if c in (0,0x18,0x70,0x71,0x72)}-npcs
        seen={ENTRY};todo=deque(seen)
        while todo:
            x,y=todo.popleft()
            for q in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
                if q in walkable and q not in seen:seen.add(q);todo.append(q)
        assert EXIT in seen, (name,'exit needs an HM')
        assert seen==walkable,(name,'stranded floor tiles',walkable-seen)
        for x,y in npcs|{(5,3),(17,3)}:
            assert any(q in seen for q in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]),(name,'unreachable interaction',x,y)
        events=raw(name+'_MapEvents',13)
        assert events[:3]==bytes([0,0,2])
        assert events[3:8]==bytes([5,5,2,24,19+i])
        assert events[8:13]==bytes([27,35,1,24,21+i if i<3 else 19])
        sizes.append(len(seen))
    # Map IDs and SRAM layout are fixed; old sanctuary ladder is still warp 1.
    assert raw('CaveTidalSanctuary_MapEvents',13)==bytes([0,0,2,23,15,3,24,18,19,27,1,24,20])
    # Canonical species indexes from pinned upstream (not the modified encounter data).
    species={};value=1
    for line in (path.parent/'constants/pokemon_constants.asm').read_text().splitlines():
        parts=line.split(';')[0].split()
        if parts and parts[0]=='const':species[parts[1]]=value;value+=1
    p=PyBoy(str(path),window='null',sound_emulated=False,ram_file=io.BytesIO(bytes(32768)))
    p.set_emulation_speed(0);p.tick(500,False);p.memory[0xff70]=1
    def write(name,value):p.memory[sym[name][1]]=value
    def call(name):
        bank,addr=sym[name];write('hROMBank',bank)
        stub=[0xf3,0x3e,bank,0xea,0,0x20,0xcd,addr&255,addr>>8,0x3e,0xa5,0xea,0,0xc0,0x18,0xfe]
        for j,v in enumerate(stub):p.memory[0,0x3f00+j]=v
        p.memory[0xc000]=0;p.memory[0xffff]=p.memory[0xff0f]=0;p.register_file.SP=0xdff0;p.register_file.PC=0x3f00
        for _ in range(25):
            p.tick(1,False)
            if p.memory[0xc000]==0xa5:return
        raise AssertionError(name)
    bank,addr=sym['Random'];checked=0
    for i,table in enumerate(ENCOUNTERS):
        write('wMapGroup',24);write('wMapNumber',20+i);write('wPlayerTileCollision',0)
        for time,slots in enumerate(table):
            write('wTimeOfDay',time)
            for roll,(level,sp) in zip([0,30,60,80,90,95,99],slots):
                for j,v in enumerate([0x3e,roll,0xc9]):p.memory[bank,addr+j]=v
                call('ChooseWildEncounter')
                assert p.memory[sym['wTempWildMonSpecies'][1]]==species[sp],(i,time,roll,sp)
                assert p.memory[sym['wCurPartyLevel'][1]]==level
                checked+=1
        write('wPlayerTileCollision',0x29)
        for roll,(level,sp) in zip([0,60,90],WATER[i]):
            for j,v in enumerate([0x3e,roll,0xc9]):p.memory[bank,addr+j]=v
            call('ChooseWildEncounter')
            assert p.memory[sym['wTempWildMonSpecies'][1]]==species[sp]
            assert level<=p.memory[sym['wCurPartyLevel'][1]]<=level+4
            checked+=1
    p.stop(save=False)
    return {'status':'pass','rom_sha1':hashlib.sha1(rom).hexdigest(),'dry_reachable_tiles':sizes,
            'native_wild_slots_checked':checked,'checks':['Every floor and interaction reachable without HMs',
            'Every dry walkable tile connected','All eight ladder destinations and surface append',
            '84 land and 12 water slots through original native encounter selector']}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('rom',type=Path);ap.add_argument('--out',type=Path);a=ap.parse_args()
    result=validate(a.rom);data=json.dumps(result,indent=2)+'\n'
    if a.out:a.out.write_text(data)
    print(data)
