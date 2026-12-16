# spec: MENU-2 OVR-6
# requires: cmd:node
"""Run: python -I test_game_menu_armsx2.py  (no Thor, no Qt): the in-game menu's ARMSX2 settings, by running GameMenu.qml's
functions in node with a stub backend and the real ARMSX2 options (thor_settings.py --features on the tree's es_features.cfg).
Its sections are the Emulator options' ARMSX2 submenu, laid out the same way: every row once, a section with sections in it a
sub-grid (its own rows on a General page), one with only rows a page. A step saves the game's key, and nothing goes to the
running game (start_armsx2.sh writes them at the next start). The keys the menu presses are ones start_armsx2.sh binds."""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
QML = os.path.join(HERE, "../../asgard-home/src/qml")
menu = open(os.path.join(QML, "GameMenu.qml")).read()
panel = open(os.path.join(QML, "Settings.qml")).read()
sys.path.insert(0, HERE)
import armsx2_settings  # noqa: E402
import thor_settings  # noqa: E402

thor_settings.FEATURES = os.path.join(HERE, "../../ui/emulationstation/config/common/es_features.cfg")
thor_settings.gpu_driver_choices = lambda: []
feats = [f for f in json.loads(subprocess.run(
    [sys.executable, "-c", "import sys, json; sys.path.insert(0, %r); import thor_settings as t; t.FEATURES = %r; "
     "t.gpu_driver_choices = lambda: []; t.dump_features('armsx2', 'armsx2-sa')" % (HERE, thor_settings.FEATURES)],
    check=True, capture_output=True, text=True).stdout)]
mine = [f for f in feats if f.get("group", "").startswith("ARMSX2/")]
assert len(mine) == len(armsx2_settings.TABLE), (len(mine), len(armsx2_settings.TABLE))


def function(src, name):
    m = re.search(r"^( *)function " + name + r"\(.*?^\1}", src, re.M | re.S)
    one = re.search(r"^ *function " + name + r"\(.*\) \{ .* \}$", src, re.M)
    if one and (not m or len(one.group(0)) < len(m.group(0))):
        return one.group(0)
    assert m, name
    return m.group(0)


script = """
const cfg = {}, shell = [], keys = []
const get = (k, d) => cfg[k] ? cfg[k] : (d === undefined ? "" : d)
const set = (k, v) => { cfg[k] = v }
const q = v => "'" + v + "'"
const coreTypes = ["little", "mid", "prime"]
const FEATS = %s
const features = () => FEATS
%s
const settings = { get, q, perfRows, screenRows, features, rev: 0 }
const backend = { shell: c => shell.push(c), gameKeys: k => keys.push(k) }
const game = ["armsx2-qt"]
const launched = { sys: "ps2", path: "/storage/roms/ps2/Game.iso", emulator: "armsx2", core: "armsx2-sa" }
%s
// every tile, depth first: [path, kind, title, sub, rows]
const walk = (tiles, path) => tiles.flatMap(t => t.items ? [[path, "grid", t.title, t.sub, null]].concat(walk(t.items, path + "/" + t.title))
                                                         : [[path, "page", t.title, t.sub, t.page().map(r => r.title)]])
const top = armsx2Tile()
const out = { top: [top.title, top.sub], tiles: walk(top.items, "ARMSX2") }
// a step on Graphics > Rendering's Internal resolution
const rendering = top.items.find(t => t.title === "Graphics").items.find(t => t.title === "Rendering")
const row = rendering.page().find(r => r.title === "Internal resolution")
out.unset = row.sub
row.step(1)
out.cfg = { ...cfg }
out.stepped = rendering.page().find(r => r.title === "Internal resolution").sub
out.shell = shell
out.note = rendering.note
console.log(JSON.stringify(out))
""" % (json.dumps(feats), "\n".join(function(panel, f) for f in ("allCoresOff", "optionRow", "perfRows", "screenRows")),
       "\n".join(function(menu, f) for f in ("perfFile", "perfPrefix", "perfEmu", "perfCore", "armsx2Page", "armsx2Section",
                                             "armsx2Tile")))
r = json.loads(subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True).stdout)

assert r["top"] == ["ARMSX2 settings", "Every setting, for this game"], r["top"]
tops = [t for t in r["tiles"] if t[0] == "ARMSX2"]
assert [t[2] for t in tops] == ["Emulation", "Graphics", "On-screen display", "Audio", "Advanced", "Game fixes"], tops
# Every row once, on the page of its own section (a section with sections in it keeps its own rows on a General page)
pages = {}
for path, kind, title, sub, rows in r["tiles"]:
    if kind == "page":
        section = path if title == "General" else path + "/" + title
        assert section not in pages, section
        pages[section] = rows
want = {}
for row in armsx2_settings.TABLE:
    want.setdefault("ARMSX2/" + row.group, []).append(row.label)
assert pages == want, sorted(set(pages) ^ set(want)) or [k for k in want if pages[k] != want[k]]
graphics = [t for t in r["tiles"] if t[0] == "ARMSX2/Graphics"]
assert graphics[0][2] == "General" and graphics[0][4] == ["Graphics API"], graphics[0]
assert [t[2] for t in graphics[1:]] == ["Display", "Rendering", "Hardware fixes", "Upscaling fixes", "Textures",
                                        "Post-processing", "Advanced"], graphics
# Unset reads as ARMSX2's own; a step saves the game's own key and sends nothing to the running game
assert r["unset"] == "‹  OS (ARMSX2's own)  ›", r["unset"]
assert r["cfg"] == {'ps2["Game.iso"].armsx2_upscale_multiplier': "0.25"}, r["cfg"]
assert r["stepped"] == "‹  0.25x Native  ›" and r["shell"] == [], r
assert r["note"] == "Saved for this game · ARMSX2 takes it at its next start", r["note"]

# The keys the menu presses are ones start_armsx2.sh binds (armsx2_settings.HOTKEYS), and the image's PCSX2.ini has them
items = menu[menu.index(": armsx2 ? withExit(["):]
items = items[:items.index("], restartKey, quitGame)")]
pressed = set(re.findall(r'resume\(\["([^"]+)"\]\)', items)) | {"F6"}   # F6: restartKey
bound = {v.split("/")[1].replace("Escape", "Esc") for _, v in armsx2_settings.HOTKEYS}
assert pressed == bound == {"F1", "F7", "F9", "F6", "Esc"}, (pressed, bound)
ini = open(os.path.join(HERE, "../../emulators/standalone/armsx2-sa/config/inputplumber/ARMSX2/inis/PCSX2.ini")).read()
for k, v in armsx2_settings.HOTKEYS:
    assert f"\n{k} = {v}\n" in ini, (k, v)
backend = open(os.path.join(HERE, "../../asgard-home/src/backend.cpp")).read()
for k in bound:
    assert re.search(r'\{"%s", KEY_' % k, backend), k   # gameKeys knows it
print("ok")
