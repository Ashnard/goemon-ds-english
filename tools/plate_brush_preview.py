"""QA-only compact speaker type. Write sample ROMs exclusively under work/."""
import argparse
import struct
from PIL import Image, ImageChops
from check_rom import BUILT, ROOT
from plates import _grid as compact, _serialize, plate_specs
from platefont import lettering

OUT = ROOT / "work/brush-test"
SAMPLES = ["Yae", "Goemon", "Kin'emon", "Ebisumaru", "Horohoro Monk", "Omitsu's Father"]


def _grid(name, width):
    """Original pixel font for comparison with the production brush font."""
    ink, advance = lettering(name, width)
    left = (width - advance) // 2
    grid = [[0] * width for _ in range(16)]
    for i,j in ink:
        for y in range(j+1,j+4):
            for x in range(max(0,left+i-1),min(width,left+i+2)):
                grid[y][x] = 15
    for i,j in ink:
        grid[j+2][left+i] = 1
    return grid


def preview(monk=False):
    OUT.mkdir(parents=True, exist_ok=True)
    specs = list(plate_specs())
    sheet = Image.new("RGB", (150, 20 * len(SAMPLES)), "#bba982")
    for i, name in enumerate(SAMPLES):
        width = next(w for n,w,*_ in specs if n == name)
        for k, grid in enumerate((_grid(name,width), compact(name,width))):
            for y,row in enumerate(grid):
                for x,v in enumerate(row):
                    if v:
                        sheet.putpixel((k*75 + (75-width)//2+x, 20*i+2+y), (round((v-1)*255/14),)*3)
    sheet.resize((600, sheet.height*4), Image.Resampling.NEAREST).save(OUT/"study.png")
    original = BUILT.read_bytes()
    fat, = struct.unpack_from("<I", original, 72)
    base, = struct.unpack_from("<I", original, fat+985*8)
    jobs = (("old-monk", SAMPLES[-2], False), ("new-monk", SAMPLES[-2], True)) if monk else (
        ("sample", None, True), ("old-long", SAMPLES[-1], False), ("new-long", SAMPLES[-1], True))
    for file, staged, brush in jobs:
        image = bytearray(original)
        for n,w,parts,offsets in specs:
            if n not in SAMPLES[:4] or (staged and n != "Kin'emon"):
                continue
            grid = (compact if brush else _grid)(staged or n,w)
            x = w
            for pw,off in zip(parts,offsets,strict=True):
                x -= pw
                image[base+off:base+off+pw*8] = _serialize(grid,x,pw)
        (OUT/(file+".nds")).write_bytes(image)


def check_shots():
    """Check matched cold-boot captures from tools/routes/ui.txt."""
    pairs = [("base", "sample", n) for n in (13050, 7500, 5550, 7650)]
    pairs += [("old-monk", "new-monk", 6300), ("old-long", "new-long", 5550)]
    for name, (old, new, frame) in zip(SAMPLES, pairs, strict=True):
        path = f"f{frame:06}.png"
        a, b = [Image.open(OUT / folder / path).convert("RGB") for folder in (old, new)]
        box = ImageChops.difference(a, b).getbbox()
        print(name, box)
        assert box and 0 <= box[0] < box[2] <= 88 and 155 <= box[1] < box[3] <= 179
        shades = {r for _, (r,g,blue) in b.crop(box).getcolors(4096) if r == g == blue}
        assert len(shades) >= 5, (name, shades)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--monk", action="store_true", help="stage Horohoro Monk in the trial")
    parser.add_argument("--check", action="store_true", help="verify matched emulator captures")
    args = parser.parse_args()
    if args.check:
        check_shots()
    else:
        preview(args.monk)
