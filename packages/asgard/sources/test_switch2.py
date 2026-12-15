# spec: EMU-1 HOME-2
# requires: file:build/AsgardOS-SM8550.aarch64/toolchain/usr/local/qt6/lib/libQt6Quick.so cmd:cmake cmd:bash
"""Run: python -I test_switch2.py  (no Thor): the Switch 2 system. Its ES system (switch2, /storage/roms/switch2) is
registered with Lichii as its emulator; the theme package makes its logo from the Switch's (Art Book Next has none; its
artwork is Asgard's own, test_system_art.py); and
Home, offscreen, lists it as Nintendo Switch 2 with its games but not their updates or DLC, as it does for the Switch."""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, f"{REPO}/tools/test")
from home_harness import Root  # noqa: E402

# The system: its conf, and the metapackage registers it with Lichii as the default
conf = dict(re.findall(r'^(\w+)="(.*)"$', open(f"{REPO}/config/emulators/switch2.conf").read(), re.M))
assert conf["SYSTEM_NAME"] == "switch2" and conf["SYSTEM_PATH"] == "/storage/roms/switch2", conf
assert conf["SYSTEM_FULLNAME"] == "Nintendo Switch 2" and conf["SYSTEM_THEME"] == "switch2", conf
assert {".xci", ".nsp"} <= set(conf["SYSTEM_EXTENSION"].split()), conf
meta = open(f"{REPO}/packages/virtual/emulators/package.mk").read()
assert re.search(r"^\s*add_emu_core switch2 lichii lichii-sa true$", meta, re.M)
assert re.search(r"^\s*add_es_system switch2$", meta, re.M)

# Its logo: the theme package runs the script on its systems folder; the Switch's with the 2 added
theme = f"{REPO}/packages/ui/themes/es-theme-art-book-next"
assert "${PKG_DIR}/scripts/switch2-art.sh ${INSTALL}/usr/share/themes/${PKG_NAME}/_inc/systems" in open(f"{theme}/package.mk").read()
with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(f"{tmp}/logos")
    os.makedirs(f"{tmp}/artwork-default")
    open(f"{tmp}/artwork-default/switch.png", "wb").write(b"\x89PNG switch art")
    svg = ('<svg version="1.0" viewBox="0 0 264 74" xmlns="http://www.w3.org/2000/svg">\n  <g transform="matrix(1)">\n'
           '    <path d="M 1 1 Z" style="fill: rgb(255, 255, 255);"/>\n  </g>\n</svg>')
    open(f"{tmp}/logos/switch.svg", "w").write(svg)
    subprocess.run(["bash", f"{theme}/scripts/switch2-art.sh", tmp], check=True)
    assert not os.path.exists(f"{tmp}/artwork-default/switch2.png")   # its artwork is drawn, not the Switch's copied
    two = open(f"{tmp}/logos/switch2.svg").read()
    assert 'viewBox="0 0 304 74"' in two and two.count("<path") == 2 and two.index("M 1326") < two.index("  </g>"), two
    assert "M 1 1 Z" in two and open(f"{tmp}/logos/switch.svg").read() == svg       # the Switch's own logo is left alone
    # a Switch logo the edits don't fit fails the build instead of shipping one without the 2
    open(f"{tmp}/logos/switch.svg", "w").write(svg.replace("264 74", "200 50"))
    assert subprocess.run(["bash", f"{theme}/scripts/switch2-art.sh", tmp], capture_output=True).returncode != 0

# Home: the system with its game, not the update or the DLC next to it
with Root() as r:
    r.write("usr/config/emulationstation/es_systems.cfg",
            f"<systemList><system><name>switch2</name><fullname>{conf['SYSTEM_FULLNAME']}</fullname>"
            f"<path>{conf['SYSTEM_PATH']}</path><extension>{conf['SYSTEM_EXTENSION']}</extension><theme>switch2</theme>"
            "<emulators><emulator name=\"lichii\"><cores><core default=\"true\">lichii-sa</core></cores></emulator>"
            "</emulators></system></systemList>")
    for rom in ("Kart Game [0400ABCD12345000].xci", "Kart Game [0400ABCD12345800].nsp",
                "Kart Game Pack [0400ABCD12346001].nsp", "Kart Game [DLC] Track Pack.nsp"):
        r.write(f"storage/roms/switch2/{rom}", "rom")
    home = r.run("right")
    assert "library: 1 systems, 1 games" in home.log, home.log
    assert home.shows("Nintendo Switch 2"), home.texts
print("ok")
