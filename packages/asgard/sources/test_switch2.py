# spec: EMU-1 HOME-2
# requires: file:build/AsgardOS-SM8550.aarch64/toolchain/usr/local/qt6/lib/libQt6Quick.so cmd:cmake cmd:bash
"""Run: python -I test_switch2.py  (no Thor): the Switch 2 system. Its ES system (switch2, /storage/roms/switch2) is
registered with Lichii as its emulator; its art and logo are Asgard's own (Art Book Next has none, test_system_art.py);
and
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

# Its art and logo are Asgard's own (test_system_art.py)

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
