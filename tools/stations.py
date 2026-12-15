"""Rebuild the seven scrolling route maps used on the file screen."""
from collections import Counter
import struct
from check_rom import ROOT

SMALL=dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "25755 65656 34443 65556 74647 74644 34553 55755 72227 11152 55655 44447 57755 57555 25552 65644 25573 65655 34216 72222 55557 55552 55775 55255 55222 71247".split()))

def panel(name,w,h):
    assert len(name)*4+2<=h,name
    grid=[[1 if min(x,y,w-1-x,h-1-y)==0 else 14 for x in range(w)] for y in range(h)]
    for j,ch in enumerate(name):
        for r,c in enumerate(SMALL[ch]):
            for col in range(3):
                if int(c)&(4>>col):
                    x=(w-10)//2+8-r*2
                    y=(h-len(name)*4+1)//2+4*j+col
                    grid[y][x:x+2]=[1,1]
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
