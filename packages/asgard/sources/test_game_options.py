# spec: OVR-1 OVR-2 OVR-3 OVR-5 GPU-1 GPU-2 GPU-3 GPU-4
# requires: cmd:node lib:libSDL2-2.0.so.0 lib:libSDL2_ttf-2.0.so.0 lib:libSDL2_image-2.0.so.0
"""A game's and a system's settings rows: the real thor_settings.py --features answers, with the real row functions from
Settings.qml run in node against a fake system.cfg. OVR-1 what an unset row says, and that unsetting inherits again. OVR-2 the same
hardware rows for every registered emulator, at both levels, and that the profile script reads each key. OVR-3 the emulator and
core rows and the shader cache action (test_shader_cache.sh: the deleting; test_fake_emulator.py: reaching the launcher). OVR-5
es_features.cfg's options become rows with no code per emulator. GPU-1, 2, 3: the driver rows; test_runemu.py: what they select."""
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

QML = open(f"{HERE}/../../asgard-home/src/qml/Settings.qml").read()
CATALOGUE = f"{HERE}/../../ui/emulationstation/config/common/es_features.cfg"
META = open(f"{HERE}/../../virtual/emulators/package.mk").read()
ts.FEATURES = CATALOGUE
ts.GPU_DRIVERS = ()


def features(emulator, core):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ts.dump_features(emulator, core)
    return json.loads(out.getvalue())


def function(src, name):
    m = re.search(r"^( *)function " + name + r"\(.*?^\1}", src, re.M | re.S)
    assert m, name
    return m.group(0)


NODE = """
const [cfg, feats, emus] = JSON.parse(process.argv[1])
const get = (k, d) => cfg[k] ? cfg[k] : (d === undefined ? "" : d)
const set = (k, v) => { cfg[k] = v }
const q = v => "'" + v + "'"
const live = {}, shells = []
const coreTypes = ["little", "mid", "prime"]
const features = () => feats
const backend = { emulators: () => emus, playStats: () => ({}) }
const action = (icon, title, sub, run) => ({ kind: "action", title, sub, run })
const info = (icon, title, sub) => ({ kind: "info", title, sub })
const link = (icon, title, sub, page) => ({ kind: "link", title, sub, page })
const sh = (key, cmd) => shells.push(cmd)
%s
const walk = rows => rows.flat().flatMap(r => r.kind === "link" && r.page ? walk(r.page()) : [r])
const out = {}
const req = JSON.parse(process.argv[2])
for (const [name, code] of Object.entries(req)) out[name] = eval(code)
console.log(JSON.stringify({ out, cfg, shells }))
""" % "\n".join(function(QML, f) for f in ("allCoresOff", "optionRow", "optionsPage", "gamePage", "systemPage", "osDriverRows"))


def node(cfg, feats, requests, emus=()):
    """Runs JS expressions over the row functions; returns ({name: value}, system.cfg afterwards, shell commands)."""
    result = subprocess.run(["node", "-e", NODE, json.dumps([cfg, feats, list(emus)]), json.dumps(requests)],
                            check=True, capture_output=True, text=True)
    r = json.loads(result.stdout)
    return r["out"], r["cfg"], r["shells"]


CAP = {"key": "cpu_cap_mid", "label": "Big cores", "default": "100%", "choices": [["60%", "60"], ["80%", "80"], ["100%", "100"]]}
PLAIN = {"key": "ratio", "label": "Aspect ratio", "choices": [["4/3", "4/3"]]}
GAME, SYSTEM = '3ds["Pokemon X.3ds"]', "3ds"
VALUE = 'optionRow(%s, %s, %s).value'


def game_value(feature, cfg):
    return node(cfg, [feature], {"v": VALUE % (json.dumps(feature), json.dumps(GAME), json.dumps(SYSTEM))})[0]["v"]


# OVR-1: the game's value, else what the row says it takes: the system's, the OS's, or Default.
assert game_value(CAP, {}) == "OS (100%)"
assert game_value(CAP, {"3ds.cpu_cap_mid": "80"}) == "Emulator settings (80%)"
assert game_value(CAP, {"3ds.cpu_cap_mid": "80", f"{GAME}.cpu_cap_mid": "60"}) == "60%"
assert game_value(PLAIN, {}) == "Default"
assert game_value(PLAIN, {"3ds.ratio": "4/3"}) == "Emulator settings (4/3)"
# At the system's own level there's nothing above but the OS.
assert node({}, [CAP], {"v": VALUE % (json.dumps(CAP), json.dumps(SYSTEM), '""')})[0]["v"] == "OS (100%)"
# Unsetting: stepping past the last value clears the game's key, and the row inherits again.
out, cfg, _ = node({"3ds.cpu_cap_mid": "80", f"{GAME}.cpu_cap_mid": "100"}, [CAP], {
    "s": "optionRow(%s, %s, %s).step(1); optionRow(%s, %s, %s).value" % ((json.dumps(CAP), json.dumps(GAME), json.dumps(SYSTEM)) * 2)})
assert cfg[f"{GAME}.cpu_cap_mid"] == "" and out["s"] == "Emulator settings (80%)", (out, cfg)
assert cfg["3ds.cpu_cap_mid"] == "80"   # a game's row leaves the system's key alone

# The radios while the screens are off: unset names the OS-wide row's value, read at the time, and a system's own wins.
BT = {"key": "sleep_bt", "label": "Bluetooth while screens off", "choices": [["On", "on"], ["Off", "off"]], "osKey": "asgard.sleep_bt", "osDefault": "on"}
row = VALUE % (json.dumps(BT), json.dumps(GAME), json.dumps(SYSTEM))
assert node({}, [BT], {"s": row})[0]["s"] == "OS (On)"
assert node({"asgard.sleep_bt": "off"}, [BT], {"s": row})[0]["s"] == "OS (Off)"
assert node({"asgard.sleep_bt": "off", "3ds.sleep_bt": "on"}, [BT], {"s": row})[0]["s"] == "Emulator settings (On)"
# A value between the choices keeps their unit: the OS's brightness 45 against 10 % steps reads "OS (45%)", not "OS (45)"
LIGHT = {"key": "top_brightness", "label": "Brightness", "choices": [[f"{v}%", str(v)] for v in range(10, 101, 10)],
         "osKey": "display.brightness2", "osDefault": "50"}
light = VALUE % (json.dumps(LIGHT), json.dumps(GAME), json.dumps(SYSTEM))
assert node({"display.brightness2": "45"}, [LIGHT], {"s": light})[0]["s"] == "OS (45%)"
assert node({"display.brightness2": "40"}, [LIGHT], {"s": light})[0]["s"] == "OS (40%)"
assert node({"3ds.ratio": "16/10"}, [PLAIN], {"s": VALUE % (json.dumps(PLAIN), json.dumps(GAME), json.dumps(SYSTEM))})[0]["s"] == "Emulator settings (16/10)"
assert next(f for f in features("azahar-rf", "azahar-rf-sa") if f["key"] == "sleep_bt")["osKey"] == "asgard.sleep_bt"

# OVR-2: every emulator add_emu_core registers, whether es_features.cfg knows it or not, offers the same hardware rows.
HARDWARE = {"cpu_cap_little", "cpu_cap_mid", "cpu_cap_prime", "gpu_cap", "fan_mode", "motion", "eq_speaker", "eq_headphones", "sleep_mode", "sleep_wifi", "sleep_bt",
            *(f"{s}_{n}" for s in ("top", "bottom") for n in ("refresh", "brightness", "warmth", "tint", "contrast")), "top_ultra_black"}
registered = {(e, c) for _, e, c, _ in re.findall(r"^\s*add_emu_core\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", META, re.M)}
assert len(registered) > 100
catalogue = {}
real_load = ts.load_features
ts.load_features = lambda: catalogue or catalogue.update(real_load()) or catalogue   # one parse, not 500
for emulator, core in sorted(registered):
    keys = {f["key"] for f in features(emulator, core)}
    assert HARDWARE <= keys, (emulator, core, sorted(HARDWARE - keys))
ts.load_features = real_load
# At both levels, reached through the same pages, each with its own key.
walked = "walk(optionsPage(%s, 'x', 'y', %s)).map(r => r.title)"
feats = features("azahar-rf", "azahar-rf-sa")
titles = [f["label"] for f in feats]
out, _, _ = node({}, feats, {"game": walked % (json.dumps(GAME), json.dumps(SYSTEM)), "system": walked % (json.dumps(SYSTEM), '""')})
assert out["game"] == out["system"] and set(out["game"]) == set(titles), out
out, cfg, _ = node({}, [CAP], {"g": "optionRow(%s, %s, %s).step(1)" % (json.dumps(CAP), json.dumps(GAME), json.dumps(SYSTEM)),
                               "s": "optionRow(%s, %s, '').step(1)" % (json.dumps(CAP), json.dumps(SYSTEM))})
assert cfg == {f"{GAME}.cpu_cap_mid": "60", "3ds.cpu_cap_mid": "60"}, cfg
# And each of those keys is what the profile script reads for the game.
profile = "\n".join(ln for ln in open(f"{HERE}/asgard-perf-profile.sh") if not ln.lstrip().startswith("#"))
for key in HARDWARE - {"cpu_cap_little", "cpu_cap_mid", "cpu_cap_prime", "sleep_wifi", "sleep_bt"} - {k for k in HARDWARE if k.startswith(("top_", "bottom_"))}:
    assert f'get_setting {key} "$platform" "$game"' in profile or f'get_setting {key} "$1" "$2"' in profile, key
assert 'get_setting "cpu_cap_$t" "$platform" "$game"' in profile
# The radios are read when the screens go off, under the keys of its wifi:wlan bt:bluetooth list.
screens_off = open(f"{HERE}/asgard-screens-off.sh").read()
assert 'for r in wifi:wlan bt:bluetooth; do' in screens_off and 'get_setting "sleep_${r%%:*}" "$platform" "$game"' in screens_off
assert 'get_setting "asgard.sleep_${r%%:*}"' in screens_off
# The screens go through one table in the profile script, with the same OS keys as these rows.
assert 'value=$(get_setting "$key" "$platform" "$game")' in profile
table = dict(line.split()[:2] for line in re.search(r'SCREEN_KEYS="(.*?)"', open(f"{HERE}/asgard-perf-profile.sh").read(), re.S).group(1).splitlines())
assert set(table) == {k for k in HARDWARE if k.startswith(("top_", "bottom_"))}
for f in features("azahar-rf", "azahar-rf-sa"):
    if f["key"] in table:
        assert f["osKey"] == table[f["key"]], f
        assert f["osDefault"] in [v for _, v in f["choices"]], f

# OVR-5: an option in es_features.cfg is a row, with no code naming it. A made-up emulator proves that; Azahar's are the real ones.
with tempfile.TemporaryDirectory() as d:
    with open(f"{d}/es_features.cfg", "w") as f:
        f.write('<features><emulator name="newemu" features="ratio"><features><feature name="turbo mode">'
                '<choice name="Fast" value="fast"/><choice name="Slow" value="slow"/></feature></features></emulator></features>')
    ts.FEATURES = f"{d}/es_features.cfg"
    feats = features("newemu", "newemu-sa")
    ts.FEATURES = CATALOGUE
by_key = {f["key"]: f for f in feats}
assert by_key["turbo_mode"]["choices"] == [["Fast", "fast"], ["Slow", "slow"]] and "ratio" in by_key, by_key.keys()
out, cfg, _ = node({}, feats, {"titles": walked % (json.dumps(GAME), json.dumps(SYSTEM))})
assert "Turbo mode" in out["titles"] and "Aspect ratio" in out["titles"], out
real = {f["key"] for f in features("azahar-rf", "azahar-rf-sa")}
assert {"screen_layout"} <= real and any("resolution" in k for k in real), sorted(real)
assert "shaderset" in {f["key"] for f in features("retroarch", "mgba")} and "ratio" in {f["key"] for f in features("retroarch", "mgba")}

# OVR-5: a PC app that names its emulator (a .desktop with X-Asgard-Emulator=peanuts) keeps it on its page: no Emulator choice,
# and its options are that emulator's even when the system chose another.
port = features("peanuts", "peanuts")
PG = '{path: "/storage/.local/share/applications/P4G.desktop", sys: "steam", sysName: "PC", emulator: "peanuts", core: "peanuts", fixedEmulator: true}'
out, _, _ = node({"steam.emulator": "steam"}, port, {"emu": f"gamePage({PG})[0][0]", "rows": f"gamePage({PG})[0].map(r => r.title)"})
assert out["emu"]["kind"] == "info" and out["emu"]["sub"] == "peanuts · set by the app", out
assert "Core" not in out["rows"] and not any(t.startswith("Use ") for t in out["rows"]), out

# OVR-5, PORT-2: a Pocket Native game (X-Asgard-Emulator=pocket-native) gets its Advanced settings as rows under a Pocket Native
# submenu, in Pocket Native's sections and names; unset follows its own menu, and a step writes the game's pn_<name> key, which
# its launcher hands to the runtime. Every catalogue entry has its label and section (none falls out of the submenu).
pn = [f for f in features("pocket-native", "pocket-native") if f["key"].startswith("pn_")]
assert len(pn) == sum(len(rows) for rows in ts.PN_OPTIONS.values()) and all(f["group"].startswith("Pocket Native/") for f in pn), pn
eye = next(f for f in pn if f["key"] == "pn_skip_right_eye")
assert eye["label"] == "Skip the right eye" and eye["choices"] == [["On", "1"], ["Off", "0"]], eye
assert eye["group"] == "Pocket Native/Screens" and eye["default"] == "Pocket Native menu", eye
shaders = next(f for f in pn if f["key"] == "pn_background_shaders")
assert shaders["choices"] == [["Background", "1"], ["When needed", "0"]] and shaders["group"] == "Pocket Native/Graphics", shaders
OOT = 'steam["Ocarina of Time 3D (Pocket Native).desktop"]'
page = "optionsPage('%s', 'pocket-native', 'pocket-native', 'steam')" % OOT.replace("'", "\\'")
out, _, _ = node({}, pn, {"top": f"{page}[0].map(r => r.title)", "rows": f"walk({page}).map(r => r.title + '=' + r.value)"})
assert out["top"] == ["Pocket Native"], out
assert "Skip the right eye=OS (Pocket Native menu)" in out["rows"] and "Shader compiling=OS (Pocket Native menu)" in out["rows"], out
out, cfg, _ = node({}, pn, {"v": "optionRow(%s, '%s', 'steam').step(1)" % (json.dumps(eye), OOT.replace("'", "\\'"))})
assert cfg == {f"{OOT}.pn_skip_right_eye": "1"}, cfg

# OVR-5, PORT-2: a Peanuts Native game (X-Asgard-Emulator=peanuts) gets its settings under a Peanuts Native submenu, in its
# Android launcher's names; unset reads the launcher's own default, and a step writes the game's peanuts_<name> key, which
# peanuts.sh exports as DM_<NAME>. Every catalogue entry has its label (none falls out of the submenu).
pea = [f for f in features("peanuts", "peanuts") if f["key"].startswith("peanuts_")]
assert [f["key"] for f in pea] == ["peanuts_" + n.replace(" ", "_") for n, _, _ in ts.PEANUTS_OPTIONS], pea
assert all(f["group"] == "Peanuts Native" for f in pea) and [f["label"] for f in pea] == [l for _, l, _ in ts.PEANUTS_OPTIONS], pea
mode = next(f for f in pea if f["key"] == "peanuts_opmode")
assert mode["label"] == "Console mode" and mode["choices"] == [["Handheld", "0"], ["Docked", "1"]] and mode["default"] == "Handheld", mode
cap = next(f for f in pea if f["key"] == "peanuts_fps_target")
assert ["The game's own", "0"] in cap["choices"] and cap["default"] == "The game's own", cap
TOTK = 'steam["Tears of the Kingdom.desktop"]'
page = "optionsPage('%s', 'peanuts', 'peanuts', 'steam')" % TOTK
out, _, _ = node({}, pea, {"top": f"{page}[0].map(r => r.title)", "rows": f"walk({page}).map(r => r.title + '=' + r.value)"})
assert out["top"] == ["Peanuts Native"], out
assert "Console mode=OS (Handheld)" in out["rows"] and "Frame rate cap=OS (The game's own)" in out["rows"], out
out, cfg, _ = node({}, pea, {"v": "optionRow(%s, '%s', 'steam').step(1)" % (json.dumps(mode), TOTK)})
assert cfg == {f"{TOTK}.peanuts_opmode": "0"}, cfg

# OVR-5, PORT-2: a Banana Native game (X-Asgard-Emulator=banana) the same way, under a Banana Native submenu; a step writes the
# game's banana_<name> key, which banana.sh exports as DM_<NAME>. Values with a point (FSR sharpness 0.25) are kept as they are.
ban = [f for f in features("banana", "banana") if f["key"].startswith("banana_")]
assert [f["key"] for f in ban] == ["banana_" + n.replace(" ", "_") for n, _, _ in ts.BANANA_OPTIONS], ban
assert all(f["group"] == "Banana Native" for f in ban) and [f["label"] for f in ban] == [l for _, l, _ in ts.BANANA_OPTIONS], ban
sharp = next(f for f in ban if f["key"] == "banana_vk_fsr_sharp")
assert ["Sharp", "0.25"] in sharp["choices"] and sharp["default"] == "Sharp", sharp
fg = next(f for f in ban if f["key"] == "banana_lsfg")
assert fg["label"] == "Frame generation" and fg["default"] == "Off", fg
MK = 'steam["Banana Game.desktop"]'
page = "optionsPage('%s', 'banana', 'banana', 'steam')" % MK
out, _, _ = node({}, ban, {"top": f"{page}[0].map(r => r.title)", "rows": f"walk({page}).map(r => r.title + '=' + r.value)"})
assert out["top"] == ["Banana Native"], out
assert "Frame generation=OS (Off)" in out["rows"] and "FSR sharpness=OS (Sharp)" in out["rows"], out
out, cfg, _ = node({}, ban, {"v": "optionRow(%s, '%s', 'steam').step(1)" % (json.dumps(sharp), MK)})
assert cfg == {f"{MK}.banana_vk_fsr_sharp": "0"}, cfg

# OVR-5, PORT-2: Hookshot (X-Asgard-Emulator=hookshot) the same way, under a Hookshot submenu; a step writes the game's
# hookshot_<name> key, which hookshot.sh writes into Hookshot's options file as the line <name> (the number the file keeps).
hs = [f for f in features("hookshot", "hookshot") if f["key"].startswith("hookshot_")]
assert [f["key"] for f in hs] == ["hookshot_" + n.replace(" ", "_") for n, _, _ in ts.HOOKSHOT_OPTIONS], hs
assert all(f["group"] == "Hookshot" for f in hs) and [f["label"] for f in hs] == [l for _, l, _ in ts.HOOKSHOT_OPTIONS], hs
assert all(f["default"] == "Hookshot's own" for f in hs), hs
cap = next(f for f in hs if f["key"] == "hookshot_frame_rate_cap")
assert ["30 fps", "7"] in cap["choices"] and ["60 fps", "0"] in cap["choices"], cap
res = next(f for f in hs if f["key"] == "hookshot_resolution")
assert ["50%", "4"] in res["choices"] and ["100%", "1"] in res["choices"], res
HK = 'steam["Ocarina of Time.desktop"]'
page = "optionsPage('%s', 'hookshot', 'hookshot', 'steam')" % HK
out, _, _ = node({}, hs, {"top": f"{page}[0].map(r => r.title)", "rows": f"walk({page}).map(r => r.title + '=' + r.value)"})
assert out["top"] == ["Hookshot"], out
assert "Render resolution=OS (Hookshot's own)" in out["rows"], out
out, cfg, _ = node({}, hs, {"v": "optionRow(%s, '%s', 'steam').step(1)" % (json.dumps(cap), HK)})
assert cfg == {f"{HK}.hookshot_frame_rate_cap": "7"}, cfg

# OVR-5, PORT-2: Longshot (X-Asgard-Emulator=longshot), Hookshot's continuation, the same way: a Longshot submenu with View
# distance and Effects submenus; a step writes the game's longshot_<name> key, which longshot.sh sets in the game as its setting
# <name> through its control socket (the number that socket's option_set takes: the choice's place from the setting's first value,
# so 30 fps, -1 in Longshot's file, is 1; checked on a Thor).
ls_ = [f for f in features("longshot", "longshot") if f["key"].startswith("longshot_")]
assert [f["key"] for f in ls_] == ["longshot_" + n.replace(" ", "_") for n, _, _ in ts.LONGSHOT_OPTIONS], ls_
assert [f["label"] for f in ls_] == [l for _, l, _ in ts.LONGSHOT_OPTIONS], ls_
assert [f["group"] for f in ls_] == [g for _, _, g in ts.LONGSHOT_OPTIONS], ls_
assert all(f["default"] == "Longshot's own" for f in ls_), ls_
lcap = next(f for f in ls_ if f["key"] == "longshot_frame_rate_cap")
assert ["30 fps", "1"] in lcap["choices"] and ["45 fps", "0"] in lcap["choices"] and ["60 fps", "2"] in lcap["choices"], lcap
fog = next(f for f in ls_ if f["key"] == "longshot_fog_resolution_limit")
assert fog["choices"] == [["50%", "0"], ["75%", "1"], ["Original", "2"]] and fog["group"] == "Longshot/Effects", fog
LK = 'steam["Ocarina of Time (Longshot).desktop"]'
page = "optionsPage('%s', 'longshot', 'longshot', 'steam')" % LK
out, _, _ = node({}, ls_, {"top": f"{page}[0].map(r => r.title)", "rows": f"walk({page}).map(r => r.title + '=' + r.value)"})
assert out["top"] == ["Longshot"], out
assert "Fog resolution limit=OS (Longshot's own)" in out["rows"] and "Volumetric fog=OS (Longshot's own)" in out["rows"], out
out, cfg, _ = node({}, ls_, {"v": "optionRow(%s, '%s', 'steam').step(1)" % (json.dumps(fog), LK)})
assert cfg == {f"{LK}.longshot_fog_resolution_limit": "0"}, cfg

# OVR-3: a game's Emulator row picks the next one and that emulator's first core, for this game only; its Core row steps; going back
# to the system's clears both; Delete shader cache runs the script on this game. The same at the system's level.
EMUS = [{"name": "retroarch", "cores": ["mgba", "gambatte"]}, {"name": "alt", "cores": ["alt-gba"]}]
G = '{path: "/roms/gba/Metroid.gba", sys: "gba", sysName: "GBA", emulator: "retroarch", core: "mgba"}'
K = 'gba["Metroid.gba"]'
PAGE = f"gamePage({G})"
out, cfg, _ = node({}, [], {"x": f"{PAGE}[0][0].step(1)"}, EMUS)
assert cfg == {f"{K}.emulator": "alt", f"{K}.core": "alt-gba"}, cfg
out, cfg, _ = node({}, [], {"x": f"{PAGE}[0][1].step(1)"}, EMUS)
assert cfg == {f"{K}.emulator": "retroarch", f"{K}.core": "gambatte"}, cfg
out, cfg, _ = node({f"{K}.emulator": "alt", f"{K}.core": "alt-gba"}, [], {"title": f"{PAGE}[0][1].title", "x": f"{PAGE}[0][1].run()"}, EMUS)
assert out["title"].startswith("Use GBA") and cfg == {f"{K}.emulator": "", f"{K}.core": ""}, (out, cfg)
out, _, shells = node({}, [], {"x": f"{PAGE}[1].find(r => r.title === 'Delete shader cache').run()"}, EMUS)
assert shells == ["/usr/share/asgard/asgard-shader-cache.sh 'gba' '/roms/gba/Metroid.gba' 2>&1"], shells
S = '{name: "gba", fullname: "GBA", emulator: "retroarch", core: "mgba"}'
out, cfg, _ = node({}, [], {"x": f"systemPage({S}).flat()[0].step(1)"}, EMUS)
assert cfg == {"gba.emulator": "alt", "gba.core": "alt-gba"}, cfg

# GPU-1, GPU-2: the driver row lists both places' builds, the image's and the user's; unset names the image's Mesa.
with tempfile.TemporaryDirectory() as d:
    for path in ("image/mesa-25.3.6", "user/mine", "user/no-icd"):
        os.makedirs(f"{d}/{path}")
    open(f"{d}/image/mesa-25.3.6/icd.json", "w").close()
    open(f"{d}/user/mine/icd.json", "w").close()
    ts.GPU_DRIVERS = (f"{d}/user", f"{d}/image", f"{d}/not-there")
    ts.open = lambda path, *a, **k: io.StringIO("mesa-26.2.6\n") if path == "/usr/share/mesa/version" else open(path, *a, **k)
    row = next(f for f in features("azahar-rf", "azahar-rf-sa") if f["key"] == "gpu_driver")
    assert row["choices"] == [["Image's Mesa", "image"], ["mesa-25.3.6", "mesa-25.3.6"], ["mine", "mine"]], row
    assert row["osKey"] == "asgard.gpu_driver", row   # GPU-4: the OS's choice, read live
    assert row["default"] == "mesa-26.2.6", row
    out, _, _ = node({}, [row], {"v": VALUE % (json.dumps(row), json.dumps(GAME), json.dumps(SYSTEM))})
    assert out["v"] == "OS (mesa-26.2.6)", out
    # GPU-4: with a driver chosen for every game, an unset row names it; the TUI's label too.
    out, _, _ = node({"asgard.gpu_driver": "mine"}, [row], {"v": VALUE % (json.dumps(row), json.dumps(GAME), json.dumps(SYSTEM))})
    assert out["v"] == "OS (mine)", out
    ts.conf.get = lambda key, default="": {"asgard.gpu_driver": "mine"}.get(key, default)
    assert ts.unset_label("gpu driver", "") == "OS (mine)", ts.unset_label("gpu driver", "")
    ts.conf.get = lambda key, default="": default
    assert ts.unset_label("gpu driver", "") == "OS (mesa-26.2.6)", ts.unset_label("gpu driver", "")
    del ts.conf.get
    # GPU-4: Settings > Performance's two rows, from the same answer as any emulator's: unset names the image's
    # driver; stepping goes to the image's Mesa by name, then the builds, then back to unset; they save asgard.* keys.
    os_feats = features("os", "os")
    rows = "osDriverRows().map(r => [r.title, r.value])"
    out, _, _ = node({}, os_feats, {"v": rows})
    assert out["v"] == [["Vulkan driver", "Image's (mesa-26.2.6)"], ["OpenGL driver", "Image's (Zink)"]], out
    steps = "[1, 2, 3, 4].map(() => { osDriverRows()[0].step(1); return get('asgard.gpu_driver') })"
    out, cfg, _ = node({}, os_feats, {"v": steps})
    assert out["v"] == ["image", "mesa-25.3.6", "mine", ""], out
    out, cfg, _ = node({}, os_feats, {"v": "(osDriverRows()[1].step(1), osDriverRows()[1].value)"})
    assert out["v"] == "freedreno (native OpenGL)" and cfg == {"asgard.gl_driver": "freedreno"}, (out, cfg)
    # An emulator es_features.cfg doesn't know gets it too.
    assert "gpu_driver" in {f["key"] for f in features("amiberry", "amiberry")}
    del ts.open
    ts.GPU_DRIVERS = ()
assert ("/storage/.config/gpu-drivers", "/usr/lib/gpu-drivers") == tuple(
    re.search(r'^GPU_DRIVERS = \("(.*?)", "(.*?)"\)', open(f"{HERE}/thor_settings.py").read(), re.M).groups())

# GPU-3: OpenGL's row offers the native driver, with Zink for a system's game to go back to, and unset names Zink.
row = next(f for f in features("azahar-rf", "azahar-rf-sa") if f["key"] == "gl_driver")
assert ["freedreno", "zink"] == [c[1] for c in row["choices"]] and row["default"] == "Zink", row
print("ok")
