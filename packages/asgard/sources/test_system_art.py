# spec: HOME-3
# requires: cmd:python3
"""Run: python -I test_system_art.py  (no Thor): Asgard's own console art. The theme package installs art/ over Art Book
Next's, so these win: Ports, PC, Tools, Switch and Switch 2 artwork in the theme's format (454x1080, RGBA with its slanted strip)
and the PC, Switch and Switch 2 logos, plain wordmarks (paths, no text, so no font is needed). With Pillow and fontTools, asgard-art.py
draws them again and the pixels must match what's committed: the art is its script's, not a hand-edited file."""
import os
import struct
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
THEME = os.path.abspath(os.path.join(HERE, "../../ui/themes/es-theme-art-book-next"))
ART = f"{THEME}/art"
NAMES = ("ports", "pc", "tools", "switch", "switch2")


def png_header(path):
    with open(path, "rb") as f:
        data = f.read(33)
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", path
    width, height, depth, colour = struct.unpack(">IIBB", data[16:26])
    return width, height, depth, colour


# installed over the theme's
mk = open(f"{THEME}/package.mk").read()
art_cp = mk.index("cp ${PKG_DIR}/art/artwork-default/*.png ${INSTALL}/usr/share/themes/${PKG_NAME}/_inc/systems/artwork-default/")
logo_cp = mk.index("cp ${PKG_DIR}/art/logos/*.svg ${INSTALL}/usr/share/themes/${PKG_NAME}/_inc/systems/logos/")
assert mk.index("cp -rf *") < art_cp < logo_cp

# the theme's format: 454x1080, 8-bit RGBA
assert sorted(os.listdir(f"{ART}/artwork-default")) == sorted(n + ".png" for n in NAMES), os.listdir(f"{ART}/artwork-default")
for n in NAMES:
    assert png_header(f"{ART}/artwork-default/{n}.png") == (454, 1080, 8, 6), (n, png_header(f"{ART}/artwork-default/{n}.png"))
LOGOS = ("pc", "switch", "switch2")
assert sorted(os.listdir(f"{ART}/logos")) == sorted(n + ".svg" for n in LOGOS), os.listdir(f"{ART}/logos")
logos = {n: open(f"{ART}/logos/{n}.svg").read() for n in LOGOS}
for n, logo in logos.items():
    assert "<path" in logo and "<text" not in logo and "font" not in logo and "fill: rgb(255, 255, 255)" in logo, (n, logo[:300])

# drawn by the script: the same pixels again (the theme's alpha comes from its ports.png, which our ports.png carries)
try:
    from PIL import Image
    import fontTools  # noqa: F401
except ImportError:
    print("ok (Pillow or fontTools missing: the art wasn't drawn again)")
    sys.exit(0)
with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(f"{tmp}/systems/artwork-default")
    Image.open(f"{ART}/artwork-default/ports.png").save(f"{tmp}/systems/artwork-default/ports.png")
    subprocess.run([sys.executable, f"{THEME}/scripts/asgard-art.py", f"{tmp}/systems", f"{tmp}/out"], check=True)
    for n in NAMES:
        a = Image.open(f"{ART}/artwork-default/{n}.png").convert("RGBA")
        b = Image.open(f"{tmp}/out/artwork-default/{n}.png").convert("RGBA")
        assert a.tobytes() == b.tobytes(), f"{n}.png isn't what asgard-art.py draws"
    for n, logo in logos.items():
        assert open(f"{tmp}/out/logos/{n}.svg").read() == logo, f"{n}.svg isn't what asgard-art.py draws"
print("ok")
