#!/usr/bin/env python3
# spec: OVR-5
"""Run: python -I test_dolphin_wii_pointer.py  (no Thor). The Wii pointer (the remote's IR, on the right stick) is a game
and system setting: es_features.cfg offers "wii pointer" for both Wii cores, so it becomes a settings row with no code
of its own, and start_dolphin_wii.sh turns on Dolphin's Relative Input with the stick's click as Recenter unless the
setting is "absolute". A custom profile is left as the user bound it. How it feels in games is checked on a Thor."""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import thor_settings as ts  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
ts.FEATURES = f"{ROOT}/packages/ui/emulationstation/config/common/es_features.cfg"
ts.GPU_DRIVERS = ()
SCRIPT = f"{ROOT}/packages/emulators/standalone/dolphin-sa/scripts/start_dolphin_wii.sh"
PROFILES = f"{ROOT}/packages/emulators/standalone/dolphin-sa/config/SM8550/WiiControllerProfiles"

for core in ("dolphin-sa-wii", "dolphin-qt-wii"):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ts.dump_features("dolphin", core)
    row = next((f for f in json.loads(out.getvalue()) if f["key"] == "wii_pointer"), None)
    assert row, f"no wii_pointer row for {core}"
    assert row["label"] == "Wii pointer (right stick)", row
    assert row.get("default") == "Stays put", row
    assert sorted(c[1] for c in row["choices"]) == ["absolute", "relative"], row

src = open(SCRIPT).read()
assert re.search(r'^WII_POINTER=\$\(get_setting wii_pointer "\$\{PLATFORM\}" "\$\{GAME\}"\)$', src, re.M), \
    "start_dolphin_wii.sh doesn't read wii_pointer"
block = re.search(r"^  # Wii pointer.*?^  fi$", src, re.M | re.S)
assert block, "no Wii pointer block in start_dolphin_wii.sh"


def run(profile, value, con):
    with tempfile.TemporaryDirectory() as d:
        ini = f"{d}/WiimoteNew.ini"
        with open(ini, "w") as f:
            f.write(open(f"{PROFILES}/{profile}").read())
        script = f'CONF_DIR={d}; CON="{con}"; WII_POINTER="{value}"\n{block.group(0)}'
        subprocess.run(["bash", "-c", script], check=True)
        # Run twice: a second launch must not stack the lines.
        subprocess.run(["bash", "-c", script], check=True)
        return open(ini).read()


for profile in ("hremote.ini", "vremote.ini", "nunchuck.ini"):
    for value in ("", "relative", "default"):
        ini = run(profile, value, profile[:-4])
        assert ini.count("IR/Relative Input = True\n") == 1, (profile, value, ini)
        assert ini.count("IR/Recenter = `Thumb R`\n") == 1, (profile, value, ini)
    ini = run(profile, "absolute", profile[:-4])
    assert "IR/Relative Input" not in ini and "IR/Recenter" not in ini, (profile, ini)
    assert "IR/Up = `Right Y+`" in ini, ini   # the stick still aims, absolutely

# The stick's click isn't bound to anything else in the shipped profiles
for name in os.listdir(PROFILES):
    assert "Thumb R" not in open(f"{PROFILES}/{name}").read(), name

# A custom profile keeps whatever the user set, even a leftover Relative Input line
with tempfile.TemporaryDirectory() as d:
    with open(f"{d}/WiimoteNew.ini", "w") as f:
        f.write("[Wiimote1]\nIR/Right = `Right X+`\nIR/Relative Input = False\n")
    subprocess.run(["bash", "-c", f'CONF_DIR={d}; CON="custom"; WII_POINTER=""\n{block.group(0)}'], check=True)
    assert open(f"{d}/WiimoteNew.ini").read() == "[Wiimote1]\nIR/Right = `Right X+`\nIR/Relative Input = False\n"
print("OK")
