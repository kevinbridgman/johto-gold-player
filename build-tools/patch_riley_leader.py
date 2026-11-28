#!/usr/bin/env python3
"""Finish Riley's Water gym without shifting saved IDs or the sixteen story badges."""
import argparse,json
from pathlib import Path
from patch_cave_shop import once,literal_lz
from patch_cave_village import text

TEAM=[
 (20,'GYARADOS',('BUBBLEBEAM','BITE','LEER','TWISTER')),
 (21,'VAPOREON',('WATER_GUN','QUICK_ATTACK','SAND_ATTACK','ACID_ARMOR')),
 (20,'QUAGSIRE',('WATER_GUN','MUD_SLAP','SLAM','AMNESIA')),
 (22,'LANTURN',('SPARK','WATER_GUN','THUNDER_WAVE','SUPERSONIC')),
 (21,'AZUMARILL',('BUBBLEBEAM','ROLLOUT','DEFENSE_CURL','TAIL_WHIP')),
 (24,'KINGDRA',('BUBBLEBEAM','DRAGONBREATH','SMOKESCREEN','RAIN_DANCE')),
]
BADGE_DISPLAY='''
CaveRileyShowTidalBadge::
	ld hl, .Header
	call CopyMenuHeader
	call MenuBox
	call UpdateSprites
	call ApplyTilemap
	ld b, SCGB_POKEPIC
	call GetSGBLayout
	xor a
	ldh [hBGMapMode], a
	ld hl, vTiles1
	ld de, CaveTidalBadgeGFX
	lb bc, BANK(CaveTidalBadgeGFX), 49
	call Get2bpp
	hlcoord 7, 5
	ld a, $80
	ldh [hGraphicStartTile], a
	lb bc, 7, 7
	predef PlaceGraphic
	ld hl, .Palette
	ld de, wBGPals1 + PAL_BG_GRAY * PALETTE_SIZE
	ld bc, PALETTE_SIZE
	call CopyBytes
	ld hl, .Palette
	ld de, wBGPals2 + PAL_BG_GRAY * PALETTE_SIZE
	ld bc, PALETTE_SIZE
	call CopyBytes
	ld a, TRUE
	ldh [hCGBPalUpdate], a
	call WaitBGMap
	ret
.Header:
	db MENU_BACKUP_TILES
	menu_coords 6, 4, 14, 13
	dw NULL
	db 1
.Palette:
	RGB 31, 31, 31
	RGB 28, 22, 12
	RGB 8, 15, 23
	RGB 0, 0, 0

CaveRileyCloseTidalBadge::
	farcall ClosePokepic
	ld hl, wBGPals1 + PAL_BG_GRAY * PALETTE_SIZE
	ld de, wBGPals2 + PAL_BG_GRAY * PALETTE_SIZE
	ld bc, PALETTE_SIZE
	call CopyBytes
	ld a, TRUE
	ldh [hCGBPalUpdate], a
	ret
CaveTidalBadgeGFX::
	INCBIN "gfx/trainers/tidal_badge.2bpp"
'''
FLAG='EVENT_CAVE_RILEY_TIDAL_BADGE' # formerly unused event 189
CHECK='''\tld a, [wMapGroup]
\tcp GROUP_CAVE_RILEY_GYM
\tjr nz, .NotRiley
\tld a, [wMapNumber]
\tcp MAP_CAVE_RILEY_GYM
\tjr nz, .NotRiley
\tld a, [wOtherTrainerID]
\tcp CAVE_RILEY
\tjr nz, .NotRiley
'''
LEADER='''CaveRileyGymLeader:
\tfaceplayer
\topentext
\tcheckevent EVENT_CAVE_RILEY_TIDAL_BADGE
\tiftrue .WonAlready
\twritetext CaveRileyGymLeaderText
\tpromptbutton
\twritetext CaveRileyGymChallengeText
\tyesorno
\tiffalse .Declined
\tclosetext
\twinlosstext CaveRileyGymDefeatedText, 0
\tloadtrainer MISTY, CAVE_RILEY
\tstartbattle
\treloadmapafterbattle
\tsetevent EVENT_CAVE_RILEY_TIDAL_BADGE
\topentext
\twritetext CaveRileyGymReceivedBadgeText
\tplaysound SFX_GET_BADGE
\twaitsfx
\tpromptbutton
\tclosetext
\tcallasm CaveRileyShowTidalBadge
\twaitbutton
\tcallasm CaveRileyCloseTidalBadge
\topentext
\twritetext CaveRileyGymBadgeText
\twaitbutton
\tclosetext
\tend
.WonAlready:
\twritetext CaveRileyGymAfterText
\twaitbutton
\tclosetext
\tend
.Declined:
\twritetext CaveRileyGymDeclinedText
\twaitbutton
\tclosetext
\tend

CaveRileyGymGuide:
\tfaceplayer
\tcheckevent EVENT_CAVE_RILEY_TIDAL_BADGE
\tiftrue .Won
\tjumptext CaveRileyGymGuideText
.Won:
\tjumptext CaveRileyGymGuideWonText

CaveRileyGymStatue:
\tcheckevent EVENT_CAVE_RILEY_TIDAL_BADGE
\tiftrue .Won
\tjumptext CaveRileyGymStatueText
.Won:
\topentext
\twritetext CaveRileyGymStatueWonText
\tpromptbutton
\tclosetext
\tcallasm CaveRileyShowTidalBadge
\twaitbutton
\tcallasm CaveRileyCloseTidalBadge
\tend

'''
DIALOGUE=''
for label,paragraphs in [
 ('Leader',[("I'm RILEY, this","GYM's LEADER!"),("I came here from","SEABREEZE CITY.","Even in a cave,","I hear the waves!"),("The ocean teaches","us resilience.","Let's see if you","can keep up!")]),
 ('Challenge',[("My six WATER-type","partners are at","levels 20 to 24."),("Ready to ride","the tide with us?")]),
 ('Defeated',[("What a wave! You","kept moving, even","against my tide!")]),
 ('ReceivedBadge',[("<PLAYER> received","the TIDALBADGE!")]),
 ('Badge',[("This TIDALBADGE is","LANTERN HOLLOW's","own wave of pride."),("It's a bonus badge","for your journey.","LEAGUE badges and","HM rules stay as","they always were."),("Your win is etched","on both statues.","Come see it any","time, challenger!")]),
 ('After',[("The ocean always","keeps moving...","So should you!"),("You earned my","TIDALBADGE. Keep","making waves with","your companions!")]),
 ('Declined',[("Every tide has its","time. Train, rest,","then come back!")]),
 ('Guide',[("RILEY brought the","sea to our hollow!"),("She uses six WATER","partners, levels","20 to 24. Bring","a full, rested","team to challenge!"),("GRASS and ELECTRIC","help, but watch","out for QUAGSIRE's","GROUND type!"),("Her TIDALBADGE is","a bonus award.","It won't replace a","LEAGUE badge.")]),
 ('GuideWon',[("You weathered","RILEY's waves!"),("Your TIDALBADGE","victory is written","on the statues.")]),
 ('Statue',[("LANTERN HOLLOW GYM","LEADER: RILEY"),("WATER specialist","From SEABREEZE","CITY. TIDALBADGE","awaits the victor!")]),
 ('StatueWon',[("LANTERN HOLLOW GYM","LEADER: RILEY"),("TIDALBADGE winner:","<PLAYER>"),("The ocean always","keeps moving...","So should you!")]),
]:DIALOGUE+=text('CaveRileyGym'+label+'Text',paragraphs)


def apply(repo,dry_run=False):
 if (repo/'gfx/sprites/cave_riley.2bpp').exists():raise ValueError('Riley leader already applied')
 art=json.loads(Path(__file__).with_name('riley_art.json').read_text())
 ow,pic=bytes(art['overworld']),bytes(art['portrait'])
 if len(ow)!=384 or len(pic)!=784 or len(art.get('tidal_badge',[]))!=784:raise ValueError('Riley assets must be six 16x16 frames and one 56x56 portrait')
 changes={'gfx/sprites/cave_riley.2bpp':ow,'gfx/trainers/cave_riley.2bpp.lz':literal_lz(pic),'gfx/trainers/tidal_badge.2bpp':bytes(art['tidal_badge'])}
 def edit(path,fn):changes[path]=fn((repo/path).read_text()).encode()
 edit('constants/event_flags.asm',lambda s:once(s,'; Unused: next 11 events\n','; Riley: bonus badge in formerly unused persistent event 189\n\tconst '+FLAG+'\n; Unused: next 10 events\n'))
 edit('constants/trainer_constants.asm',lambda s:once(s,'\tconst MISTY1\n','\tconst MISTY1\n\tconst CAVE_RILEY ; appended to Misty group; old IDs unchanged\n'))
 team='\nCaveRileyTeam:\n\tdb "RILEY@", TRAINERTYPE_MOVES\n'
 for level,species,moves in TEAM:team+=f'\tdb {level}, {species}, '+', '.join(moves)+'\n'
 team+='\tdb -1\n'
 edit('data/trainers/parties.asm',lambda s:once(s,'\nLtSurgeGroup:',team+'\nLtSurgeGroup:'))
 def gym(s):
  a=s.index('CaveRileyGymLeader:');b=s.index('CaveRileyGym_MapEvents:',a)
  s=s[:a]+LEADER+DIALOGUE+s[b:]
  return once(s,'SPRITE_COOLTRAINER_F, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_RED,','SPRITE_CAVE_RILEY, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BLUE,')
 edit('maps/CaveRileyGym.asm',gym)
 edit('maps/NewBarkCave.asm',lambda s:once(s,'\tpara "Visitors welcome!"','\tpara "WATER-type LEADER"\n\tline "The TIDALBADGE"\n\tcont "awaits your team!"'))
 edit('constants/sprite_constants.asm',lambda s:once(s,'DEF NUM_OVERWORLD_SPRITES EQU const_value - 1','\tconst SPRITE_CAVE_RILEY ; appended below unchanged Pokemon range\nDEF NUM_OVERWORLD_SPRITES EQU const_value - 1'))
 edit('data/sprites/sprites.asm',lambda s:once(s,'\tassert_table_length NUM_OVERWORLD_SPRITES','\toverworld_sprite CaveRileySpriteGFX, 12, WALKING_SPRITE, PAL_OW_BLUE\n\tassert_table_length NUM_OVERWORLD_SPRITES'))
 edit('gfx/sprites.asm',lambda s:s+'''\nSECTION "Riley Original Graphics", ROMX, BANK[$7e]
CaveRileySpriteGFX::
\tINCBIN "gfx/sprites/cave_riley.2bpp"
CaveRileyPic::
\tINCBIN "gfx/trainers/cave_riley.2bpp.lz"
'''+BADGE_DISPLAY)
 edit('data/trainers/pic_pointers.asm',lambda s:s+'\nCaveRileyPicPointer::\n\tdba_pic CaveRileyPic\n')
 edit('data/trainers/palettes.asm',lambda s:s+'\nCaveRileyPalette::\n\tRGB 28, 22, 16\n\tRGB 10, 13, 19\n')
 # Brin already provides a shared pointer helper; insert Riley ahead of its
 # original selection without changing any ordinary/Brin branch targets.
 edit('engine/gfx/load_pics.asm',lambda s:once(s,'.GetPicPointer:\n','.GetPicPointer:\n'+CHECK+'''\tld a, [wTrainerClass]
\tcp MISTY
\tjr nz, .NotRiley
\tld hl, CaveRileyPicPointer
\tret
.NotRiley:
'''))
 edit('engine/gfx/color.asm',lambda s:once(s,'GetTrainerPalettePointer:\n','GetTrainerPalettePointer:\n\tpush af\n'+CHECK+'''\tpop af
\tcp MISTY
\tjr nz, .NotRileyPalette
\tld hl, CaveRileyPalette
\tret
.NotRiley:
\tpop af
.NotRileyPalette:
'''))
 for path,data in changes.items():
  if not dry_run:(repo/path).write_bytes(data)
 return changes

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);p.add_argument('--dry-run',action='store_true');a=p.parse_args();apply(a.repo,a.dry_run)
