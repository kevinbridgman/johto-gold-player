#!/usr/bin/env python3
"""Append four explorable sanctuary floors without moving existing save IDs."""
import argparse
from pathlib import Path
from patch_cave_shop import once
from patch_cave_village import text

WIDTH, HEIGHT = 20, 16
FLAGS = ('EVENT_TIDAL_MOSS_STONE', 'EVENT_TIDAL_LAKE_STONE',
         'EVENT_TIDAL_CRYSTAL_STONE', 'EVENT_TIDAL_TREASURE',
         'EVENT_TIDAL_MOSS_CACHE', 'EVENT_TIDAL_CRYSTAL_CACHE')
FLOORS = [
    ('CaveTidalMoss', 'CAVE_TIDAL_MOSS', 'MOSSY MAZE', 'MUSIC_DARK_CAVE'),
    ('CaveTidalLake', 'CAVE_TIDAL_LAKE', 'MIRROR LAKE', 'MUSIC_NATIONAL_PARK'),
    ('CaveTidalCrystal', 'CAVE_TIDAL_CRYSTAL', 'ECHO PASSAGES', 'MUSIC_MT_MOON'),
    ('CaveTidalHeart', 'CAVE_TIDAL_HEART', 'STARLIGHT GROTTO', 'MUSIC_MT_MOON_SQUARE'),
]
# Seven native slots per time: 30/30/20/10/5/4/1 percent. Surface stays intact.
ENCOUNTERS = [
    [[(58,'VENUSAUR'),(58,'MEGANIUM'),(58,'HERACROSS'),(60,'SCIZOR'),(60,'ESPEON'),(68,'RAIKOU'),(70,'CELEBI')],
     [(58,'VENUSAUR'),(58,'MEGANIUM'),(58,'EXEGGUTOR'),(60,'PINSIR'),(60,'SCIZOR'),(68,'ENTEI'),(70,'MEW')],
     [(58,'CROBAT'),(58,'UMBREON'),(60,'MISDREAVUS'),(60,'HOUNDOOM'),(60,'GENGAR'),(68,'SUICUNE'),(70,'CELEBI')]],
    [[(60,'LAPRAS'),(60,'BLASTOISE'),(60,'FERALIGATR'),(62,'VAPOREON'),(62,'KINGDRA'),(70,'SUICUNE'),(75,'LUGIA')],
     [(60,'FERALIGATR'),(60,'BLASTOISE'),(60,'LAPRAS'),(62,'STARMIE'),(62,'KINGDRA'),(70,'SUICUNE'),(75,'LUGIA')],
     [(60,'LANTURN'),(60,'LAPRAS'),(60,'VAPOREON'),(62,'SLOWKING'),(62,'KINGDRA'),(70,'SUICUNE'),(75,'LUGIA')]],
    [[(65,'AMPHAROS'),(65,'STEELIX'),(65,'DONPHAN'),(67,'DRAGONITE'),(70,'RAIKOU'),(72,'ZAPDOS'),(75,'HO_OH')],
     [(65,'CHARIZARD'),(65,'TYPHLOSION'),(65,'ARCANINE'),(67,'TYRANITAR'),(70,'ENTEI'),(72,'MOLTRES'),(75,'HO_OH')],
     [(65,'GENGAR'),(65,'HOUNDOOM'),(65,'SNEASEL'),(67,'TYRANITAR'),(70,'SUICUNE'),(72,'ARTICUNO'),(75,'MEWTWO')]],
    [[(70,'DRAGONITE'),(70,'TYRANITAR'),(72,'SNORLAX'),(75,'RAIKOU'),(78,'HO_OH'),(80,'CELEBI'),(85,'MEW')],
     [(70,'DRAGONITE'),(70,'TYRANITAR'),(72,'BLISSEY'),(75,'ENTEI'),(78,'HO_OH'),(80,'MEW'),(85,'MEWTWO')],
     [(70,'DRAGONITE'),(70,'TYRANITAR'),(72,'UMBREON'),(75,'SUICUNE'),(78,'LUGIA'),(80,'CELEBI'),(85,'MEWTWO')]],
]
WATER = [[(60,'POLITOED'),(60,'LAPRAS'),(65,'KINGDRA')],
         [(60,'LAPRAS'),(62,'KINGDRA'),(65,'BLASTOISE')],
         [(65,'STARMIE'),(65,'LANTURN'),(70,'KINGDRA')],
         [(70,'LAPRAS'),(70,'KINGDRA'),(75,'GYARADOS')]]
ENTRY = (5,5)
EXIT = (35,27)
STONES = [(33,5),(7,25),(33,5)]
CACHES = {0:(7,25), 2:(7,25)}

def blocks(index):
    b = [1] * (WIDTH*HEIGHT)
    def put(x,y,value=2): b[y*WIDTH+x]=value
    for y in range(1,HEIGHT-1):
        for x in range(1,WIDTH-1): put(x,y)
    if index in (0,2):
        # Alternating gaps create a winding main route with side chambers.
        if index==0:
            for x,gaps in [(5,(3,4,11,12)), (10,(6,7)), (15,(3,4,11,12))]:
                for y in range(1,15):
                    if y not in gaps: put(x,y,1)
        else:
            # Echo chambers run across the cavern instead of copying the moss maze.
            for y,gaps in [(5,(3,4,15,16)), (9,(9,10)), (12,(3,4,15,16))]:
                for x in range(1,19):
                    if x not in gaps: put(x,y,1)
        for y in (4,10):
            for x in range(1,19):
                if b[y*WIDTH+x]==2 and (x+y+index)%3==0: put(x,y,3 if index==0 else 9)
        # Two small decorative pools, neither blocks a route.
        for x,y in [(2,8),(3,8),(17,8),(17,9)]:
            if b[y*WIDTH+x]==2: put(x,y,0x25)
    elif index==1:
        # A lake broken by a dry cross and outer promenade: Surf is optional.
        for y in range(3,12):
            for x in range(4,16):
                if x not in (9,10) and y not in (7,8): put(x,y,0x25)
        for x,y in [(5,5),(14,10)]: put(x,y,1)
    else:
        for y in range(4,11):
            for x in range(6,14):
                if x not in (9,10) and y not in (7,8): put(x,y,0x25)
        for x,y in [(3,3),(16,3),(3,12),(16,12)]: put(x,y,3)
        for x,y in [(7,5),(12,5),(7,9),(12,9)]: put(x,y,1)
    # Every ladder sits inside the perimeter; bottom-right tile is the warp.
    for x,y in (ENTRY,EXIT): put(x//2,y//2,7 if (x,y)==ENTRY else 0x0b)
    for x,y in [(2,1),(8,1)]: put(x,y,1) # readable stone inscriptions
    return bytes(b)

def stone_script(name,flag):
    return f'''{name}Stone:
\topentext
\tcheckevent {flag}
\tiftrue .Already
\twritetext {name}StoneText
\tplaysound SFX_KEY_ITEM
\twaitsfx
\tsetevent {flag}
\tsjump .Done
.Already:
\twritetext {name}StoneAgain
.Done:
\twaitbutton
\tclosetext
\tend
'''+text(name+'StoneText',[("A tide stone!","It hums warmly."),("Its light joins","your journey.")])+text(name+'StoneAgain',[("The tide stone","glows softly.","You hold its light")])

def floor_script(index):
    name,key,title,_ = FLOORS[index]
    prevkey = 'CAVE_TIDAL_SANCTUARY' if index==0 else FLOORS[index-1][1]
    nextkey = FLOORS[index+1][1] if index<3 else 'CAVE_TIDAL_SANCTUARY'
    nextwarp = 1
    s=f'''\tobject_const_def
{name}_MapScripts:
\tdef_scene_scripts
\tdef_callbacks
{name}Sign:
\tjumptext {name}SignText
'''
    s+=text(name+'SignText',[(title,f"Depth {index+1} of 4"),("Pale ladders lead","back. Dark ladders","lead onward.")])
    if index<3: s+=stone_script(name,FLAGS[index])
    if index in CACHES:
        item,quantity=('RARE_CANDY',10) if index==0 else ('MAX_REVIVE',5)
        s+=f'{name}Cache:\n\titemball {item}, {quantity}\n'
    if index==1:
        s+=f'''{name}Rest:
\tfaceplayer
\topentext
\twritetext {name}RestText
\tyesorno
\tiffalse .Done
\tclosetext
\tspecial FadeOutToBlack
\tspecial ReloadSpritesNoPalettes
\tplaymusic MUSIC_HEAL
\tspecial HealParty
\tpause 60
\tspecial FadeInFromBlack
\tspecial RestartMapMusic
\topentext
\twritetext {name}RestedText
.Done:
\twaitbutton
\tclosetext
\tend
'''
        s+=text(name+'RestText',[("Lost? So was I.","Now I run a spa!"),("Rest your #MON?","It's free!")])
        s+=text(name+'RestedText',[("All healed!","The lake's far","shore hides a","tide stone.")])
    if index==3:
        s+=f'''{name}Keeper:
\tfaceplayer
\topentext
\tcheckevent {FLAGS[3]}
\tiftrue .DoneBefore
'''+''.join(f'\tcheckevent {flag}\n\tiffalse .Missing\n' for flag in FLAGS[:3])+f'''\twritetext {name}RewardText
\tpromptbutton
\tverbosegiveitem MASTER_BALL, 5
\tiffalse .Full
\tsetevent {FLAGS[3]}
\twritetext {name}AfterText
\tsjump .Close
.Missing:
\twritetext {name}MissingText
\tsjump .Close
.DoneBefore:
\twritetext {name}AfterText
\tsjump .Close
.Full:
\twritetext {name}FullText
.Close:
\twaitbutton
\tclosetext
\tend
'''
        s+=text(name+'RewardText',[("All three lights!","A true explorer."),("These five MASTER","BALLS are yours!")])
        s+=text(name+'AfterText',[("You found our","hidden heart."),("The south ladder","returns straight","to the sanctuary.")])
        s+=text(name+'MissingText',[("Seek three stones:","in moss, by water,","and among echoes."),("Touch each one.","Then return here","for your treasure!"),("The south ladder","is a shortcut","back to the top.")])
        s+=text(name+'FullText',[("Make room for five","MASTER BALLS.","I'll keep them","safe until then.")])
    journal=[[("Explorer's note:","The short path","misses the prize."),("Search both sides","of the moss walls.")],
             [("Explorer's note:","No need to swim!","Dry paths cross","the mirror lake.")],
             [("Explorer's note:","Echoes remember","the morning sun","and midnight moon."),("Come back later.","New partners wait!")],
             [("RILEY's journal:","Power opens doors.","Curiosity finds","what lies beyond.")]][index]
    s+=f'{name}Journal:\n\tjumptext {name}JournalText\n'+text(name+'JournalText',journal)
    s+=f'''{name}_MapEvents:
\tdb 0, 0
\tdef_warp_events
\twarp_event 5, 5, {prevkey}, 2
\twarp_event 35, 27, {nextkey}, {nextwarp}
\tdef_coord_events
\tdef_bg_events
\tbg_event 5, 3, BGEVENT_READ, {name}Sign
\tbg_event 17, 3, BGEVENT_READ, {name}Journal
\tdef_object_events
'''
    if index<3:
        x,y=STONES[index]
        s+=f'\tobject_event {x}, {y}, SPRITE_ROCK, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, {name}Stone, -1\n'
    if index in CACHES:
        x,y=CACHES[index];flag=FLAGS[4 if index==0 else 5]
        s+=f'\tobject_event {x}, {y}, SPRITE_POKE_BALL, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, PAL_NPC_RED, OBJECTTYPE_ITEMBALL, 0, {name}Cache, {flag}\n'
    if index in (1,3):
        script='Rest' if index==1 else 'Keeper'
        sprite='SPRITE_NURSE' if index==1 else 'SPRITE_SAGE'
        s+=f'\tobject_event 19, 15, {sprite}, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, {name}{script}, -1\n'
    return s

def apply(repo,dry_run=False):
    if (repo/'maps/CaveTidalMoss.asm').exists(): raise ValueError('Tidal depths already applied')
    changes={}
    def edit(path,fn): changes[path]=fn((repo/path).read_text()).encode()
    edit('constants/event_flags.asm',lambda s:once(s,'; Unused: next 10 events',
         '; Tidal depths: formerly unused events 190-195\n'+''.join('\tconst '+flag+'\n' for flag in FLAGS)+'; Unused: next 4 events'))
    edit('constants/map_constants.asm',lambda s:once(s,'\tmap_const CAVE_TIDAL_SANCTUARY,                       16, 12 ; 19\n\tendgroup',
         '\tmap_const CAVE_TIDAL_SANCTUARY,                       16, 12 ; 19\n'+''.join(f'\tmap_const {key}, {WIDTH}, {HEIGHT} ; {20+i}\n' for i,(_,key,_,_) in enumerate(FLOORS))+'\tendgroup'))
    edit('data/maps/maps.asm',lambda s:once(s,'\tassert_table_length NUM_NEW_BARK_MAPS',
         ''.join(f'\tmap {name}, TILESET_CAVE, CAVE, LANDMARK_ROUTE_29, {music}, FALSE, PALETTE_DAY, FISHGROUP_SHORE\n' for name,_,_,music in FLOORS)+'\tassert_table_length NUM_NEW_BARK_MAPS'))
    edit('data/maps/attributes.asm',lambda s:s+'\n'+''.join(f'\tmap_attributes {name}, {key}, $01\n' for name,key,_,_ in FLOORS))
    edit('data/maps/blocks.asm',lambda s:s+'\nSECTION "Tidal Depths Blocks", ROMX\n'+''.join(f'{name}_Blocks:\n\tINCBIN "maps/{name}.blk"\n' for name,_,_,_ in FLOORS)+'ENDSECTION\n')
    edit('data/maps/scripts.asm',lambda s:s.replace('cp MAP_CAVE_TIDAL_SANCTUARY + 1','cp MAP_CAVE_TIDAL_HEART + 1')+'\n'+''.join(f'SECTION "{name} Scripts", ROMX\nINCLUDE "maps/{name}.asm"\nENDSECTION\n' for name,_,_,_ in FLOORS))
    edit('maps/CaveTidalSanctuary.asm',lambda s:once(s,'\twarp_event 15, 23, CAVE_RILEY_GYM, 3',
         '\twarp_event 15, 23, CAVE_RILEY_GYM, 3\n\twarp_event 27, 19, CAVE_TIDAL_MOSS, 1')+
         '\n'+text('TidalDepthsEntranceText',[("Four hidden floors","wait below."),("Seek three tide","stones and meet","the deep keeper."),("No FLASH or HMs","needed to explore.")]))
    # Replace keeper's introductory text with directions; original warp/NPC stay.
    p='maps/CaveTidalSanctuary.asm'
    changes[p]=changes[p].decode().replace('CaveTidalSanctuaryText\n','TidalDepthsEntranceText\n',1).encode()
    surface=bytearray((repo/'maps/CaveTidalSanctuary.blk').read_bytes());surface[9*16+13]=0x0b
    changes['maps/CaveTidalSanctuary.blk']=bytes(surface)
    grass='\n';water='\n'
    for i,(name,key,_,_) in enumerate(FLOORS):
        changes[f'maps/{name}.asm']=floor_script(i).encode();changes[f'maps/{name}.blk']=blocks(i)
        grass+=f'{name}Grass:\n\tdef_grass_wildmons {key}\n\tdb 6 percent, 6 percent, 6 percent\n'+''.join(f'\tdb {lv}, {sp}\n' for table in ENCOUNTERS[i] for lv,sp in table)+'\tend_grass_wildmons\n'
        water+=f'{name}Water:\n\tdef_water_wildmons {key}\n\tdb 4 percent\n'+''.join(f'\tdb {lv}, {sp}\n' for lv,sp in WATER[i])+'\tend_water_wildmons\n'
    edit('data/wild/johto_grass.asm',lambda s:once(s,'\tdb -1 ; end',grass+'\n\tdb -1 ; end'))
    edit('data/wild/johto_water.asm',lambda s:once(s,'\tdb -1 ; end',water+'\n\tdb -1 ; end'))
    for path,data in changes.items():
        if not dry_run:(repo/path).write_bytes(data)
    return changes

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);p.add_argument('--dry-run',action='store_true');a=p.parse_args();apply(a.repo,a.dry_run)
