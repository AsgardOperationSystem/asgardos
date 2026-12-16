#!/usr/bin/env python3
# spec: OVR-6
# requires: cmd:bash file:packages/asgardos/profile.d/001-functions
"""ARMSX2's settings (armsx2_settings.py, start_armsx2.sh): es_features.cfg holds the table's block; the launcher looks
each row up with the real get_setting and writes what's set into a copy of the image's PCSX2.ini; an unset row keeps
ARMSX2's own value; the next launch and the end of the game put back what was written, keeping a change made in
ARMSX2's own menu; the old 13 rows carry over at update."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGES = os.path.abspath(os.path.join(HERE, "../.."))
sys.path.insert(0, HERE)
import armsx2_settings as a  # noqa: E402

SHIPPED_INI = os.path.join(PACKAGES, "emulators/standalone/armsx2-sa/config/inputplumber/ARMSX2/inis/PCSX2.ini")
LAUNCHER = os.path.join(PACKAGES, "emulators/standalone/armsx2-sa/scripts/start_armsx2.sh")
FEATURES = os.path.join(PACKAGES, "ui/emulationstation/config/common/es_features.cfg")
FUNCTIONS = open(os.path.join(PACKAGES, "asgardos/profile.d/001-functions")).read()
GET_SETTING = re.search(r"^function get_setting\(\) \{.*?^\}", FUNCTIONS, re.M | re.S).group(0)
GET_SETTING = GET_SETTING.replace("local -a keys=() BASH_REMATCH", "local -a keys=()")   # an older host bash (see test_get_setting.py)
GET_SETTING = GET_SETTING.replace('<"${J_CONF}"', '<"${ASGARD_SYSTEM_CFG}"')

# --- the table -----------------------------------------------------------------------------------------------------
names = [r.name for r in a.TABLE]
assert len(names) == len(set(names)) and len(names) > 200, len(names)
assert len({(r.section, r.key if isinstance(r.key, str) else r.key[0]) for r in a.TABLE}) == len(names), "a key twice"
for r in a.TABLE:
    values = [v for _, v in r.choices]
    assert len(values) == len(set(values)) and values, r
    assert r.group.split("/")[0] in ("Emulation", "Graphics", "On-screen display", "Audio", "Advanced", "Game fixes"), r
    assert (r.multi is None) == isinstance(r.key, str), r
    if r.multi:
        assert len(r.multi) == len(r.choices) and all(len(m) == len(r.key) for m in r.multi), r
assert "armsx2 linear present mode" not in names, "Bilinear filtering is the Screen filter's (VID-1)"
assert "armsx2 vu1threadchoice" in names and "armsx2 vuthread" not in names, "3.0.3's thread choices, not the old keys"
# es_features.cfg holds exactly the table's block
text = open(FEATURES).read()
start = text.index('  <emulator name="armsx2">')
assert text[start:text.index("</emulator>", start) + len("</emulator>")] == a.es_features(), \
    "es_features.cfg's armsx2 block isn't armsx2_settings.py's: regenerate it with `armsx2_settings.py es-features`"
# every row is under the ARMSX2 submenu, and unset reads as ARMSX2's own
import thor_settings  # noqa: E402
for n in names:
    assert thor_settings.GROUPS[n].startswith("ARMSX2/"), n
    assert thor_settings.default_label(n) == "ARMSX2's own" and thor_settings.pretty(n) == a.BY_NAME[n].label, n

# --- the launcher --------------------------------------------------------------------------------------------------
launcher = open(LAUNCHER).read()
for gone in ("aspect_ratio", "ee_cycle_rate", "internal_resolution", "graphics_backend", "sed -i"):
    assert gone not in launcher, f"start_armsx2.sh still handles {gone} itself"
LOOKUP = launcher[launcher.index("for KEY in $(${ARMSX2_SETTINGS} names)"):launcher.index("| ${ARMSX2_SETTINGS} apply")]
assert "get_setting \"${KEY}\" \"${PLATFORM}\" \"${GAME}\"" in LOOKUP
assert launcher.index("${ARMSX2_SETTINGS} apply") < launcher.index("armsx2-qt -bigpicture") \
    < launcher.index("${ARMSX2_SETTINGS} restore"), "apply before ARMSX2 starts, restore after it ends"

tmp = tempfile.mkdtemp()
ini, cfg, applied = (os.path.join(tmp, n) for n in ("PCSX2.ini", "system.cfg", "applied.json"))
env = dict(os.environ, ASGARD_ARMSX2_INI=ini, ASGARD_SYSTEM_CFG=cfg, ASGARD_ARMSX2_APPLIED=applied)
MODULE = os.path.join(HERE, "armsx2_settings.py")


def launch(system, rom, conf):
    """The launcher's lookup and apply, with the real get_setting on this system.cfg."""
    open(cfg, "w").write("\n".join(conf) + "\n")
    script = (GET_SETTING + "\nPLATFORM=$1; GAME=$2; ARMSX2_SETTINGS=\"python3 " + MODULE + "\"\n" + LOOKUP
              + "| ${ARMSX2_SETTINGS} apply\n")
    return subprocess.run(["bash", "-c", script, "-", system, rom], env=env, check=True, capture_output=True,
                          text=True).stdout


def run(*args):
    return subprocess.run([sys.executable, MODULE, *args], env=env, check=True, capture_output=True, text=True).stdout


def get(section, key):
    return a.ini_get(a.ini_read(ini), section, key)


original = open(SHIPPED_INI).read()
open(ini, "w").write(original)
conf = ['ps2.armsx2_upscale_multiplier=2',
        'ps2["Game A.iso"].armsx2_upscale_multiplier=3',      # the game's beats its system's
        'ps2["Game A.iso"].armsx2_userhacks_halfpixeloffset=2',
        'ps2["Game A.iso"].armsx2_fpuoverflow=3',             # Full: four keys
        'global.armsx2_osdshowfps=true',
        'ps2.armsx2_eecyclerate=',                            # empty is unset
        'ps2.armsx2_aspectratio=nonsense']                    # not a choice: unset
out = launch("ps2", "Game A.iso", conf)
assert "Internal resolution = 3" in out, out
assert get("EmuCore/GS", "upscale_multiplier") == "3" and get("EmuCore/GS", "UserHacks_HalfPixelOffset") == "2"
assert get("EmuCore/GS", "OsdShowFPS") == "true"
assert [get("EmuCore/CPU/Recompiler", k) for k in ("fpuOverflow", "fpuExtraOverflow", "fpuFullMode", "fpuExactMode")] \
    == ["true", "true", "true", "false"]
assert get("EmuCore/Speedhacks", "EECycleRate") == "0" and get("EmuCore/GS", "AspectRatio") == "Auto 4:3/3:2", \
    "an unset row keeps ARMSX2's own value"
assert get("EmuCore", "AutoTune") == "false", "a resolution set by hand turns Auto-tune off, as ARMSX2's menu does"
assert get("EmuCore/GS", "UserHacks") == "true", "an upscaling fix set turns Manual hardware renderer fixes on"

# Game B: Game A's values don't stay; the system's resolution applies
launch("ps2", "Game B.iso", conf)
assert get("EmuCore/GS", "upscale_multiplier") == "2"
assert get("EmuCore/GS", "UserHacks_HalfPixelOffset") == "0" and get("EmuCore/GS", "UserHacks") == "false"
assert get("EmuCore/CPU/Recompiler", "fpuFullMode") == "false" and get("EmuCore/CPU/Recompiler", "fpuExactMode") is None
# the launcher's scan-out scale is one more write for this launch; restore (the game ended) puts all back
run("set", "EmuCore/GS", "upscale_multiplier", "1.5")
run("restore")
assert open(ini).read() == original, "restore leaves ARMSX2's own settings as they were"

# A change made in ARMSX2's own menu during the game stays, and is ARMSX2's own value from then on
launch("ps2", "Game A.iso", conf)
lines = a.ini_read(ini)
a.ini_set(lines, "EmuCore/GS", "UserHacks_HalfPixelOffset", "4")   # the user, in ARMSX2's menu
a.ini_write(lines, ini)
launch("ps2", "Game B.iso", conf)
assert get("EmuCore/GS", "UserHacks_HalfPixelOffset") == "4" and get("EmuCore/GS", "upscale_multiplier") == "2"
run("restore")
assert get("EmuCore/GS", "upscale_multiplier") == "1" and get("EmuCore/GS", "UserHacks_HalfPixelOffset") == "4"
assert json.load(open(applied)) == []

# Auto-tune set as a row is the user's: a resolution beside it doesn't turn it off
launch("ps2", "Game C.iso", ["ps2.armsx2_upscale_multiplier=2", "ps2.armsx2_autotune=true"])
assert get("EmuCore", "AutoTune") == "true"
run("restore")

# --- the update: the old 13 rows carry over ------------------------------------------------------------------------
open(cfg, "w").write("\n".join([
    "ps2.aspect_ratio=1", 'ps2["Game A.iso"].hw_download_mode=1', "ps2.ee_cycle_rate=0", "ps2.graphics_backend=2",
    "ps2.internal_resolution=0", "ps2.vsync=1", "ps2.blending_accuracy=",          # empty: not carried
    'ps2["Game A.iso"].armsx2_eecyclerate=2', 'ps2["Game A.iso"].ee_cycle_rate=6',  # the new one is set: kept
    "n64.aspect_ratio=1", "global.show_fps=true"]) + "\n")                          # not ARMSX2's system
run("migrate")
new = open(cfg).read().splitlines()
for line in ("ps2.armsx2_aspectratio=16:9", 'ps2["Game A.iso"].armsx2_hwdownloadmode=2', "ps2.armsx2_eecyclerate=-3",
             "ps2.armsx2_renderer=14", "ps2.armsx2_upscale_multiplier=1", "ps2.armsx2_vsyncenable=true",
             "ps2.aspect_ratio=1"):
    assert line in new, (line, new)
assert not any("blending" in line and "armsx2" in line for line in new)
assert [line for line in new if line.startswith('ps2["Game A.iso"].armsx2_eecyclerate')] == \
    ['ps2["Game A.iso"].armsx2_eecyclerate=2']
assert not any(line.startswith(("n64.armsx2", "global.armsx2")) for line in new)
before = open(cfg).read()
run("migrate")
assert open(cfg).read() == before, "a second update adds nothing"
for old, (name, values) in a.LEGACY.items():
    row = a.BY_NAME[name]
    assert set(values.values()) <= {v for _, v in row.choices}, (old, set(values.values()) - {v for _, v in row.choices})

print("ARMSX2 settings: ok")
