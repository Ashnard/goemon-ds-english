"""Compile menu captions into the game's own 4bpp tiles without moving any data."""
from collections import Counter
import json
from check_rom import ROOT
from math import atan2, hypot, pi
import struct
from stations import strips
from PIL import Image, ImageDraw
import brushfont
from cardstyle import brush_mask, fit, menu_mask, paint_menu, palette, soften, stamp
from fontrender import bitmap, line_mask
from pottery import ROW, fill

GRAPHIC_OVERRIDES = ROOT / "translation/graphic_overrides.json"


def overridden_sections():
    if not GRAPHIC_OVERRIDES.exists():
        return set()
    stored = json.loads(GRAPHIC_OVERRIDES.read_text(encoding="utf8"))
    return set(stored.get("sections", []))


def manual_arm9_writes():
    if not GRAPHIC_OVERRIDES.exists():
        return {}
    stored = json.loads(GRAPHIC_OVERRIDES.read_text(encoding="utf8"))
    return {int(key, 16): bytes.fromhex(value)
            for key, value in stored.get("arm9_writes", {}).items()}

# offset of the first OBJ tile for each bank
BASE = {1061:0x253c0, 1453:0x6930, 1638:0x138,983:0xd428,
        1289:0x7670,984:0x2430,1065:0x2720,971:0x108,976:0xe8,1637:0x12998}
# Each piece is given in screen order. Original OAM entries can overlap.
# bitmap() is supplied by fontrender.py using the pixel fonts in fonts/.

def pack(grid,x,y):
    return bytes(grid[j][i]+16*grid[j][i+1] for j in range(y,y+8)
                 for i in range(x,x+8,2))

def unpack(data,offset,w,h):
    return [[(data[offset+32*((y//8)*(w//8)+x//8)+4*(y%8)+x%8//2]>>(4*(x%2)))&15
             for x in range(w)] for y in range(h)]

def paste(grid,x,y,label):
    for j,row in enumerate(label):
        grid[y+j][x:x+len(row)]=row

# Small faces used only at their native sizes.
CARD_FONT="04B_03__.TTF"
MARKS="ÁÉÍÓÚÑ"
MARKS_OFF=str.maketrans(MARKS,"AEIOUN")
GUIDE_FONT="ImpactfulBits.ttf"
# Title logo: palette indices of the original black ink and white border.
INK,WHITE=65,253

# Room for a letter on the pause buttons, where it differs from the usual 85.
PAUSE_WIDTH={"M":125,"I":42,"-":45,"N":95,"A":100,"V":112,"E":75,"L":75}

def pause_letter(ch,wide,high):
    """One brush letter at most `wide` pixels across, cropped to its ink."""
    # Letters with slanted strokes fill up first; they get a thinner brush.
    weight=.5 if ch in "AMNRV" else .72
    narrow=1.0
    while True:
        ink=brushfont.draw((48,high+6),[(ch,8,2,high,narrow,0)],weight,.2,
                           detail=16,feather=.22)
        left,_,right,_=ink.point(lambda v:255 if v>=120 else 0).getbbox()
        if right-left<=wide: return ink.crop((left,2,right,2+high))
        narrow-=.02

def pause_button(text,data,tile):
    """A 32x32 pause button: black brush letters on the original's wave pattern.

    Pixels under or beside the Japanese ink come from the other four buttons,
    or from the mirror image: ink only darkens, so the lightest one is clean.
    """
    old=[unpack(data,BASE[983]+512*k,32,32) for k in range(5)]
    grid=[[max(g[y][i] for g in old for i in (x,31-x)) for x in range(32)] for y in range(32)]
    own=old[tile//16]
    for y in range(32):
        for x in range(32):
            if min(own[j][i] for j in range(max(0,y-1),min(32,y+2))
                   for i in range(max(0,x-1),min(32,x+2)))>6: grid[y][x]=own[y][x]
    rows=text.split("|")
    high,step={1:(15,0),2:(12,13)}[len(rows)]
    mask=Image.new("L",(26,26))
    for n,row in enumerate(rows):
        # Every letter is fitted by itself, so one pixel always parts them.
        room=24-(len(row)-1)
        unit=min(high/100,room/sum(PAUSE_WIDTH.get(ch,85) for ch in row))
        letters=[pause_letter(ch,max(2,round(PAUSE_WIDTH.get(ch,85)*unit)),high) for ch in row]
        x=(26-sum(m.width for m in letters)-len(row)+1)//2
        y=(26-high-step*(len(rows)-1)+1)//2+n*step
        for m in letters:
            mask.paste(m,(x,y))
            x+=m.width+1
    # All five wave palettes at 0xde28 use 1 for black and 14 for
    # their lightest dye. Keep narrow stems dark on the coloured waves.
    mask=mask.point([min(255,round(v*1.24)) for v in range(256)])
    paint_menu(grid,mask,range(14,0,-1),3,3)
    return grid

def controls(files,base,labels):
    import guides
    d=files[983]
    # Each screen consists of 48 4x4-tile blocks. Rebuild the local dictionary
    # so editing a shared tile cannot change unrelated parts of the artwork.
    m=base+0x6020
    cells=[]
    for j in range(48):
        block=struct.unpack_from("<H",d,m+1536+2*j)[0]
        assert block==47-j
        for k in range(16):
            p=m+block*32+2*k
            attr=struct.unpack_from("<H",d,p)[0]
            ix=(attr&1023)-320
            assert 0<=ix<704
            x,y=j%8*32+k%4*8,j//8*32+k//4*8
            cells.append((p-m,x,y,attr&0xf000))
    img=guides.impact_page(files,*labels) if base else guides.controls_page(files,labels)
    pointers=bytearray(1536)
    tiles={}
    for p,x,y,flags in cells:
        ix=tiles.setdefault(pack(img,x,y),len(tiles))
        assert ix<704
        struct.pack_into("<H",pointers,p,flags|(320+ix))
    return {base:b"".join(tiles),m:bytes(pointers)}

def picture(points,grid,paper):
    """Pixels of a card's picture: the traced outline minus the paper around it."""
    image=Image.new("1",(64,64))
    ImageDraw.Draw(image).polygon(points,fill=1,outline=1)
    keep={(x,y) for y in range(64) for x in range(64) if image.getpixel((x,y))}
    near=lambda x,y:((x+1,y),(x-1,y),(x,y+1),(x,y-1))
    todo=[p for p in keep if not keep.issuperset(near(*p))]
    while todo:
        x,y=p=todo.pop()
        if x>14 and p in keep and grid[y][x]==paper:
            keep.discard(p)
            todo+=near(x,y)
    return keep

def card_label(grid,text,top):
    """White lettering with a dark edge, readable on every paper colour."""
    ink=[]
    rows=text.split("|")
    pitch=8 if any(ch in MARKS for ch in rows[-1]) and len(rows)>1 else 7
    for n,row in enumerate(rows):
        # The small face is drawn at its native size.  It has no accents, so
        # they are added two rows above the plain letter.
        plain=row.translate(MARKS_OFF)
        label=bitmap(plain,42,11,1,0,0,font=CARD_FONT,size=8)
        dots=[(x,y) for y in range(11) for x in range(42) if label[y][x]==1]
        first=min(y for x,y in dots)
        ink+=[(11+x,top+pitch*n+y-first) for x,y in dots]
        left=min(x for x,y in dots)
        for k,ch in enumerate(row):
            if ch in MARKS:
                x=11+left+(line_mask(plain[:k]+"I",8,CARD_FONT)[1]-2 if k else 0)
                ink+=[(x+1,top+pitch*n-2),(x+2,top+pitch*n-2)]
    for x,y in ink:
        for j in range(y-1,y+2): grid[j][x-1:x+2]=[1]*3
    for x,y in ink: grid[y][x]=15

def gear(files):
    for row in (ROOT/"translation/gear.tsv").read_text(encoding="utf8").splitlines()[1:]:
        num,paper,text,outline=row.split("\t")
        n,paper=int(num),int(paper)
        bank=min(992+n//5,996)
        off=0x210+n%5*2048 if n<20 else 0x480+(n-20)*2048
        grid=unpack(files[bank],off,64,64)
        if n in (4,14,19):
            # Restore the frame that the diagonal upgrade stamp crosses.
            for y in range(5): grid[y][34:49]=[grid[y][32]]*15
            for y in range(10,52): grid[y][49:64]=grid[52][49:64]
        if outline=="-":
            # NO GEAR / NO ITEM: keep the background's own vertical gradient.
            back=[Counter(row[15:17]+row[47:49]).most_common(1)[0][0] for row in grid]
            keep=set()
        else:
            back=[paper]*64
            keep=picture([tuple(map(int,p.split(","))) for p in outline.split()],grid,paper)
        for y in range(5,55):
            for x in range(15,49):
                if (x,y) not in keep: grid[y][x]=back[y]
        # On the map screen the L and R tags cover the card down to row 12.
        card_label(grid,text,26 if outline=="-" else 14)
        yield bank,off,b"".join(pack(grid,x,y) for y in range(0,64,8) for x in range(0,64,8))
    # Small seal and scroll emblem are drawn directly on the item artwork.
    for n,x,y,w,h,fg,bg,text in [(29,25,10,26,14,0,5,"SUERTE"),(42,11,14,21,25,1,12,"ARTE")]:
        off=0x480+(n-20)*2048
        grid=unpack(files[996],off,64,64)
        if n==29:
            for j in range(34):
                for i in range(21,55):
                    if (i-38)**2+(j-16)**2<=16**2:grid[j][i]=5
        paste(grid,x,y,bitmap(text,w,h,fg,0,bg))
        yield 996,off,b"".join(pack(grid,i,j) for j in range(0,64,8) for i in range(0,64,8))

# The logo's letters: (y, height, narrowing, tilt), staggered like ゴエモン.
LOGO_LEFT,LOGO_GAP=36,.8
LOGO_LETTERS=[(46,48,.665,-4),(54,40,.67,3),(47,44,.645,-2),(51,46,.655,2),(46,42,.67,-4),(50,46,.645,3)]
# GOEMON from top to bottom, in the emblem's gold, orange and red, and its shine.
LOGO_FIRE=[(255,222,74),(255,173,49),(239,82,41),(181,24,24)]
LOGO_SHINE=(255,247,198)
# Small lines: (x, y, height, narrowing).
SUBTITLE=[(38,103,12,.76),(40,119,12,.76),(38,34,11,.92)]

def logo(d):
    """Rebuild the logo screen: the emblem without its Japanese lettering
    (art/title_emblem.png, palette indices of the original) and the English."""
    name,*lines=(ROOT/"translation/title.txt").read_text(encoding="utf8").splitlines()
    image=Image.open(ROOT/"art/title_emblem.png")
    assert image.mode=="P" and image.size==(256,192)
    flat=image.tobytes()
    grid=[list(flat[y*256:y*256+256]) for y in range(192)]
    letters,x=[],LOGO_LEFT
    assert len(name)==len(LOGO_LETTERS)
    for ch,(y,high,narrow,tilt) in zip(name,LOGO_LETTERS):
        letters.append((ch,x,y,high,narrow,tilt))
        x+=brushfont.LOGO[ch][0]*narrow*high/100+LOGO_GAP
    big=brushfont.draw(image.size,letters,.95,.4,glyphs=brushfont.LOGO,detail=12,feather=.22)
    small=brushfont.draw(image.size,[l for text,at in zip(lines,SUBTITLE,strict=True)
                                     for l in brushfont.row(text,*at)],1,.35,detail=16,feather=.27)
    # Soft edges are blended with the emblem and matched to its own palette.
    flat=image.getpalette()
    colour=[tuple(flat[3*i:3*i+3]) for i in range(256)]
    usable=sorted({v for row in grid for v in row}-{0})
    nearest={}
    def flat_layers(layers):
        return [(mask,Image.new("RGB",image.size,colour[INK if dark else WHITE])) for mask,dark in layers]
    layers=flat_layers(brushfont.raised(big))
    for letter in letters:
        mask=brushfont.draw(image.size,[letter],.95,.4,glyphs=brushfont.LOGO,detail=12,feather=.22)
        layers+=brushfont.painted(mask,LOGO_FIRE,LOGO_SHINE)
    layers+=flat_layers([(brushfont.grow(small,1.3),False),(small,True)])
    layers=[(mask.load(),paint.load()) for mask,paint in layers]
    for y in range(192):
        for x in range(256):
            cover=[(m[x,y],c[x,y]) for m,c in layers if m[x,y]]
            if not cover: continue
            under=colour[grid[y][x]]
            if not grid[y][x]:
                # The scene behind shows through here, so the edge stays crisp.
                if max(a for a,c in cover)<128: continue
                under=colour[WHITE]
            for a,c in cover:
                under=tuple(round(u+(v-u)*a/255) for u,v in zip(under,c))
            if under not in nearest:
                nearest[under]=min(usable,key=lambda i:sum((u-v)**2 for u,v in zip(under,colour[i])))
            grid[y][x]=nearest[under]
    # Keep the tiles still in use where they are and reuse the freed slots.
    cells=[(x,y,0x210c0+struct.unpack_from("<H",d,0x214a0+2*(y//32*8+x//32))[0]*32
            +2*(y//8%4*4+x//8%4)) for y in range(0,192,8) for x in range(0,256,8)]
    wanted={}
    for x,y,at in cells:
        tile=bytes(v for row in grid[y:y+8] for v in row[x:x+8])
        assert wanted.setdefault(at,tile)==tile,(x,y)
    kept,fresh={},[]
    for at,tile in wanted.items():
        src=struct.unpack_from("<H",d,at)[0]
        o=0x190c0+64*(src&1023)
        mask=(7 if src&1024 else 0)|(56 if src&2048 else 0)
        if bytes(d[o+(k^mask)] for k in range(64))==tile: kept[src&1023]=at
        else: fresh.append((at,tile))
    free=(k for k in range(512) if k not in kept)
    slots={}
    for at,tile in fresh:
        if tile not in slots:
            slots[tile]=next(free)
            yield 0x190c0+64*slots[tile],tile
        yield at,struct.pack("<H",slots[tile])

# Title plaques: cream lettering on a dark edge; the others are the reverse.
PALE_TITLES={"MINIJUEGOS","OPCIONES","JEFES","IMPACT"}

def title_label(text,art,colours):
    """One wooden plaque of the title screen, over the empty plank."""
    h,w=len(art),len(art[0])
    main=w>=120
    high=21 if main else 18
    middle,centre=h/2,w/2
    if main:
        # The original artwork is centred on the plank; its sprites are not.
        rows=[y for y,row in enumerate(art) if sum(map(bool,row))>w//2]
        columns=[x for x in range(w) if sum(bool(row[x]) for row in art)>8]
        middle=(rows[0]+rows[-1]+1)/2
        centre=(columns[0]+columns[-1]+1)/2
    natural=brushfont.natural_width(text)*high/100
    narrow=min(1,(2*min(centre,w-centre)-(5 if main else 10))/natural)
    x=centre-natural*narrow/2
    # Condensed lines need lighter strokes to keep the letters open.
    weight=max(.8,min(1.1,1.1*narrow+.15))
    ink=brushfont.draw((w,h),brushfont.row(text,x,middle-high/2,high,narrow),
                       weight,.35,detail=16,feather=.36)
    rim=brushfont.grow(ink,2).load()
    ink=ink.load()
    # Use the plank's warm shades from shadow through cream. The plank
    # animates separately, so fade the rim towards mid-brown at its edge.
    ramp=(1,2,3,5,8,11,12,13,14) if main else (1,2,3,5,8,12,13,14,15)
    levels=[sum(colours[i]) for i in ramp]
    shades=[ramp[min(range(len(ramp)),key=lambda i:abs(levels[i]-v*levels[-1]/255))]
            for v in range(256)]
    pale=text in PALE_TITLES
    grid=[[0]*w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            a=rim[x,y]
            if a<55: continue
            light=ink[x,y] if pale else 255-ink[x,y]
            grid[y][x]=shades[(light*a+116*(255-a))//255]
    return grid

def mirrored(grid,box,x0,x1):
    """Fill box with the clean columns x0..x1 repeated back and forth."""
    n=x1-x0
    for y in range(box[1],box[3]):
        source=grid[y][x0:x1]
        for x in range(box[0],box[2]):
            k=(x-x0)%(2*n)
            grid[y][x]=source[k if k<n else 2*n-1-k]

def row_ramp(art,skip):
    """The commonest lettering index of each row, top to bottom."""
    rows=[Counter(v for v in row if v not in skip) for row in art]
    used=[y for y,c in enumerate(rows) if sum(c.values())>4]
    return [rows[y].most_common(1)[0][0] for y in range(used[0],used[-1]+1)]

def ramped(ramp,mask):
    _,top,_,bottom=mask.getbbox()
    return lambda y:ramp[max(0,min(len(ramp)-1,(y-top)*len(ramp)//(bottom-top)))]

# Minigame plaques: the part of each that is lettering, not artwork.
GAME_TEXT={"IMPACT":(46,155),"QUARTH":(42,130),"SALIR":(5,75),"SPACE|MANBOW":(25,155)}
# The coloured rays around the white burst of light behind the lettering.
RAYS={"IMPACT":(6,9,6,6,9),"QUARTH":(5,7,10,7,5,10),"SPACE|MANBOW":(7,5,7,10,7)}
# Palettes (file, offset) of the soft-edged labels.
COLOURS={"game":(1637,0x176b8),"SALIR":(1637,0x176d8),"tab":(1289,0x7440),
         "RESTABLECER":(1289,0x7460),"VOLVER":(1289,0x7480),
         "title":(1289,0xe670),"heading":(1289,0x7420),"ESTÉREO":(1289,0xe690),"MONO":(1289,0xe690)}
SPEAKER={"ESTÉREO":6,"MONO":4}
# Row on which the original centres each label of the small option plank.
OPTION_ROW={"RESTABLECER":23,"VOLVER AL TÍTULO":12,"LISTO":11}

def burst(art,x0,x1,y0,y1,rays,wide=.34):
    """Rays of colour around a ragged white glow, as behind the original titles."""
    cx,cy=(x0+x1)/2,(y0+y1)/2
    for y in range(y0,y1):
        for x in range(x0,x1):
            dx,dy=x+.5-cx,y+.5-cy
            turn=(atan2(dy*1.6,dx)/(2*pi)+.5)*60
            # The glow ends in points that follow the rays.
            point=abs(turn%3-1.5)/1.5
            lit=hypot(dx/((x1-x0)*wide),dy/((y1-y0)*.8))<.9+.25*point
            art[y][x]=15 if lit else rays[int(turn)%len(rays)]

def plaque(style,text,art,scale,files):
    """Letter one label over its original art, with the Japanese removed."""
    h,w=len(art),len(art[0])
    colours=palette(files[COLOURS[style][0]],COLOURS[style][1]) if style in COLOURS else None
    if text in COLOURS and style!="shaded":
        colours=palette(files[COLOURS[text][0]],COLOURS[text][1])
    if style=="game":
        x0,x1=GAME_TEXT[text]
        for y in range(h):
            edge=min(y,h-1-y)
            # EXIT keeps its own gradient.
            art[y][x0:x1]=[(1,1,15,15,1)[edge] if edge<5 else art[y][6]]*(x1-x0)
        city="|" in text
        if text in RAYS: burst(art,x0,x1,5,h-5,RAYS[text],.26 if city else .34)
        if city:
            # The night skyline with lit windows runs on along the bottom.
            for x in range(x0,x1):
                roof=(8,8,8,5,5,10,10,10,10,6,6,6,9,9,4,4,4,7,7,7,7)[(x-x0)%21]
                for y in range(h-5-roof,h-5):
                    window=x%3==1 and (h-y)%3==0 and (x*7+y*5)%11<7
                    art[y][x]=6 if window else 1
        mask=menu_mask(text,x1-x0,h-10-2*city,scale,2,
                        weight=1.2 if city else 1 if text in RAYS else None)
        soften(art,mask,1,15,2,colours,x0,5)
    elif style=="tab":
        if w>150:
            mirrored(art,(30,3,160,21),8,30)
        else:
            for y in range(4,20): art[y][10:78]=[art[y][9]]*68
        soften(art,menu_mask(text,w-24,24,scale,2),1,15,2,colours,8)
    elif style=="heading":
        ramp=row_ramp([row[24:136] for row in art],{0,1,2,3,15})
        art=[[row[0]]*w for row in art]
        mask=menu_mask(text,w-10,26,scale,2,weight=.95)
        soften(art,mask,ramped(ramp,mask),1,2,colours,5)
    elif style=="option":
        art=[[0]*w for _ in range(h)]
        # The original leaves the right end of the sprites empty.
        mask=menu_mask(text,w*23//25,18,scale,2)
        soften(art,mask,1,15,2,palette(files[1289],0x11df0),0,OPTION_ROW[text]-9)
    elif style=="file":
        # The selected and disabled palettes at 0x8490 and 0x84b0
        # share the same index order, from dark ink to white paper.
        art=[[0]*w for _ in range(h)]
        soften(art,menu_mask(text,w,h,scale,2),1,15,2,palette(files[1453],0x8490))
    elif style=="choice":
        mirrored(art,(10,0,w-4,h),1,10)
        paint_menu(art,menu_mask(text,w,h,scale,0),range(1,16))
    elif colours:
        # Like the original, the lettering sits in the upper part of its sprite.
        art=[[0]*w for _ in range(h)]
        # Plain Back buttons elsewhere share a caption with the Options tab.
        mask=menu_mask(text,w,24,scale,2) if style=="title" else brush_mask(text,w,24,scale,soft=True)
        soften(art,mask,SPEAKER.get(text,1),15,2,colours)
    else:
        ramp=row_ramp(art,{0,1,15}) if style=="shaded" else [1]
        art=[[0]*w for _ in range(h)]
        # IMPACT's box is wider than the title plaque behind it.
        margin=6 if text=="IMPACT" else 0
        mask=brush_mask(text,w-2*margin,h,scale)
        stamp(art,mask,ramped(ramp,mask),[(15,2)],margin)
    return art

def overlay(result,manual):
    """Lay hand-edited ranges over the generated ones, patching any overlap."""
    for (bank,at),data in manual.items():
        end=at+len(data)
        for (b,lo),old in list(result.items()):
            hi=lo+len(old)
            if b==bank and lo<end and at<hi:
                a,z=max(lo,at),min(hi,end)
                result[b,lo]=old[:a-lo]+data[a-at:z-at]+old[z-lo:]
        if len(result.get((bank,at),b""))<len(data):
            result[bank,at]=data

def writes(files):
    result={}
    sections=set()
    manual={}
    if GRAPHIC_OVERRIDES.exists():
        stored=json.loads(GRAPHIC_OVERRIDES.read_text(encoding="utf8"))
        sections=set(stored.get("sections",[]))
        manual={(int(key.split(":")[0]),int(key.split(":")[1],16)):bytes.fromhex(value)
                for key,value in stored.get("writes",{}).items()}
    def enabled(section):
        return section not in sections
    def put(bank,offset,data):
        assert 0<=offset<=len(files[bank])-len(data)
        assert result.setdefault((bank,offset),data)==data,(bank,hex(offset))
    if enabled("interface"):
        for at,x in [(0x6890,51),(0x6898,19),(0x68b0,51),(0x68b8,19)]:
            put(1453,at,struct.pack("<h",x))
    if enabled("gear"):
        for bank,off,data in gear(files):
            put(bank,off,data)
    if enabled("guides"):
        import guides
        for bank,off,data in guides.writes(files):
            put(bank,off,data)
    if enabled("bosses"):
        for line in (ROOT/"translation/bosses.tsv").read_text(encoding="utf8").splitlines()[1:]:
            bank,card,side,name=line.split("\t")
            bank=int(bank)
            off=BASE[bank]+2048*int(card)
            grid=unpack(files[bank],off,64,64)
            x=4 if side=="left" else 31
            strip=bitmap(name,56,29,15,0,1,font=GUIDE_FONT,size=13)
            paste(grid,x,4,[list(row) for row in zip(*strip[::-1])])
            put(bank,off,b"".join(pack(grid,i,j) for j in range(0,64,8) for i in range(0,64,8)))
    # Location and town signs share one lettering style (tools/signs.py).
    import signs
    for (bank,off),data in signs.writes(files).items():
        if bank!=signs.LOCATIONS or enabled("locations"):
            put(bank,off,data)
    if enabled("title"):
        for off,data in logo(files[1061]):
            put(1061,off,data)
    if enabled("stations"):
        for off,data in strips(files[1453]):
            put(1453,off,data)
    if enabled("interface"):
        # The volume plank is two rows of sprites: (upper tile, lower tile, width).
        # The high mark straddles two of them.
        for parts,at,symbol in [([(0x1c0,0x180,64)],21,"-"),
                                ([(0xc0,0x80,64),(0x60,0x40,32)],53,"+")]:
            sheets=[unpack(files[1289],0x7670+a*32,w,64)+unpack(files[1289],0x7670+b*32,w,64)
                    for a,b,w in parts]
            grid=[sum(rows,[]) for rows in zip(*sheets)]
            mask=[[45<=y<68 and at-2<=x<at+24 for x in range(len(grid[0]))] for y in range(128)]
            fill(grid,mask,ROW)
            mark=Image.new("L",(22,18))
            mark.paste(255,(4,8,18,12))
            if symbol=="+": mark.paste(255,(9,3,13,17))
            stamp(grid,mark,1,[(15,2)],at,46)
            left=0
            for a,b,w in parts:
                for j in range(40,72,8):
                    t=a if j<64 else b
                    for i in range(0,w,8):
                        if left+i+8>at-2 and left+i<at+24:
                            put(1289,0x7670+t*32+32*(j%64//8*(w//8)+i//8),pack(grid,left+i,j))
                left+=w
        # The original's 音量設定 follows the name; that sprite is empty now, so the
        # names (music, effects, voices) move to the middle of the plank.
        for at,x in ((0x7508,-32),(0x7558,16),(0x7560,-48),(0x75a8,-32)):
            put(1289,at,struct.pack("<h",x))
    # Center the new single-word labels on the animated title plaques:
    # PLAY, SEND, SOUND, TEST, BOSS, IMPACT.
    PLAQUE_SHIFT={0x26c:(-29,6),0x2bc:(-27,1),0x33c:(-7,-12),0x334:(-7,-12),
                  0x384:(-18,-13),0x37c:(-18,-13),0x2e4:(-4,-4),0x2dc:(-4,-4),
                  0x314:(-4,-4),0x304:(-4,-4)}
    if enabled("interface"):
        for at in range(0x24690,0x253c0,8):
            x,y,k,s=struct.unpack_from("<hhHH",files[1061],at)
            if k in PLAQUE_SHIFT:
                dx,dy=PLAQUE_SHIFT[k]
                put(1061,at,struct.pack("<hh",x+dx,y+dy))
    if enabled("controls"):
        labels=(ROOT/"translation/controls.tsv").read_text(encoding="utf8").splitlines()[1:]
        for base,items in [(0,[s.split("\t") for s in labels[:9]]),
                           (0x6680,[s.split("\t")[1] for s in labels[9:]])]:
            for at,data in controls(files,base,items).items():
                put(983,at,data)
    if enabled("interface"):
      rows=[l.split("\t") for l in (ROOT/"translation/interface.tsv").read_text(encoding="utf8").splitlines()[1:]]
      def box(style,layout):
          ps=[list(map(int,p.split(":")[1:])) for p in layout.split(",")]
          w=max(x+pw for x,y,pw,ph in ps); h=max(y+ph for x,y,pw,ph in ps)
          return {"tab":(w-8,22),"heading":(w,20),"option":(w*23//25,17)}.get(style,(w,h))
      def group(num,style,layout):
          # Labels shown together share one size: same file, style and height;
          # wide title plaques (main menu, GAME OVER) form their own group.
          w,h=box(style,layout)
          return num,style,h,w>=120
      def game_scale(text):
          x0,x1=GAME_TEXT[text]
          return fit([(text,x1-x0,{"SALIR":22,"SPACE|MANBOW":35}.get(text,38))],limit=3,squeeze=.62)
      BRUSH={"title","option","choice","tab","heading","file"}
      # Labels shown together also share one brush scale.
      inner={"tab":(28,4),"heading":(10,0),"choice":(8,3)}
      scales={}
      for num,style,layout,text in rows:
          if style in BRUSH and style!="game" and text!="-":
              w,h=box(style,layout)
              a,b=inner.get(style,(0,0))
              scales.setdefault(group(num,style,layout),[]).append((text,w-a,h-b))
      scales={k:fit(v,0 if k[1]=="choice" else 2) for k,v in scales.items()}
      for num,style,layout,text in rows:
        bank=int(num)
        if style=="slot":
            # Map cells are 8 pixels to the left of the source tile sheet.
            y=int(layout)
            grid=unpack(files[bank],0,256,192)
            for j in range(y+1,y+14):
                for i in range(36,101):
                    if grid[j][i]>3: grid[j][i]=1
            # Only these entries in save.dat's paper palette follow the red ink.
            mask=menu_mask(text,60,15,1.05,0)
            mask=mask.crop(mask.getbbox())
            assert mask.height<=13 and mask.width<=60, text
            paint_menu(grid,mask,(1,4,8,11,15),68-mask.width//2,y+(15-mask.height)//2)
            for j in range(y//8,(y+14)//8+1):
                for i in range(4,13):
                    put(bank,(j*32+i)*32,pack(grid,i*8,j*8))
            continue
        pieces=[]
        for piece in layout.split(","):
            t,x,y,w,h=piece.split(":")
            pieces.append((int(t,16),int(x),int(y),int(w),int(h)))
        w=max(x+pw for t,x,y,pw,ph in pieces)
        h=max(y+ph for t,x,y,pw,ph in pieces)
        key=group(num,style,layout)
        colors={"title":(1,15,0),"file":(1,15,0),"pause":(15,0,2)}
        start=BASE[bank]
        if style=="option":
            start=0xe7d0
        if style in ("tab","heading"):
            start=0x27a0
        if (key in scales or style=="game") and text!="-":
            art=[[0]*w for _ in range(h)]
            for t,x,y,pw,ph in reversed(pieces):
                paste(art,x,y,unpack(files[bank],start+t*32,pw,ph))
            if style=="choice":
                # YES has the wider clean end of the shared texture.
                paste(art,0,0,unpack(files[bank],start+0x2c*32,32,16))
            if style=="tab" and w>150:
                # The music tab has the widest clean ends of the shared pattern.
                for t,x in ((0xb4,128),(0xd4,64),(0xf4,0)):
                    paste(art,x,0,unpack(files[bank],start+t*32,64,32))
            # Back buttons share the file style but use other palettes.
            how=style
            if bank==1065:
                how="shaded"
            elif style in ("title","file") and bank not in (1289,1453):
                how="plain"
            grid=title_label(text,art,palette(files[bank],0x2c640)) if bank==1061 else plaque(how,text,art,
                        game_scale(text) if style=="game" else scales[key],files)
        else:
            grid=[[colors[style][2]]*w for _ in range(h)]
        if style=="pause":
            grid=pause_button(text,files[bank],pieces[0][0])
        covered=set()
        for t,x,y,pw,ph in pieces:
            part=[[0]*pw for _ in range(ph)]
            for j in range(ph):
                for i in range(pw):
                    if (x+i,y+j) not in covered:
                        part[j][i]=grid[y+j][x+i]
                        covered.add((x+i,y+j))
            for j in range(0,ph,8):
                for i in range(0,pw,8):
                    put(bank,start+t*32,pack(part,i,j))
                    t+=1
    for (bank,offset),data in manual.items():
        assert 0<=offset<=len(files[bank])-len(data),(bank,hex(offset))
    overlay(result,manual)
    return result
