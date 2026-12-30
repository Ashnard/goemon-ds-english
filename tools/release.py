"""Build, check and package a release into <repo>-releases/<version>/,
a folder beside the repository.

    python -X utf8 tools/release.py es-rc2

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

README = """Goemon DS - Traducción al español latinoamericano, {version}

Traducción no oficial, hecha por fans, de "Ganbare Goemon: Tokaidochu Oedo
Tengurigaeshi no Maki" para Nintendo DS (A5EJ). Esta descarga es un parche.
No contiene el juego; necesitas tu propia copia.

CÓMO APLICARLO
Usa un programa compatible con xdelta3, como Delta Patcher, con tu copia
limpia como archivo original y este parche:

    {patch}

O desde la línea de comandos:

    xdelta3 -d -B 67108864 -s clean.nds {patch} "{rom}"

Copia limpia: {clean_size:,} bytes
    CRC32 {clean_crc}
    MD5   {clean_md5}
    SHA-1 {clean_sha}

Juego con el parche:
    CRC32 {built_crc}
    SHA-1 {built_sha}

Empieza una partida nueva. Evita cargar estados guardados con otra versión.

QUÉ ESTÁ TRADUCIDO
La historia, los pueblos, las tiendas, el libro ilustrado, los menús, las
tarjetas de objetos y jefes, los letreros, los minijuegos, las batallas de
Goemon Impact, las tarjetas de capítulo y los créditos. Se conservan los
honoríficos (-san, -dono, -han).

PROBLEMAS CONOCIDOS
- La RC2 se probó en DeSmuME. En una DS real se han observado en versiones
  anteriores un destello blanco entre diálogos y un retrato incorrecto en Yui.
- La mayoría de las escenas se revisó como texto, sin jugarlas.
- Algunos letreros del escenario siguen en japonés.
- Los dos minijuegos que se envían a otra DS siguen en japonés.

CRÉDITOS
Fuentes: GrapeSoda, Microserif y Comicoro de jeti (fontenddev.com), CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/, dibujadas en los gráficos del
juego; 04B_03 de Yuji Oshimoto, freeware; Impactful Bits y Nano Bits de
SpicyGame Studios, CC0. Este parche es gratuito y no se puede vender.

Esta traducción se hizo en gran parte con agentes de IA, bajo dirección humana.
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
    stem = f"goemon-ds-spanish-{version.removeprefix('es-')}"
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
    readme = README.format(version=version.removeprefix("es-").upper(), patch=patch.name, rom=rom.name, clean_size=len(clean),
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
