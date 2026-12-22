"""Compile menu captions into the game's own 4bpp tiles without moving any data."""
from collections import Counter
import json
from check_rom import ROOT
import struct
from stations import strips
from PIL import Image, ImageDraw
from cardstyle import brush_mask, fit, line, stamp
from fontrender import bitmap, group_font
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
GUIDE_FONT="ImpactfulBits.ttf"
# Title logo: palette indices of the original black ink and white border.
INK,WHITE,LOGO_CENTRE,LOGO_BASE=65,253,128,96

def controls(d,base,labels):
    # Each screen consists of 48 4x4-tile blocks. Rebuild the local dictionary
    # so editing a shared tile cannot change unrelated parts of the artwork.
    m=base+0x6020
    img=[[0]*256 for _ in range(192)]
    cells=[]
    for j in range(48):
        block=struct.unpack_from("<H",d,m+1536+2*j)[0]
        assert block==47-j
        for k in range(16):
            p=m+block*32+2*k
            attr=struct.unpack_from("<H",d,p)[0]
            ix=(attr&1023)-320
            assert 0<=ix<704
            tile=unpack(d,base+ix*32,8,8)
            if attr&1024: tile=[row[::-1] for row in tile]
            if attr&2048: tile.reverse()
            x,y=j%8*32+k%4*8,j//8*32+k//4*8
            paste(img,x,y,tile)
            cells.append((p-m,x,y,attr&0xf000))
    if base==0:
        for y in range(8,174):
            img[y]=[15]*256
        # Keep the existing border, match red button stamps to palette entry 4.
        for j,(key,caption) in enumerate(labels):
            x=10+124*(j%2) if j<8 else 61
            y=12+32*(j//2)
            wide=42 if j<8 else 54
            paste(img,x,y,bitmap(key,wide,22,15,0,4,font=GUIDE_FONT,size=13))
            paste(img,x+wide+2,y,bitmap(caption,70 if j<8 else 94,22,1,0,15,
                                      font=GUIDE_FONT,size=13))
    else:
        for x,y,w,h,t,pad in [(0,6,256,28,labels[0],2),(0,34,37,114,labels[1],3),
                              (218,62,38,115,labels[2],3),(42,160,180,20,labels[3],2)]:
            paste(img,x,y,bitmap(t,w,h,1,0,15,pad=pad))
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
    for n,row in enumerate(text.split("|")):
        # The small face is drawn at its native size.
        label=bitmap(row,42,11,1,0,0,font=CARD_FONT,size=8)
        dots=[(x,y) for y in range(11) for x in range(42) if label[y][x]==1]
        first=min(y for x,y in dots)
        ink+=[(11+x,top+7*n+y-first) for x,y in dots]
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
    for n,x,y,w,h,fg,bg,text in [(29,25,10,26,14,0,5,"LUCK"),(42,11,14,21,25,1,12,"ART")]:
        off=0x480+(n-20)*2048
        grid=unpack(files[996],off,64,64)
        if n==29:
            for j in range(34):
                for i in range(21,55):
                    if (i-38)**2+(j-16)**2<=16**2:grid[j][i]=5
        paste(grid,x,y,bitmap(text,w,h,fg,0,bg))
        yield 996,off,b"".join(pack(grid,i,j) for j in range(0,64,8) for i in range(0,64,8))

def logo(d):
    """Rebuild the logo screen: the emblem without its Japanese lettering
    (art/title_emblem.png, palette indices of the original) and the English."""
    name,first,second=(ROOT/"translation/title.txt").read_text(encoding="utf8").splitlines()
    image=Image.open(ROOT/"art/title_emblem.png")
    assert image.mode=="P" and image.size==(256,192)
    flat=image.tobytes()
    grid=[list(flat[y*256:y*256+256]) for y in range(192)]
    big=line(name,3.3,3.6)[0]
    stamp(grid,big.crop((-4,-4,big.width+4,big.height+4)),INK,[(WHITE,3),(INK,1)],
          LOGO_CENTRE-big.width//2-4,LOGO_BASE-round(16*3.6)-4)
    # Staggered so that both lines stay inside the emblem's own map blocks.
    for text,x,y in ((first,38,136),(second,102,158)):
        stamp(grid,brush_mask(text,148,24,1.35),INK,[(WHITE,2),(INK,1)],x,y)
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
GAME_TEXT={"IMPACT":(46,155),"QUARTH":(42,130),"EXIT":(5,75),"SPACE|MANBOW":(29,155)}

def plaque(style,text,art,scale):
    """Letter one label over its original art, with the Japanese removed."""
    h,w=len(art),len(art[0])
    if style=="game":
        x0,x1=GAME_TEXT[text]
        for y in range(h):
            edge=min(y,h-1-y)
            # Its own gradient for EXIT, the main background colour otherwise.
            back=art[y][6] if text=="EXIT" else 9 if text=="IMPACT" else 10
            art[y][x0:x1]=[(1,1,15,15,1)[edge] if edge<5 else back]*(x1-x0)
        stamp(art,brush_mask(text,x1-x0,h-10,scale),1,[(15,2)],x0,5)
    elif style=="tab":
        if w>150:
            mirrored(art,(30,3,160,21),8,30)
        else:
            for y in range(4,20): art[y][10:78]=[art[y][9]]*68
        stamp(art,brush_mask(text,w-24,24,scale),1,[(15,2)],8)
    elif style=="heading":
        ramp=row_ramp([row[24:136] for row in art],{0,1,2,3,15})
        art=[[row[0]]*w for row in art]
        mask=brush_mask(text,w-16,26,scale)
        stamp(art,mask,ramped(ramp,mask),[(1,2)],8)
    elif style=="choice":
        mirrored(art,(10,0,w-4,h),1,10)
        stamp(art,brush_mask(text,w,h,scale,0),15)
    else:
        ramp=row_ramp(art,{0,1,15}) if style=="shaded" else [1]
        art=[[0]*w for _ in range(h)]
        # IMPACT's box is wider than the title plaque behind it.
        margin=6 if text=="IMPACT" else 0
        mask=brush_mask(text,w-2*margin,h,scale)
        stamp(art,mask,ramped(ramp,mask),[(15,2)],margin)
    return art

def guides(files):
    labels=(ROOT/"translation/guides.tsv").read_text(encoding="utf8").splitlines()[1:]
    assert len(labels)==6
    rows=[l.split("\t") for l in labels]
    pairs=[p.split(" ",1) for h,k in rows for p in k.split("|")]
    head=group_font([(h,228,27,0,2) for h,k in rows])
    keyf=group_font([(k,60,23,0,2) for k,a in pairs])
    actf=group_font([(a,126,23,0,2) for k,a in pairs])
    for bank,base,maps,limit,red in [(1637,0,[(0,0x6020)],768,4),
            (1637,0x6620,[(i+1,0xe640+0x600*i) for i in range(4)],1024,4),
            (974,0,[(5,0x6020)],768,5)]:
        data=files[bank]
        tiles={bytes(32):0}
        for idx,m in maps:
            heading,labels_text=labels[idx].split("\t")
            keys=labels_text.split("|")
            grid=[[15]*256 for _ in range(192)]
            paste(grid,14,15,bitmap(heading,228,27,15,0,red,pad=2,font=head[0],size=head[1]))
            for j,pair in enumerate(keys):
                key,action=pair.split(" ",1)
                y=55+((4-len(keys))*15)+j*30
                paste(grid,36,y,bitmap(key,60,23,15,0,red,pad=2,font=keyf[0],size=keyf[1]))
                paste(grid,98,y,bitmap(action,126,23,1,0,15,pad=2,font=actf[0],size=actf[1]))
            refs=bytearray(1536)
            for j in range(768):
                x,y=j%32,j//32
                k=(47-(y//4*8+x//4))*16+y%4*4+x%4 if bank==974 else j
                if y in (0,23):
                    value=struct.unpack_from("<H",data,m+2*k)[0]
                    off=base+(value&1023)*32
                    tile=bytes(data[off:off+32])
                    flags=value&0xfc00
                else:
                    tile=pack(grid,x*8,y*8)
                    flags=0
                struct.pack_into("<H",refs,k*2,flags|tiles.setdefault(tile,len(tiles)))
            yield bank,m,bytes(refs)
        assert len(tiles)<=limit
        yield bank,base,b"".join(tiles)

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
        for bank,off,data in guides(files):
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
    # Center the new single-word labels on the animated title plaques:
    # PLAY, SEND, SOUND, TEST, BOSS, IMPACT.
    PLAQUE_SHIFT={0x26c:(-29,2),0x2bc:(-27,-2),0x33c:(-7,-16),0x334:(-7,-16),
                  0x384:(-18,-16),0x37c:(-18,-16),0x2e4:(0,-8),0x2dc:(0,-8),
                  0x314:(-4,-8),0x304:(-4,-8)}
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
            for at,data in controls(files[983],base,items).items():
                put(983,at,data)
    if enabled("interface"):
      rows=[l.split("\t") for l in (ROOT/"translation/interface.tsv").read_text(encoding="utf8").splitlines()[1:]]
      RIM={"file":15}
      def box(style,layout):
          ps=[list(map(int,p.split(":")[1:])) for p in layout.split(",")]
          w=max(x+pw for x,y,pw,ph in ps); h=max(y+ph for x,y,pw,ph in ps)
          return {"tab":(w-8,22),"heading":(w,20)}.get(style,(w,h))
      def group(num,style,layout):
          # Labels shown together share one size: same file, style and height;
          # wide title plaques (main menu, GAME OVER) form their own group.
          w,h=box(style,layout)
          return num,style,h,w>=120
      def game_scale(text):
          x0,x1=GAME_TEXT[text]
          return fit([(text,x1-x0,38 if text!="EXIT" else 22)],limit=2.6)
      members={}
      for num,style,layout,text in rows:
          if style in RIM:
              w,h=box(style,layout)
              members.setdefault(group(num,style,layout),[]).append((text,w,h,RIM[style],0))
      sizes={k:group_font(v) for k,v in members.items()}
      BRUSH={"title","option","choice","tab","heading"}
      # Labels shown together also share one brush scale.
      inner={"tab":(16,2),"heading":(16,0)}
      scales={}
      for num,style,layout,text in rows:
          if style in BRUSH and style!="game" and text!="-":
              w,h=box(style,layout)
              a,b=inner.get(style,(0,0))
              scales.setdefault(group(num,style,layout),[]).append((text,w-a,h-b))
      scales={k:fit(v,0 if k[1]=="choice" else 2) for k,v in scales.items()}
      for num,style,layout,text in rows:
        bank=int(num)
        font,fsize=sizes[group(num,style,layout)] if style in RIM else (None,None)
        if style=="slot":
            # Map cells are 8 pixels to the left of the source tile sheet.
            y=int(layout)
            grid=unpack(files[bank],0,256,192)
            for j in range(y+1,y+14):
                for i in range(36,101):
                    if grid[j][i]>3: grid[j][i]=1
            stamp(grid,brush_mask(text,64,15,1.3,0),15,(),36,y-1)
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
        colors={"title":(1,15,0),"file":(1,15,0),"choice":(15,0,1),"pause":(15,0,2)}
        start=BASE[bank]
        if style=="option":
            start=0xe7d0
            style="title"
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
            grid=plaque("shaded" if bank==1065 else style,text,art,
                        game_scale(text) if style=="game" else scales[key])
        else:
            grid=bitmap("" if text=="-" or style=="pause" else text,w,h,*colors[style],
                         font=font,size=fsize)
        if style=="pause":
            # Same small face as the item cards, lines kept close together.
            n=8*len(text.split("|"))+1
            paste(grid,0,(h-n)//2,bitmap(text,w,n,*colors[style],font=CARD_FONT,size=8))
        if style=="pause":
            for j in range(h):
                for i in range(w):
                    edge=min(i,j,h-1-j,w-1-i)
                    if edge==0: grid[j][i]=1
                    elif edge==1: grid[j][i]=14
                    elif grid[j][i]==2: grid[j][i]=6+(h-j)//7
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
