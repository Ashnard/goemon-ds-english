"""Compile menu captions into the game's own 4bpp tiles without moving any data."""
import json
from check_rom import ROOT
from lettering import SHAPES
import struct
from stations import strips
from fontrender import bitmap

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
from fontrender import group_font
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
            paste(img,x,y,bitmap(key,wide,22,15,0,4,2,font=GUIDE_FONT,size=13))
            paste(img,x+wide+2,y,bitmap(caption,70 if j<8 else 94,22,1,0,15,2,
                                      font=GUIDE_FONT,size=13))
    else:
        for x,y,w,h,t,pad in [(0,6,256,28,labels[0],2),(0,34,37,114,labels[1],3),
                              (218,62,38,115,labels[2],3),(42,160,180,20,labels[3],2)]:
            paste(img,x,y,bitmap(t,w,h,1,0,15,2,pad=pad))
    pointers=bytearray(1536)
    tiles={}
    for p,x,y,flags in cells:
        ix=tiles.setdefault(pack(img,x,y),len(tiles))
        assert ix<704
        struct.pack_into("<H",pointers,p,flags|(320+ix))
    return {base:b"".join(tiles),m:bytes(pointers)}

def gear(files):
    for line in (ROOT/"translation/gear.tsv").read_text(encoding="utf8").splitlines()[1:]:
        num,bg,fg,height,text,coords=line.split("\t")
        n=int(num)
        bank=min(992+n//5,996)
        off=0x210+n%5*2048 if n<20 else 0x480+(n-20)*2048
        grid=unpack(files[bank],off,64,64)
        poly=[] if coords=="-" else [tuple(map(int,p.split(","))) for p in coords.split()]
        if n in (4,14,19):
            # Restore the paper edge behind the old diagonal upgrade stamp.
            for y in range(0,56):
                grid[y][44:64]=grid[y][0:20][::-1] if y<20 else grid[15][0:20][::-1]
        for y in range(5,55):
            for x in range(15,49):
                inside=False
                for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
                    if (b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b):
                        inside=not inside
                if not inside:
                    grid[y][x]=int(bg)
        # Six-letter labels need 35 pixels. Use the full face only for those.
        width=35 if max(map(len,text.split("|")))>5 else 30
        # One face at its native size keeps every card legible. Fitted sizes
        # distort the pixel fonts (KUNAI read as RUMAI).
        lines=text.split("|")
        label=bitmap(text,width,min(int(height),8*len(lines)+4 if len(lines)>1 else 99),
                     int(fg),0,int(bg),2,font=CARD_FONT,size=8)
        paste(grid,(64-width)//2,20 if n in (3,8,13,18,28) else 6,label)
        yield bank,off,b"".join(pack(grid,x,y) for y in range(0,64,8) for x in range(0,64,8))
    # Small seal and scroll emblem are drawn directly on the item artwork.
    for n,x,y,w,h,fg,bg,text in [(29,25,10,26,14,0,5,"LUCK"),(42,11,14,21,25,1,12,"ART")]:
        off=0x480+(n-20)*2048
        grid=unpack(files[996],off,64,64)
        if n==29:
            for j in range(34):
                for i in range(21,55):
                    if (i-38)**2+(j-16)**2<=16**2:grid[j][i]=5
        paste(grid,x,y,bitmap(text,w,h,fg,0,bg,1))
        yield 996,off,b"".join(pack(grid,i,j) for j in range(0,64,8) for i in range(0,64,8))

def locations(d):
    names=(ROOT/"translation/locations.tsv").read_text(encoding="utf8").splitlines()[1:]
    # Original plate frames use tiles 48-67 hex. Allocate new lettering around
    # those two sprites, reusing the original count and size of all objects.
    first=0x1a30
    blank=0
    yield first,bytes(512)
    cursor=16
    group=[]
    n=0
    for p in range(0,first,8):
        x,y,t,s=struct.unpack_from("<hhHH",d,p)
        if x!=0 or t not in (0x48,0x58):
            group.append((p,s))
        if s!=0x85:
            continue
        idx,name=names[n].split("\t")
        assert int(idx)==n
        count=min(2,sum(s==0x84 for p,s in group))
        h=count*32
        if count==2 and len(name)<=7 and " " not in name:
            grid=[[0]*32 for _ in range(h)]
            step=min(12,h//len(name))
            for i,ch in enumerate(name):
                paste(grid,0,i*step,bitmap(ch,32,step-1,15,0,0,2))
        elif count==1:
            grid=bitmap(name,32,h,15,0,0,1)
        else:
            grid=[list(row) for row in zip(*bitmap(name,h,24,15,0,0,2)[::-1])]
            grid=[[0]*4+row+[0]*4 for row in grid]
        row=0
        for off,shape in reversed(group):
            if shape==0x84 and row<count:
                if cursor<0x68 and cursor+16>0x48: cursor=0x68
                yield off,struct.pack("<hhH",-4,5+row*32,cursor)
                yield first+32*cursor,b"".join(pack(grid,x,y+32*row) for y in range(0,32,8) for x in range(0,32,8))
                row+=1
                cursor+=16
            else:
                yield off+4,struct.pack("<H",blank)
        group=[]
        n+=1
    assert n==len(names)==96 and not group

def logo(d):
    # Only point the affected cells at new tiles. The original art, its
    # transparency, copyright and all shared blank blocks stay in place.
    title,subtitle=(ROOT/"translation/title.txt").read_text(encoding="utf8").splitlines()
    patches=[(96,0,bitmap(title,64,16,206,65,0,2)),
             (96,165,bitmap(subtitle,160,14,253,65,0,1))]
    updates={}
    for x,y,caption in patches:
        for j,row in enumerate(caption,y):
            for i,value in enumerate(row,x):
                if not value: continue
                b=struct.unpack_from("<H",d,0x214a0+2*(j//32*8+i//32))[0]
                assert b<30
                at=0x210c0+b*32+2*(j//8%4*4+i//8%4)
                if at not in updates:
                    src=struct.unpack_from("<H",d,at)[0]
                    o=0x190c0+64*(src&1023)
                    mask=(7 if src&1024 else 0)|(56 if src&2048 else 0)
                    updates[at]=bytearray(d[o+(k^mask)] for k in range(64))
                updates[at][j%8*8+i%8]=value
    for k,(at,tile) in enumerate(updates.items(),320):
        assert k<512
        yield at,struct.pack("<H",k)
        yield 0x190c0+64*k,bytes(tile)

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
            paste(grid,14,15,bitmap(heading,228,27,15,0,red,2,pad=2,font=head[0],size=head[1]))
            for j,pair in enumerate(keys):
                key,action=pair.split(" ",1)
                y=55+((4-len(keys))*15)+j*30
                paste(grid,36,y,bitmap(key,60,23,15,0,red,2,pad=2,font=keyf[0],size=keyf[1]))
                paste(grid,98,y,bitmap(action,126,23,1,0,15,2,pad=2,font=actf[0],size=actf[1]))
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
            strip=bitmap(name,56,29,15,0,1,2,font=GUIDE_FONT,size=13)
            paste(grid,x,4,[list(row) for row in zip(*strip[::-1])])
            put(bank,off,b"".join(pack(grid,i,j) for j in range(0,64,8) for i in range(0,64,8)))
    if enabled("locations"):
        # Location and town signs share one lettering style (tools/signs.py).
        import signs
        for (bank,off),data in signs.writes(files).items():
            put(bank,off,data)
    if enabled("logo"):
        for off,data in logo(files[1061]):
            put(1061,off,data)
    if enabled("stations"):
        for off,data in strips(files[1453]):
            put(1453,off,data)
    if enabled("interface"):
        for tile,w,x,symbol in [(0x1c0,64,32,"-"),(0x60,32,0,"+")]:
            # The high mark straddles the boundary of two adjacent sprites.
            mark=bitmap(symbol,22,20,15,1,4,2)
            for t,width,left,right,at in ([(tile,w,0,22,21)] if x else
                    [(0xc0,64,0,11,53),(tile,w,11,22,0)]):
                off=0x7670+t*32
                grid=unpack(files[1289],off,width,64)
                paste(grid,at,46,[row[left:right] for row in mark[:18]])
                for j in range(40,64,8):
                    for i in range(at//8*8,at+right-left,8):
                        put(1289,off+32*(j//8*(width//8)+i//8),pack(grid,i,j))
    # Center the new single-word labels on the animated title plaques.
    if enabled("interface"):
        for at in range(0x24690,0x253c0,8):
            x,y,k,s=struct.unpack_from("<hhHH",files[1061],at)
            if k in (0x26c,0x2bc,0x33c,0x334,0x384,0x37c):
                dx,dy={0x26c:(-29,8),0x2bc:(-27,4),0x33c:(-7,-9),
                       0x334:(-7,-9),0x384:(-18,-9),0x37c:(-18,-9)}[k]
                put(1061,at,struct.pack("<hh",x+dx,y+dy))
    if enabled("controls"):
        labels=(ROOT/"translation/controls.tsv").read_text(encoding="utf8").splitlines()[1:]
        for base,items in [(0,[s.split("\t") for s in labels[:9]]),
                           (0x6680,[s.split("\t")[1] for s in labels[9:]])]:
            for at,data in controls(files[983],base,items).items():
                put(983,at,data)
    if enabled("interface"):
      rows=[l.split("\t") for l in (ROOT/"translation/interface.tsv").read_text(encoding="utf8").splitlines()[1:]]
      RIM={"title":15,"option":15,"file":15,"choice":0,"game":15,"tab":15,"heading":1}
      def box(style,layout):
          ps=[list(map(int,p.split(":")[1:])) for p in layout.split(",")]
          w=max(x+pw for x,y,pw,ph in ps); h=max(y+ph for x,y,pw,ph in ps)
          return {"tab":(w-8,22),"heading":(w,20)}.get(style,(w,h))
      def group(num,style,layout):
          # Labels shown together share one size: same file, style and height;
          # wide title plaques (main menu, GAME OVER) form their own group.
          w,h=box(style,layout)
          return num,style,h,w>=120
      members={}
      for num,style,layout,text in rows:
          if style in RIM:
              w,h=box(style,layout)
              members.setdefault(group(num,style,layout),[]).append((text,w,h,RIM[style],0))
      sizes={k:group_font(v) for k,v in members.items()}
      for num,style,layout,text in rows:
        bank=int(num)
        font,fsize=sizes[group(num,style,layout)] if style in RIM else (None,None)
        if style=="slot":
            # Map cells are 8 pixels to the left of the source tile sheet.
            y=int(layout)
            grid=unpack(files[bank],0,256,192)
            paste(grid,36,y,[[1]*65 for _ in range(15)])
            paste(grid,38,y+2,bitmap(text,61,11,15,0,1))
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
        colors={"title":(1,15,0,3),"file":(1,15,0,2),"choice":(15,0,1,2),"pause":(15,0,2,1)}
        start=BASE[bank]
        if style=="option":
            start=0xe7d0
            style="title"
        if style=="game":
            grid=bitmap(text,w,h,1,15,12,3,font=font,size=fsize)
            for j in range(h):
                for i in range(w):
                    edge=min(i,j,w-i-1,h-j-1)
                    if edge<4:grid[j][i]=(1,1,15,1)[edge]
                    elif grid[j][i]==12:grid[j][i]=max(5,13-j//6)
        elif style in ("tab","heading"):
            start=0x27a0
            grid=[[0]*w for _ in range(h)]
            if style=="tab":
                paste(grid,4,1,bitmap(text,w-8,22,1,15,7,2,font=font,size=fsize))
                for y in (0,23):
                    grid[y][4:w-4]=[1]*(w-8)
            else:
                paste(grid,0,2,bitmap(text,w,20,14,1,0,2,font=font,size=fsize))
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
        result[(bank,offset)]=data
    return result
