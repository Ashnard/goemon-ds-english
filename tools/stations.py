"""Rebuild the seven scrolling route maps used on the file screen."""
from collections import Counter
import struct
from check_rom import ROOT
from fontrender import fit_line_mask

# Microserif when it fits whole, else a smaller native pixel face.
STATION_MAX_SIZE = 10


def panel(name, w, h):
    assert len(name)*4+2 <= h, name
    grid = [[1 if min(x, y, w-1-x, h-1-y) == 0 else 14 for x in range(w)]
            for y in range(h)]
    mask, bw, bh = fit_line_mask(name, h-2, w-2, None, STATION_MAX_SIZE)
    mp = mask.load()
    # Rotate the fitted horizontal label clockwise into the vertical panel.
    x0 = 1 + (w-2 - bh) // 2
    y0 = 1 + (h-2 - bw) // 2
    for y in range(bh):
        for x in range(bw):
            # Keep the tiny station lettering at native resolution. Use
            # the map's ochre shades to soften stair steps between stems.
            value = 1 if mp[x, y] else 14
            if value == 14:
                sides = sum(bool(mp[i, j]) for i, j in
                            ((x-1,y), (x+1,y), (x,y-1), (x,y+1))
                            if 0 <= i < bw and 0 <= j < bh)
                if sides >= 2:
                    value = 10
            if value != 14:
                gx = x0 + (bh - 1 - y)
                gy = y0 + x
                if 0 < gx < w-1 and 0 < gy < h-1:
                    grid[gy][gx] = value
    return grid

def strips(d):
    from interface import pack,unpack,paste
    labels=(ROOT/"translation/stations.tsv").read_text(encoding="utf8").splitlines()[1:]
    base=0xced0
    for n,size in enumerate((0x2d60,0x2c20,0x28e0,0x26a0,0x2d00,0x2a00,0x2840)):
        m=base+size+(32 if n==0 else 0)
        blocks=struct.unpack_from("<48H",d,m)
        counts=Counter(blocks)
        origin=640 if n%2 else 256
        start=m+96
        end=start+32*len(counts)
        grid=[[0]*256 for _ in range(192)]
        def cells():
            for j,b in enumerate(blocks):
                for k in range(16):
                    yield j%8*32+k%4*8,j//8*32+k//4*8,32*b+2*k
        for x,y,p in cells():
            a=struct.unpack_from("<H",d,start+p)[0]
            i=(a&1023)-origin
            assert 0<=i<size//32
            tile=unpack(d,base+i*32,8,8)
            if a&1024:tile=[r[::-1] for r in tile]
            if a&2048:tile.reverse()
            paste(grid,x,y,tile)
        for line in labels:
            num,x,y,h,name=line.split("\t")
            if int(num)!=n:continue
            x,y,h=int(x),int(y),int(h)
            if n==4 and name=="FUTAGAWA":
                # Align the panel to the 8 px tile column so its border
                # reuses neighbouring dictionary tiles (fits 360/360).
                x-=2
            w=22 if name in ("HAGURE","ARAI","HAKONE","KYOTO") else 16
            if n==5 and 0<=x<220:
                # Cover whole background tiles to free dictionary space.
                w=(x+w+7)//8*8-x//8*8
                x=x//8*8
            height=max(h,len(name)*4+2)
            top=y
            bottom=min(192,y+height)
            def shared(v):
                return any(counts[blocks[v//32*8+i//32]]>1 for i in range(max(x,0),min(256,x+w)))
            while bottom>y+h and shared(bottom-1):bottom-=1
            top=min(top,bottom-height)
            assert top>=0 and not any(shared(v) for v in range(top,bottom)),name
            for j,row in enumerate(panel(name,w,bottom-top),top):
                for i,v in enumerate(row,x):
                    if 0<=i<256:grid[j][i]=v
        refs=bytearray(end-start)
        tiles={}
        aliases={}
        for x,y,p in cells():
            tile=pack(grid,x,y)
            if tile not in aliases:
                k=tiles[tile]=len(tiles)
                rows=[r[x:x+8] for r in grid[y:y+8]]
                for flag in (0,1024,2048,3072):
                    flip=rows[::-1] if flag&2048 else rows
                    if flag&1024:flip=[r[::-1] for r in flip]
                    aliases.setdefault(pack(flip,0,0),flag|(origin+k))
            struct.pack_into("<H",refs,p,0xf000|aliases[tile])
        assert len(tiles)*32<=size,(n,len(tiles),size//32)
        yield base,b"".join(tiles)
        yield start,bytes(refs)
        base=end
    assert base==0x21570
