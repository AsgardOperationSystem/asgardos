# spec: MENU-2 PORT-2
# requires: cmd:node
"""Run: python -I test_game_menu_longshot.py  (no Thor, no Qt): the in-game menu's Longshot page, by running GameMenu.qml's
functions in node with a stub backend. Its rows are the game's own per-game options (es_features.cfg "longshot") but the Profile,
a step saves the game's key, and leaving the page hands them to the running game once: the shell line the menu sends finds the
game's launcher in its environment (LONGSHOT_LIVE) and runs it with --live and the game's pid, checked against a stand-in process.
The launcher's own half (longshot.sh --live) is outside the image, with the port."""
import json
import os
import re
import subprocess
import tempfile

QML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../asgard-home/src/qml")
menu = open(os.path.join(QML, "GameMenu.qml")).read()
panel = open(os.path.join(QML, "Settings.qml")).read()


def function(src, name):
    m = re.search(r"^( *)function " + name + r"\(.*?^\1}", src, re.M | re.S)
    one = re.search(r"^ *function " + name + r"\(.*\) \{ .* \}$", src, re.M)
    if one and (not m or len(one.group(0)) < len(m.group(0))):
        return one.group(0)
    assert m, name
    return m.group(0)


keys = re.search(r"readonly property var longshotKeys: (\[.*?\])", menu, re.S).group(1)
script = """
const cfg = {}, shell = []
const get = (k, d) => cfg[k] ? cfg[k] : (d === undefined ? "" : d)
const set = (k, v) => { cfg[k] = v }
const q = v => "'" + v + "'"
const coreTypes = ["little", "mid", "prime"]
const FEATS = [{ key: "longshot_handheld_profile", label: "Profile (console mode)", default: "Longshot's own", choices: [["Handheld", "1"], ["Docked", "0"]] },
               { key: "longshot_frame_rate_cap", label: "Game frame rate cap", default: "Longshot's own", choices: [["30 fps", "-1"], ["60 fps", "0"]] },
               { key: "longshot_dlss", label: "Upscaler", default: "Longshot's own", choices: [["The game's own", "0"], ["AMD FSR 3.1", "3"]] },
               { key: "longshot_resolution", label: "Render resolution", default: "Longshot's own", choices: [["Auto (dynamic)", "0"], ["50%%", "4"]] },
               { key: "longshot_sharpness", label: "Sharpness", default: "Longshot's own", choices: [["Off", "0"], ["30%%", "30"]] },
               { key: "longshot_game_aa", label: "Anti-aliasing", default: "Longshot's own", choices: [["The game's own", "0"], ["Off", "1"]] },
               { key: "longshot_anisotropic_filtering", label: "Anisotropic filtering", default: "Longshot's own", choices: [["Game's", "0"], ["16x", "4"]] },
               { key: "longshot_view_distance_preset", label: "View distance preset", default: "Longshot's own", choices: [["Auto", "0"], ["Performance", "1"]] },
               { key: "longshot_lod_distance", label: "Object detail distance", default: "Longshot's own", choices: [["75%%", "0"], ["Auto", "6"]] },
               { key: "longshot_foliage_distance", label: "Tree and bush distance", default: "Longshot's own", choices: [["60%%", "0"], ["Auto", "5"]] },
               { key: "longshot_ground_detail_distance", label: "Ground detail distance", default: "Longshot's own", choices: [["Auto", "0"], ["100%%", "1"]] },
               { key: "longshot_grass_distance", label: "Decorative grass distance", default: "Longshot's own", choices: [["Game's", "0"], ["Auto", "4"]] },
               { key: "longshot_shadow_distance", label: "Sun shadow distance", default: "Longshot's own", choices: [["Auto", "0"], ["75%%", "1"]] },
               { key: "longshot_shadow_resolution", label: "Shadow resolution", default: "Longshot's own", choices: [["Auto", "0"], ["Game's (1600)", "1"]] },
               { key: "longshot_bloom_resolution", label: "Bloom resolution", default: "Longshot's own", choices: [["50%%", "0"], ["Original", "2"]] },
               { key: "longshot_fog_resolution_limit", label: "Fog resolution limit", default: "Longshot's own", choices: [["50%%", "0"], ["75%%", "1"], ["Original", "2"]] },
               { key: "longshot_fog_preset", label: "Fog preset", default: "Longshot's own", choices: [["Game's", "0"], ["Clear sky", "3"]] },
               { key: "longshot_fog_volumetric_off", label: "Volumetric fog", default: "Longshot's own", choices: [["On", "0"], ["Off", "1"]] },
               { key: "longshot_fluid_simulation_off", label: "Fluid simulation", default: "Longshot's own", choices: [["On", "0"], ["Off", "1"]] },
               { key: "longshot_ground_mist_off", label: "Ground mist", default: "Longshot's own", choices: [["Shown", "0"], ["Hidden", "1"]] },
               { key: "longshot_fps_counter", label: "FPS counter", default: "Longshot's own", choices: [["Off", "0"], ["FPS", "1"]] }]
const features = () => FEATS
%s
const settings = { get, q, perfRows, screenRows, rev: 0 }
const backend = { shell: c => shell.push(c) }
const game = ["longshot-game"]
const launched = { sys: "steam", path: "/storage/.local/share/applications/Ocarina of Time (Longshot).desktop", emulator: "longshot", core: "longshot", fixedEmulator: true }
let perfChanged = false, screenChanged = false, peanutsChanged = false, bananaChanged = false, hookshotChanged = false, longshotChanged = false, group = null, groupSel = 0, sel = 0, open = true, openedAt = 0, parents = []
const networkOpen = false
const longshotKeys = %s
%s
const back_ = { title: "Back", run: () => back() }
const tile = { title: "Longshot", page: longshotPage }
Object.defineProperty(globalThis, "onPage", { get: () => !!group && !!group.page })
Object.defineProperty(globalThis, "shown", { get: () => group ? [back_].concat(group.page()) : [{ title: "Resume" }, tile] })
const press = (...keys) => keys.forEach(nav)
const out = {}
const snap = name => { out[name] = { sel, titles: shown.map(t => t.title), subs: shown.map(t => t.sub), cfg: { ...cfg }, shell: [...shell] } }
press("right", "a")                     // the Longshot page, on its first row
snap("opened")
press("right")                          // Game frame rate cap: unset -> 30 fps (-1)
snap("stepped")
for (let i = 0; i < 14; i++) press("down")   // Fog resolution limit
press("right")                          // unset -> 50%%
for (let i = 0; i < 15; i++) press("up")     // Back: handed to the game once
press("a")
snap("left_page")
open = false; applyPerf()               // the menu closing: nothing changed since
snap("closed")
console.log(JSON.stringify(out))
""" % ("\n".join(function(panel, f) for f in ("allCoresOff", "optionRow", "perfRows", "screenRows")), keys,
       "\n".join(function(menu, f) for f in ("hasPerf", "perfFile", "perfPrefix", "perfEmu", "perfCore", "longshotPage", "applyPerf", "activate", "back", "nav")))
r = json.loads(subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True).stdout)
K = 'steam["Ocarina of Time (Longshot).desktop"].'

# Every row but the Profile (Longshot applies that one at the next start), in the catalogue's order, under Back, unset showing that
# Longshot's own saved value stays
assert r["opened"]["titles"] == ["Back", "Game frame rate cap", "Upscaler", "Render resolution", "Sharpness", "Anti-aliasing",
                                 "Anisotropic filtering", "View distance preset", "Object detail distance", "Tree and bush distance",
                                 "Ground detail distance", "Decorative grass distance", "Sun shadow distance", "Shadow resolution",
                                 "Bloom resolution", "Fog resolution limit", "Fog preset", "Volumetric fog", "Fluid simulation",
                                 "Ground mist", "FPS counter"], r["opened"]
assert r["opened"]["sel"] == 1 and r["opened"]["subs"][1] == "‹  OS (Longshot's own)  ›", r["opened"]["subs"]
# A step saves the game's own key (a negative value too), and nothing is sent yet
assert r["stepped"]["cfg"] == {K + "longshot_frame_rate_cap": "-1"} and r["stepped"]["shell"] == [], r["stepped"]
assert r["left_page"]["cfg"] == {K + "longshot_frame_rate_cap": "-1", K + "longshot_fog_resolution_limit": "0"}, r["left_page"]["cfg"]
# Leaving the page sends it once; closing the menu doesn't repeat it
assert len(r["left_page"]["shell"]) == 1 and r["closed"]["shell"] == r["left_page"]["shell"], r["closed"]
line = r["left_page"]["shell"][0]

# The line itself: it finds the running game's launcher in that process's environment and runs it with --live and the pid
with tempfile.TemporaryDirectory() as d:
    called, launcher = os.path.join(d, "called"), os.path.join(d, "longshot.sh")
    with open(launcher, "w") as f:
        f.write('#!/bin/sh\necho "$@" > "%s"\n' % called)
    os.chmod(launcher, 0o755)
    game_proc = subprocess.Popen(["sleep", "30"], env={"LONGSHOT_LIVE": launcher, "PATH": os.environ["PATH"]})
    try:
        stub = os.path.join(d, "bin")
        os.mkdir(stub)
        with open(os.path.join(stub, "pidof"), "w") as f:   # pidof -s longshot-game: the stand-in
            f.write('#!/bin/sh\n[ "$1 $2" = "-s longshot-game" ] && echo %d\n' % game_proc.pid)
        os.chmod(os.path.join(stub, "pidof"), 0o755)
        subprocess.run(["sh", "-c", line], check=True, env={"PATH": stub + ":" + os.environ["PATH"]})
        assert open(called).read().split() == ["--live", str(game_proc.pid)]
    finally:
        game_proc.kill()
        game_proc.wait()
print("ok")
