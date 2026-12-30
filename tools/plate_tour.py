"""Read every built nameplate and stage its real tiles in DeSmuME."""
import struct
import sys
from PIL import Image
from check_rom import ROOT, BUILT
from nameplates import read_rom_file, decode_plate
from plates import plate_specs, _grid

OUT = ROOT / "work/brush-test"
SHAPES = {8: (0x8000, 0), 16: (0, 0x4000), 32: (0x4000, 0x8000)}
# The portrait palette includes two slightly warm grays.
RAMP = (0, 0, 16, 41, 49, 66, 82, 99, 115, 132, 148, 165, 181, 206, 231, 255)


def tour(check=False):
    OUT.mkdir(parents=True, exist_ok=True)
    data = read_rom_file(BUILT)
    script = ["local plates = {"]
    labels = []
    for i, (name, w, widths, offsets) in enumerate(plate_specs(), 1):
        grid = decode_plate(data, w, widths, offsets)
        assert grid == _grid(name, w), name
        labels.append(f"{i*3}\t{name}\t{w}")
        left = 46 - w//2
        if check:
            image = Image.open(OUT / "tour" / f"f{i*3:06}.png").convert("RGB")
            errors = []
            for y,row in enumerate(grid):
                for x,v in enumerate(row):
                    if v:
                        rgb = image.getpixel((left+x, 161+y))
                        gray = RAMP[v]
                        if rgb != (gray + (8 if v in (6,12) else 0),gray,gray):
                            errors.append((x,y,v,rgb))
            assert not errors, (i, name, len(errors), errors[:1])
        script.append("{")
        x = left+w
        for pw, off in zip(widths, offsets, strict=True):
            x -= pw
            a,b = SHAPES[pw]
            words = struct.unpack_from(f"<{2*pw}I", data, off)
            script.append("{" + f"{a+161},{b+x}," + ",".join(map(str,words)) + "},")
        script.append("},")
    assert len(labels) == 130
    script.append("""}
-- Restore frame 6000 of the ui.txt cold boot. Top-screen palette 5
-- and the two portrait label slots are already active in this scene.
L.on_frame(function(n)
  local row = plates[math.ceil(n/3)]
  if not row then return end
  for k,slot in ipairs({0,1,2}) do
    local p = 0x07000400 + 8*slot
    local part = row[k]
    if part then
      if k==3 then
        -- Keep the extra label sprite ahead of the portrait. Relocate
        -- the equipment icon to an unused slot for this frame.
        memory.writedword(0x070007f8,memory.readdword(p))
        memory.writeword(0x070007fc,memory.readword(p+4))
      end
      local tile = ({0xc0,0xc8,0x3f0})[k]
      for j=3,#part do
        memory.writedword(0x06600000+32*tile+4*(j-3),part[j])
      end
      memory.writeword(p,part[1])
      memory.writeword(p+2,part[2])
      memory.writeword(p+4,0x5400+tile)
    elseif k<3 then
      memory.writeword(p,0x200)
    end
  end
end)""")
    (OUT/"tour.lua").write_text("\n".join(script), encoding="ascii")
    (OUT/"frames.tsv").write_text("\n".join(labels), encoding="utf8")
    print(len(labels), "nameplates verified", "in screenshots" if check else "in ROM")


if __name__ == "__main__":
    tour("--check" in sys.argv)
