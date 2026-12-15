"""Render ROM sprite tiles in display order for side-by-side review."""
from PIL import Image,ImageDraw
import struct
from plates import plate_specs
from check_rom import ROOT

def bank(path):
    with path.open("rb") as f:
        f.seek(0x48)
        f.seek(struct.unpack("<I",f.read(4))[0]+985*8)
        a,b=struct.unpack("<II",f.read(8))
        f.seek(a)
        return f.read(b-a)

def decode(data,width,widths,offsets):
    img=Image.new("RGB",(width,16),"#c0c6cd")
    start=width
    for w,off in zip(widths,offsets):
        start-=w
        for y in range(16):
            for x in range(w):
                p=off+32*((y//8)*(w//8)+x//8)+4*(y%8)+x%8//2
                value=(data[p]>>(4*(x%2)))&15
                if value:
                    img.putpixel((start+x,y),((value-1)*255//14,)*3)
    return img

if __name__=="__main__":
    jp=bank(ROOT/"rom/goemon.nds")
    en=bank(ROOT/"build/goemon-court.nds")
    specs=list(plate_specs())
    for page in range(0,len(specs),36):
        group=specs[page:page+36]
        canvas=Image.new("RGB",(960,54*((len(group)+2)//3)),"#f3f6fa")
        draw=ImageDraw.Draw(canvas)
        for i,(name,w,widths,offs) in enumerate(group):
            x,y=320*(i%3),54*(i//3)
            draw.text((x+5,y),f"{offs[0]:05X}   {name}",fill="#134166")
            for j,bank_data in enumerate([jp,en]):
                tile=decode(bank_data,w,widths,offs)
                canvas.paste(tile.resize((w*2,32),Image.Resampling.NEAREST),(x+5+j*155,y+16))
        canvas.save(ROOT/f"work/bank{page//36}.png")
