# spec: MENU-2 PORT-2
# requires: cmd:node
"""Run: python -I test_game_menu_hookshot.py  (no Thor, no Qt): the in-game menu's Hookshot page, by running GameMenu.qml's
functions in node with a stub backend. Its rows are the game's own per-game options (es_features.cfg "hookshot"), a step saves
the game's key, and leaving the page hands them to the running game once: the shell line the menu sends finds the game's
launcher in its environment (HOOKSHOT_LIVE) and runs it with --live and the game's pid, checked here against a stand-in process."""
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


keys = re.search(r"readonly property var hookshotKeys: (\[.*?\])", menu, re.S).group(1)
script = """
const cfg = {}, shell = []
const get = (k, d) => cfg[k] ? cfg[k] : (d === undefined ? "" : d)
const set = (k, v) => { cfg[k] = v }
const q = v => "'" + v + "'"
const coreTypes = ["little", "mid", "prime"]
const FEATS = [{ key: "hookshot_handheld_profile", label: "Profile (console mode)", default: "Hookshot's own", choices: [["Handheld", "1"], ["Docked", "0"]] },
               { key: "hookshot_frame_rate_cap", label: "Game frame rate cap", default: "Hookshot's own", choices: [["30 fps", "7"], ["60 fps", "0"]] },
               { key: "hookshot_resolution", label: "Render resolution", default: "Hookshot's own", choices: [["Auto (dynamic)", "0"], ["50%%", "4"]] },
               { key: "hookshot_base_quality", label: "Base quality", default: "Hookshot's own", choices: [["Low (handheld)", "1"], ["Normal", "0"]] },
               { key: "hookshot_grass_density", label: "Grass density", default: "Hookshot's own", choices: [["None", "0"], ["50%%", "50"]] },
               { key: "hookshot_foliage_distance", label: "Foliage distance", default: "Hookshot's own", choices: [["25%%", "25"], ["100%%", "100"]] },
               { key: "hookshot_shadow_distance", label: "Shadow distance", default: "Hookshot's own", choices: [["25%%", "25"], ["100%%", "100"]] },
               { key: "hookshot_dlss", label: "Upscaler", default: "Hookshot's own", choices: [["The game's own", "0"], ["FSR 3", "3"]] },
               { key: "hookshot_frame_generation", label: "Frame generation", default: "Hookshot's own", choices: [["Off", "0"], ["2x", "2"]] },
               { key: "hookshot_fps_counter", label: "FPS counter", default: "Hookshot's own", choices: [["Off", "0"], ["FPS", "1"]] },
               { key: "hookshot_texture_detail", label: "Texture detail", default: "Hookshot's own", choices: [["Auto", "0"], ["Low", "3"]] }]
const features = () => FEATS
%s
const settings = { get, q, perfRows, screenRows, rev: 0 }
const backend = { shell: c => shell.push(c) }
const game = ["hookshot"]
const launched = { sys: "steam", path: "/storage/.local/share/applications/Ocarina of Time.desktop", emulator: "hookshot", core: "hookshot", fixedEmulator: true }
let perfChanged = false, screenChanged = false, peanutsChanged = false, bananaChanged = false, hookshotChanged = false, longshotChanged = false, group = null, groupSel = 0, sel = 0, open = true, openedAt = 0, parents = []
const networkOpen = false
const hookshotKeys = %s
%s
const back_ = { title: "Back", run: () => back() }
const tile = { title: "Hookshot", page: hookshotPage }
Object.defineProperty(globalThis, "onPage", { get: () => !!group && !!group.page })
Object.defineProperty(globalThis, "shown", { get: () => group ? [back_].concat(group.page()) : [{ title: "Resume" }, tile] })
const press = (...keys) => keys.forEach(nav)
const out = {}
const snap = name => { out[name] = { sel, titles: shown.map(t => t.title), subs: shown.map(t => t.sub), cfg: { ...cfg }, shell: [...shell] } }
press("right", "a")                     // the Hookshot page, on its first row
snap("opened")
press("right")                          // Game frame rate cap: unset -> 30 fps
snap("stepped")
press("down", "down", "right")          // Base quality: Low (Render resolution skipped)
press("up", "up", "up", "a")            // Back: handed to the game once
snap("left_page")
open = false; applyPerf()               // the menu closing: nothing changed since
snap("closed")
console.log(JSON.stringify(out))
""" % ("\n".join(function(panel, f) for f in ("allCoresOff", "optionRow", "perfRows", "screenRows")), keys,
       "\n".join(function(menu, f) for f in ("hasPerf", "perfFile", "perfPrefix", "perfEmu", "perfCore", "hookshotPage", "applyPerf", "activate", "back", "nav")))
r = json.loads(subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True).stdout)
K = 'steam["Ocarina of Time.desktop"].'

# The nine Hookshot applies at once (not the Profile or Texture detail: those need a restart), under Back, unset showing that
# Hookshot's own saved value stays
assert r["opened"]["titles"] == ["Back", "Game frame rate cap", "Render resolution", "Base quality", "Grass density",
                                 "Foliage distance", "Shadow distance", "Upscaler", "Frame generation", "FPS counter"], r["opened"]
assert r["opened"]["sel"] == 1 and r["opened"]["subs"][1] == "‹  OS (Hookshot's own)  ›", r["opened"]["subs"]
# A step saves the game's own key, and nothing is sent yet
assert r["stepped"]["cfg"] == {K + "hookshot_frame_rate_cap": "7"} and r["stepped"]["shell"] == [], r["stepped"]
assert r["left_page"]["cfg"] == {K + "hookshot_frame_rate_cap": "7", K + "hookshot_base_quality": "1"}, r["left_page"]["cfg"]
# Leaving the page sends it once; closing the menu doesn't repeat it
assert len(r["left_page"]["shell"]) == 1 and r["closed"]["shell"] == r["left_page"]["shell"], r["closed"]
line = r["left_page"]["shell"][0]

# The line itself: it finds the running game's launcher in that process's environment and runs it with --live and the pid
with tempfile.TemporaryDirectory() as d:
    called, launcher = os.path.join(d, "called"), os.path.join(d, "hookshot.sh")
    with open(launcher, "w") as f:
        f.write('#!/bin/sh\necho "$@" > "%s"\n' % called)
    os.chmod(launcher, 0o755)
    game_proc = subprocess.Popen(["sleep", "30"], env={"HOOKSHOT_LIVE": launcher, "PATH": os.environ["PATH"]})
    try:
        stub = os.path.join(d, "bin")
        os.mkdir(stub)
        with open(os.path.join(stub, "pidof"), "w") as f:   # pidof -s hookshot: the stand-in
            f.write('#!/bin/sh\n[ "$1 $2" = "-s hookshot" ] && echo %d\n' % game_proc.pid)
        os.chmod(os.path.join(stub, "pidof"), 0o755)
        subprocess.run(["sh", "-c", line], check=True, env={"PATH": stub + ":" + os.environ["PATH"]})
        assert open(called).read().split() == ["--live", str(game_proc.pid)]
    finally:
        game_proc.kill()
        game_proc.wait()
print("ok")
