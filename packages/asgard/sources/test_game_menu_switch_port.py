# spec: MENU-2 PORT-2
# requires: cmd:node
"""Run: python -I test_game_menu_switch_port.py  (no Thor, no Qt): the in-game menu's page for a native Switch port (Persona 5
Royal, Persona 4 Golden), by running GameMenu.qml's functions in node with a stub backend. Its rows are the game's own options
the runtime takes live (es_features.cfg "switch-port": the frame rate cap and nx_*), a step saves the game's key, and leaving
the page hands them to the running game once: the shell line the menu sends finds the game's launcher in its environment (P5R_LIVE, P4G_LIVE) and runs it with --live
and the game's pid, checked here against a stand-in process."""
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


keys = re.search(r"readonly property var portKeys: (\[.*?\])", menu).group(1)
switch_port = re.search(r"^( *readonly property string switchPort: .*?)$\n\s*(:.*?)$", menu, re.M | re.S)
switch_port_js = "const switchPort = " + switch_port.group(0).split("switchPort:", 1)[1].strip()
TEMPLATE = """
const cfg = {}, shell = []
const get = (k, d) => cfg[k] ? cfg[k] : (d === undefined ? "" : d)
const set = (k, v) => { cfg[k] = v }
const q = v => "'" + v + "'"
const coreTypes = ["little", "mid", "prime"]
const FEATS = [{ key: "render_resolution", label: "Render resolution", default: "720p", choices: [["720p", "720"], ["1080p", "1080"]] },
               { key: "fps_cap", label: "Frame rate cap", default: "60 fps", choices: [["30 fps", "30"], ["60 fps", "60"]] },
               { key: "nx_stretch", label: "Display", default: "Fit (keep aspect)", choices: [["Fit (keep aspect)", "0"], ["Stretch to screen", "1"]] },
               { key: "nx_fsr", label: "FSR upscaling", default: "Off", choices: [["On", "1"], ["Off", "0"]] },
               { key: "nx_shadows", label: "Shadows", default: "On", choices: [["On", "1"], ["Off", "0"]] },
               { key: "nx_disable_bloom", label: "Bloom (post-processing)", default: "On", choices: [["On", "0"], ["Off", "1"]] },
               { key: "nx_show_fps", label: "FPS counter", default: "Off", choices: [["On", "1"], ["Off", "0"]] }]
const features = () => FEATS
%s
const settings = { get, q, perfRows, screenRows, rev: 0 }
const backend = { shell: c => shell.push(c) }
const game = GAME
const launched = { sys: "steam", path: "/storage/.local/share/applications/" + DESKTOP, emulator: "switch-port", core: "switch-port", fixedEmulator: true }
let perfChanged = false, screenChanged = false, peanutsChanged = false, bananaChanged = false, portChanged = false, group = null, groupSel = 0, sel = 0, open = true, openedAt = 0, parents = []
const networkOpen = false
const portKeys = %s
%s
%s
const back_ = { title: "Back", run: () => back() }
const tile = { title: "Port", page: portPage }
Object.defineProperty(globalThis, "onPage", { get: () => !!group && !!group.page })
Object.defineProperty(globalThis, "shown", { get: () => group ? [back_].concat(group.page()) : [{ title: "Resume" }, tile] })
const press = (...keys) => keys.forEach(nav)
const out = {}
const snap = name => { out[name] = { sel, titles: shown.map(t => t.title), subs: shown.map(t => t.sub), cfg: { ...cfg }, shell: [...shell] } }
press("right", "a")                     // the page, on its row
snap("opened")
press("right")                          // Frame rate cap: unset (60) -> 30 fps
snap("stepped")
press("down", "down", "left")          // Shadows: unset -> Off
snap("shadows")
press("up", "up", "up", "a")            // Back: handed to the game once
snap("left_page")
open = false; applyPerf()               // the menu closing: nothing changed since
snap("closed")
console.log(JSON.stringify(out))
""" % ("\n".join(function(panel, f) for f in ("allCoresOff", "optionRow", "perfRows", "screenRows")), keys, switch_port_js,
       "\n".join(function(menu, f) for f in ("hasPerf", "perfFile", "perfPrefix", "perfEmu", "perfCore", "portPage", "applyPerf", "activate", "back", "nav")))


def check(kill, proc, desktop):
    """kill: the menu's kill data; proc: the game's process (pidof); desktop: its entry."""
    script = "const GAME = %s, DESKTOP = %s\n" % (json.dumps(kill), json.dumps(desktop)) + TEMPLATE
    r = json.loads(subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True).stdout)
    K = 'steam[%s].' % json.dumps(desktop)

    # The ones the port takes live, under Back; the render resolution, FSR and the FPS counter stay on the Settings page, so
    # the page is 5 rows (MENU-4: a sixth ran off the sheet on the Thor). Unset shows the launcher's 60 fps
    assert r["opened"]["titles"] == ["Back", "Frame rate cap", "Display", "Shadows", "Bloom (post-processing)"], r["opened"]
    assert r["opened"]["sel"] == 1 and r["opened"]["subs"][1] == "‹  OS (60 fps)  ›", r["opened"]["subs"]
    # A step saves the game's own key, and nothing is sent yet
    assert r["stepped"]["cfg"] == {K + "fps_cap": "30"} and r["stepped"]["shell"] == [], r["stepped"]
    assert r["shadows"]["cfg"] == {K + "fps_cap": "30", K + "nx_shadows": "0"} and r["shadows"]["shell"] == [], r["shadows"]
    assert r["left_page"]["cfg"] == r["shadows"]["cfg"], r["left_page"]["cfg"]
    # Leaving the page sends it once; closing the menu doesn't repeat it
    assert len(r["left_page"]["shell"]) == 1 and r["closed"]["shell"] == r["left_page"]["shell"], r["closed"]
    line = r["left_page"]["shell"][0]

    # The line itself: it finds the running game's launcher in that process's environment and runs it with --live and the pid
    with tempfile.TemporaryDirectory() as d:
        called, launcher = os.path.join(d, "called"), os.path.join(d, proc + ".sh")
        with open(launcher, "w") as f:
            f.write('#!/bin/sh\necho "$@" > "%s"\n' % called)
        os.chmod(launcher, 0o755)
        game_proc = subprocess.Popen(["sleep", "30"], env={proc.upper() + "_LIVE": launcher, "PATH": os.environ["PATH"]})
        try:
            stub = os.path.join(d, "bin")
            os.mkdir(stub)
            with open(os.path.join(stub, "pidof"), "w") as f:   # pidof -s <game>: the stand-in
                f.write('#!/bin/sh\n[ "$1 $2" = "-s %s" ] && echo %d\n' % (proc, game_proc.pid))
            os.chmod(os.path.join(stub, "pidof"), 0o755)
            subprocess.run(["sh", "-c", line], check=True, env={"PATH": stub + ":" + os.environ["PATH"]})
            assert open(called).read().split() == ["--live", str(game_proc.pid)]
        finally:
            game_proc.kill()
            game_proc.wait()


check(["p5r"], "p5r", "Persona 5 Royal (Switch).desktop")
check(["p4g"], "p4g", "Persona 4 Golden (Switch).desktop")
check(["p4g.sh"], "p4g", "Persona 4 Golden (Switch).desktop")   # an entry without X-Asgard-Kill: its launcher's name
print("ok")
