"""Build, check and package a release into <repo>-releases/<version>/,
a folder beside the repository.

    python -X utf8 tools/release.py rc1

Runs check, fit, build and verify, makes the xdelta patch, re-applies it to the
clean dump and compares, then writes a zip holding only the patch and a readme.
Needs one xdelta3 executable in tools/xdelta3/. Nothing is uploaded.
"""
import hashlib
import re
import subprocess
import sys
import zipfile
import zlib

from check_rom import BUILT, ROOT

CLEAN = ROOT / "rom/goemon.nds"

README = """Goemon DS - English translation, {version}

An unofficial fan translation of "Ganbare Goemon: Tokaidochu Oedo
Tengurigaeshi no Maki" for the Nintendo DS (A5EJ). This download is a patch.
It contains no game; you need your own dump.

HOW TO APPLY
Use an xdelta3 patcher, such as Delta Patcher, with your clean dump as the
original file and this patch:

    {patch}

Or, on the command line:

    xdelta3 -d -B 67108864 -s clean.nds {patch} "{rom}"

Clean dump: {clean_size:,} bytes
    CRC32 {clean_crc}
    MD5   {clean_md5}
    SHA-1 {clean_sha}

Patched game:
    CRC32 {built_crc}
    SHA-1 {built_sha}

Start a fresh game from a cold boot; do not load an old savestate. To keep a
normal save from an earlier version, give it the same name as the game file.

{changes}TRANSLATED
Story, towns, shops, storybook, menus, item and boss cards, signs, minigame and
Goemon Impact graphics, chapter cards and end credits.

KNOWN ISSUES
- Tested in the DeSmuME emulator. Earlier builds were tried on a real DS, where
  a white flash sometimes shows between dialogue lines. The cause is unknown.
- Most later story and town scenes were checked as data, not played through.
- A few signs in the scenery and an officer's handheld prop are in Japanese.
- The two minigames sent to a second DS are still in Japanese.
- On the title's Minigames and Options submenus, a sliver of the plaque behind
  shows between the two buttons. The original has the same flaw.

CREDITS
Fonts: GrapeSoda, Microserif and Comicoro by jeti (fontenddev.com), CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/, drawn into the game's graphics;
04B_03 by Yuji Oshimoto, freeware; Impactful Bits and Nano Bits by SpicyGame
Studios, CC0. This patch is free and may not be sold.

This translation was made largely with AI agents, under human direction.
"""


def run(*args):
    print(">", " ".join(str(a) for a in args[-1:]), flush=True)
    subprocess.run([str(a) for a in args], check=True, cwd=ROOT)


def digests(data):
    return (f"{zlib.crc32(data):08X}", hashlib.md5(data).hexdigest(),
            hashlib.sha1(data).hexdigest())


def main(version):
    if not re.fullmatch(r"[\w.-]+", version) or version.startswith("."):
        sys.exit(f"bad version: {version}")
    tools = sorted((ROOT / "tools/xdelta3").glob("xdelta3*.exe"))
    if len(tools) != 1:
        sys.exit("expected one xdelta3 executable in tools/xdelta3/")
    xdelta, = tools
    out = ROOT.parent / f"{ROOT.name}-releases" / version
    if out.exists():
        sys.exit(f"{out} already exists; pick a new version or remove it")
    for tool in ("check.py", "fit.py", "build.py", "verify.py"):
        run(sys.executable, "-X", "utf8", ROOT / "tools" / tool)
    out.mkdir(parents=True)
    stem = f"goemon-ds-english-{version}"
    patch, rom, again = out / f"{stem}.xdelta", out / BUILT.name, out / "reapplied.tmp"
    built = BUILT.read_bytes()
    # -N keeps the relocated font referenced from the clean dump; -A drops file names.
    run(xdelta, "-e", "-f", "-N", "-9", "-A", "-B", 67108864, "-s", CLEAN, BUILT, patch)
    run(xdelta, "-d", "-f", "-B", 67108864, "-s", CLEAN, patch, again)
    same = again.read_bytes() == built
    again.unlink()
    if not same:
        sys.exit("the patch does not reproduce the build")
    rom.write_bytes(built)
    clean = CLEAN.read_bytes()
    clean_crc, clean_md5, clean_sha = digests(clean)
    built_crc, _, built_sha = digests(built)
    notes = ROOT / "docs" / f"{version}-changes.txt"
    changes = notes.read_text(encoding="utf8").strip() + "\n\n" if notes.exists() else ""
    readme = README.format(version=version.upper(), changes=changes, patch=patch.name, rom=rom.name, clean_size=len(clean),
                           clean_crc=clean_crc, clean_md5=clean_md5, clean_sha=clean_sha,
                           built_crc=built_crc, built_sha=built_sha)
    (out / "README.txt").write_text(readme, encoding="utf8", newline="\r\n")
    archive = out / f"{stem}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(patch, patch.name)
        z.write(out / "README.txt", "README.txt")
    for path in (patch, rom, archive):
        print(f"{hashlib.sha1(path.read_bytes()).hexdigest()}  {path.stat().st_size:>10,}  {path.name}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
