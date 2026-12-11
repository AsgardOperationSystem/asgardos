#!/usr/bin/env python3
# spec: SAVE-1
# requires: file:build/AsgardOS-SM8550.aarch64/toolchain/usr/local/qt6/lib/libQt6Quick.so cmd:cmake
"""Run: python -I test_save_profiles.py  (no Thor): a game's save profiles. asgard-saveprofiles.py against a fake
/storage: profile 1 is the saves where they always were (nothing moves while it's chosen), a launch on another profile
swaps that game's saves and states in for the game and back after it, other games' own saves never move, a swap cut short
at any step is finished by recover without losing either profile, a running launcher's swap is left alone, title-ID
emulators swap the game's folder in a shared save tree, shared cards swap whole (other games' saves wait in profile 1),
every emulator in the image has profiles or a reason, Tools and Steam have none, and PC apps swap what their launcher
or X-Asgard-Saves names, never their own folder. Then Home,
offscreen: Select > Save profiles lists them, A picks one and the rename row asks for a name; Tools have no such row. runemu.sh's hooks are read.
That the saves load in each emulator is a human check."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "asgard-saveprofiles.py")
sys.path.insert(0, os.path.join(HERE, "../../../tools/test"))


def run(env, *args, ok=True):
    proc = subprocess.run([sys.executable, "-I", SCRIPT, *map(str, args)], env=env, capture_output=True, text=True,
                          timeout=30)
    if ok:
        assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)


def read(path):
    return open(path).read() if os.path.exists(path) else None


def snapshot(root):
    """Every file under root (not the store) with its content."""
    out = {}
    for d, _, files in os.walk(root):
        if "/.config/asgard/save-profiles" in d + "/":
            continue
        for f in files:
            p = os.path.join(d, f)
            out[os.path.relpath(p, root)] = open(p).read()
    return out


DEAD = 999999999      # no such PID: a launcher that's gone

with tempfile.TemporaryDirectory() as tmp:
    st = f"{tmp}/storage"
    env = dict(os.environ, ASGARD_SAVEPROFILES_STORAGE=st)
    rom = f"{st}/roms/gba/Metroid Fusion (USA).gba"
    ra = ("gba", rom, "retroarch", "mgba")
    write(rom, "ROM")
    write(f"{st}/roms/gba/Metroid Fusion (USA).srm", "p1 sram")
    write(f"{st}/roms/savestates/gba/Metroid Fusion (USA).state1", "p1 state")
    write(f"{st}/roms/savestates/gba/Metroid Fusion (USA).state1.png", "p1 thumb")
    write(f"{st}/roms/gba/Metroid Fusion (USA).txt", "guide")                      # not a save
    write(f"{st}/roms/gba/Zelda.srm", "zelda sram")                                # another game's
    write(f"{st}/roms/savestates/gba/Metroid Fusion (USA) II.state", "other")      # another game's, same prefix
    before = snapshot(st)

    # Profile 1 by default, the saves already there count as its own, and launching on it moves nothing
    r = run(env, "list", *ra)
    assert r["available"] and r["active"] == 1 and r["running"] is None and len(r["profiles"]) == 10
    assert r["profiles"][0] == {"n": 1, "name": "Profile 1", "saves": True}
    assert not any(p["saves"] for p in r["profiles"][1:])
    run(env, "apply", *ra, os.getpid())
    assert snapshot(st) == before
    run(env, "restore", "gba", rom)
    assert snapshot(st) == before

    # Profile 3, renamed: a launch puts its (empty) saves in place, the game writes, and the exit stores them as 3's
    r = run(env, "use", *ra, 3)
    assert r["active"] == 3
    r = run(env, "rename", *ra, 3, "  Speed   run ")
    assert r["profiles"][2]["name"] == "Speed run"
    run(env, "apply", *ra, os.getpid())
    assert read(f"{st}/roms/gba/Metroid Fusion (USA).srm") is None
    assert read(f"{st}/roms/savestates/gba/Metroid Fusion (USA).state1") is None
    assert read(f"{st}/roms/gba/Zelda.srm") == "zelda sram" and read(f"{st}/roms/gba/Metroid Fusion (USA).txt") == "guide"
    assert read(f"{st}/roms/savestates/gba/Metroid Fusion (USA) II.state") == "other"
    assert read(rom) == "ROM"
    r = run(env, "list", *ra)
    assert r["running"] == 3 and r["profiles"][0]["saves"] and not r["profiles"][2]["saves"]
    # the running launcher (this test's PID) is alive: listing doesn't undo its swap
    assert read(f"{st}/roms/gba/Metroid Fusion (USA).srm") is None
    write(f"{st}/roms/gba/Metroid Fusion (USA).srm", "p3 sram")
    write(f"{st}/roms/savestates/gba/Metroid Fusion (USA).state.auto", "p3 state")
    run(env, "restore", "gba", rom)
    assert snapshot(st) == before, "profile 1 back exactly as it was"
    r = run(env, "list", *ra)
    assert r["running"] is None and r["profiles"][2]["saves"] and r["profiles"][0]["saves"]

    # The next launch on 3 gets 3's saves; changing to 1 plays the old saves untouched
    run(env, "apply", *ra, os.getpid())
    assert read(f"{st}/roms/gba/Metroid Fusion (USA).srm") == "p3 sram"
    assert read(f"{st}/roms/savestates/gba/Metroid Fusion (USA).state.auto") == "p3 state"
    write(f"{st}/roms/gba/Metroid Fusion (USA).srm", "p3 sram, later")
    run(env, "restore", "gba", rom)
    run(env, "use", *ra, 1)
    run(env, "apply", *ra, os.getpid())
    assert snapshot(st) == before
    run(env, "restore", "gba", rom)

    # A launcher that died mid-game (power loss): the next list or launch finishes its swap, keeping what it played
    run(env, "use", *ra, 3)
    run(env, "apply", *ra, os.getpid())
    write(f"{st}/roms/gba/Metroid Fusion (USA).srm", "p3 sram, before the crash")
    store = f"{st}/.config/asgard/save-profiles/gba/Metroid Fusion (USA).gba"
    j = json.load(open(f"{store}/journal.json"))
    j["pid"] = DEAD
    json.dump(j, open(f"{store}/journal.json", "w"))
    run(env, "list", *ra)
    assert snapshot(st) == before and not os.path.exists(f"{store}/journal.json")
    run(env, "apply", *ra, os.getpid())
    assert read(f"{st}/roms/gba/Metroid Fusion (USA).srm") == "p3 sram, before the crash"
    run(env, "restore", "gba", rom)

    # Cut short at each step of the way in and the way out (a file moved, the journal not yet updated): recover ends
    # with profile 1 in place and profile 3 whole
    def cut(phase, moved_one):
        j = {"system": "gba", "rom": rom, "profile": 3, "pid": DEAD, "boot": "", "phase": phase}
        spec = run(env, "apply", *ra, os.getpid()) or json.load(open(f"{store}/journal.json"))["spec"]
        run(env, "restore", "gba", rom)
        j["spec"] = spec
        live, p1 = f"{st}/roms/gba/Metroid Fusion (USA).srm", f"{store}/1" + f"{st}/roms/gba/Metroid Fusion (USA).srm"
        p3 = f"{store}/3" + live
        if phase == "park" and moved_one:             # profile 1's save parked, its state not yet
            os.makedirs(os.path.dirname(p1), exist_ok=True)
            json.dump([live], open(f"{store}/1/manifest.json", "w"))
            os.rename(live, p1)
        if phase == "load":                           # everything of 1 parked; one of 3's moved in
            for p in [f"{st}/roms/gba/Metroid Fusion (USA).srm",
                      f"{st}/roms/savestates/gba/Metroid Fusion (USA).state1",
                      f"{st}/roms/savestates/gba/Metroid Fusion (USA).state1.png"]:
                os.makedirs(os.path.dirname(f"{store}/1" + p), exist_ok=True)
                os.rename(p, f"{store}/1" + p)
            json.dump(sorted([f"{st}/roms/gba/Metroid Fusion (USA).srm",
                              f"{st}/roms/savestates/gba/Metroid Fusion (USA).state1",
                              f"{st}/roms/savestates/gba/Metroid Fusion (USA).state1.png"]),
                      open(f"{store}/1/manifest.json", "w"))
            if moved_one:
                os.rename(p3, live)
        json.dump(j, open(f"{store}/journal.json", "w"))
        run(env, "recover")
        assert snapshot(st) == before, phase
        assert not os.path.exists(f"{store}/journal.json")
        run(env, "apply", *ra, os.getpid())
        assert read(live) == "p3 sram, before the crash", phase
        run(env, "restore", "gba", rom)

    for phase in ("park", "load"):
        for moved in (False, True):
            cut(phase, moved)

    # The way back cut short: 3's save stored, profile 1 not yet back
    run(env, "apply", *ra, os.getpid())
    j = json.load(open(f"{store}/journal.json"))
    live = f"{st}/roms/gba/Metroid Fusion (USA).srm"
    json.dump([live], open(f"{store}/3/manifest.json", "w"))
    os.rename(live, f"{store}/3" + live)
    j.update(pid=DEAD, phase="save")
    json.dump(j, open(f"{store}/journal.json", "w"))
    run(env, "recover")
    assert snapshot(st) == before
    run(env, "apply", *ra, os.getpid())
    assert read(live) == "p3 sram, before the crash"
    run(env, "restore", "gba", rom)

    # Switch (Eden): the title ID's folder in the shared NAND, for every user; other titles stay
    nsp = f"{st}/roms/switch/Game [0100ABCD12340000][v0].nsp"
    write(nsp, "NSP")
    nand = f"{st}/.local/share/eden/nand/user/save/0000000000000000/0123456789ABCDEF0123456789ABCDEF"
    write(f"{nand}/0100ABCD12340000/save.bin", "p1 switch")
    write(f"{nand}/0100FFFF00000000/save.bin", "other title")
    sw = ("switch", nsp, "eden", "")
    run(env, "use", *sw, 2)
    run(env, "apply", *sw, os.getpid())
    assert not os.path.exists(f"{nand}/0100ABCD12340000") and read(f"{nand}/0100FFFF00000000/save.bin") == "other title"
    write(f"{nand}/0100ABCD12340000/save.bin", "p2 switch")
    run(env, "restore", "switch", nsp)
    assert read(f"{nand}/0100ABCD12340000/save.bin") == "p1 switch"
    run(env, "apply", *sw, os.getpid())
    assert read(f"{nand}/0100ABCD12340000/save.bin") == "p2 switch"
    run(env, "restore", "switch", nsp)

    # 3DS (Azahar): the title's save folder in the SD tree, found from the ROM's header; and its states
    cci = f"{st}/roms/3ds/Game.3ds"
    head = bytearray(0x200)
    head[0x100:0x104] = b"NCSD"
    head[0x108:0x110] = (0x0004000000055D00).to_bytes(8, "little")
    os.makedirs(os.path.dirname(cci), exist_ok=True)
    open(cci, "wb").write(bytes(head))
    sd = f"{st}/roms/3ds/azahar/sdmc/Nintendo 3DS/aaaa/bbbb/title/00040000"
    write(f"{sd}/00055d00/data/00000001/main", "p1 3ds")
    write(f"{st}/roms/savestates/3ds/0004000000055D00.01.cst", "p1 3ds state")
    ds = ("3ds", cci, "azahar", "")
    run(env, "use", *ds, 2)
    run(env, "apply", *ds, os.getpid())
    assert not os.path.exists(f"{sd}/00055d00") and not os.path.exists(f"{st}/roms/savestates/3ds/0004000000055D00.01.cst")
    run(env, "restore", "3ds", cci)
    assert read(f"{sd}/00055d00/data/00000001/main") == "p1 3ds"
    rf = ("3ds", cci, "azahar-rf", "")          # Azahar RF plays from Azahar's sdmc and states: the same swap
    run(env, "apply", *rf, os.getpid())
    assert not os.path.exists(f"{sd}/00055d00") and not os.path.exists(f"{st}/roms/savestates/3ds/0004000000055D00.01.cst")
    run(env, "restore", "3ds", cci)
    assert read(f"{sd}/00055d00/data/00000001/main") == "p1 3ds"

    # PSP: a save folder only with its PARAM.SFO, so a ROM folder named after the disc ID never moves
    write(f"{st}/roms/psp/PSP/SAVEDATA/ULUS10041DATA00/PARAM.SFO", "p1 psp")
    write(f"{st}/roms/psp/ULUS10041 stuff/game.iso", "a ROM in a folder")
    import importlib.util
    spec = importlib.util.spec_from_file_location("sp", SCRIPT)
    sp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sp)
    os.environ["ASGARD_SAVEPROFILES_STORAGE"] = st
    found = sp.live_saves([(f"{st}/roms/psp/PSP/SAVEDATA", "^ULUS10041[A-Z0-9_]*$", "psp"),
                           (f"{st}/roms/psp", "^ULUS10041[A-Z0-9_]*$", "psp")])
    assert found == [f"{st}/roms/psp/PSP/SAVEDATA/ULUS10041DATA00"], found

    # Shared cards (PS2): the whole card is the profile. Profile 1's card, with every game on it, waits parked and
    # comes back untouched; a new profile starts with no card (the emulator makes a blank one)
    iso = f"{st}/roms/ps2/Game.iso"
    write(iso, "ISO")
    write(f"{st}/roms/ps2/Mcd001.ps2", "p1 card: every game")
    write(f"{st}/roms/savestates/ps2/SLUS-20312 (ABCD1234).01.p2s", "p1 ps2 state")
    ps2 = ("ps2", iso, "aethersx2", "")
    assert run(env, "list", *ps2)["available"]
    run(env, "use", *ps2, 2)
    run(env, "apply", *ps2, os.getpid())
    assert not os.path.exists(f"{st}/roms/ps2/Mcd001.ps2") and read(iso) == "ISO"
    assert not os.path.exists(f"{st}/roms/savestates/ps2/SLUS-20312 (ABCD1234).01.p2s")
    write(f"{st}/roms/ps2/Mcd001.ps2", "p2 card")
    run(env, "restore", "ps2", iso)
    assert read(f"{st}/roms/ps2/Mcd001.ps2") == "p1 card: every game"
    run(env, "apply", *ps2, os.getpid())
    assert read(f"{st}/roms/ps2/Mcd001.ps2") == "p2 card"
    run(env, "restore", "ps2", iso)

    # Every emulator in the image has profiles, or says why not
    for emu, core, system in (("dolphin", "", "gamecube"), ("retroarch", "flycast", "dreamcast"), ("flycast", "", "dreamcast"),
                              ("xemu", "", "xbox"), ("yabasanshiro", "", "saturn"), ("duckstation", "", "psx"),
                              ("mupen64plus", "", "n64"), ("daedalusx64", "", "n64"), ("gopher64", "", "n64"),
                              ("vita3k", "", "psvita"), ("rpcs3", "", "ps3"), ("cemu", "", "wiiu"),
                              ("scummvm-sa", "", "scummvm"), ("gzdoom", "", "doom"), ("supermodel", "", "model3"),
                              ("OpenBOR", "", "openbor"), ("armsx2", "", "ps2"), ("ares", "", "n64")):
        assert run(env, "list", system, f"{st}/roms/{system}/g.iso", emu, core)["available"], emu
    for emu, core, system in (("hatarisa", "", "atarist"), ("retroarch", "dolphin", "gamecube"), ("portmaster", "", "ports"),
                              ("somethingnew", "", "x")):
        r = run(env, "list", system, f"{st}/roms/{system}/g.iso", emu, core)
        assert not r["available"] and r["reason"], (emu, r)
        run(env, "use", system, f"{st}/roms/{system}/g.iso", emu, core, 2)
        run(env, "apply", system, f"{st}/roms/{system}/g.iso", emu, core, os.getpid())   # nothing to do
    # Tools have none, nor Steam itself (Steam Cloud keeps a Steam game's)
    assert run(env, "list", "music", f"{st}/.config/gmu/playlists/Files.sh", "asgard-music", "x")["reason"] == "Tools have no saves"
    apps = f"{st}/.local/share/applications"
    write(f"{apps}/Steam.desktop", "[Desktop Entry]\nExec=steam\n")
    assert "Steam Cloud" in run(env, "list", "steam", f"{apps}/Steam.desktop", "steam", "steam")["reason"]
    assert run(env, "use", *ra, 11, ok=False) is None

    # Ports by their launcher: Peanuts Native's data/save/<title ID> (and its .work), apart from other titles'
    pn = f"{st}/games-external/PC Games/Peanuts Native"
    write(f"{pn}/peanuts.sh", "#!/bin/sh")
    write(f"{apps}/Persona.desktop", f'[Desktop Entry]\nExec="{pn}/peanuts.sh" 01005CA01580E000\nX-Asgard-Emulator=peanuts\n')
    write(f"{pn}/data/save/01005CA01580E000/slot", "p1 persona")
    write(f"{pn}/data/save/01005CA01580E000.work/x", "p1 work")
    write(f"{pn}/data/save/0100F2C0115B6000/slot", "totk")
    app = ("steam", f"{apps}/Persona.desktop", "peanuts", "peanuts")
    run(env, "use", *app, 2)
    run(env, "apply", *app, os.getpid())
    assert not os.path.exists(f"{pn}/data/save/01005CA01580E000") and not os.path.exists(f"{pn}/data/save/01005CA01580E000.work")
    assert read(f"{pn}/data/save/0100F2C0115B6000/slot") == "totk" and read(f"{pn}/peanuts.sh") == "#!/bin/sh"
    run(env, "restore", "steam", f"{apps}/Persona.desktop")
    assert read(f"{pn}/data/save/01005CA01580E000/slot") == "p1 persona"

    # Any app: X-Asgard-Saves (relative to its launcher), never the launcher's own folder or anything shallow
    game = f"{st}/games-external/PC Games/Dusk"
    write(f"{game}/dusk.sh", "#!/bin/sh")
    write(f"{game}/saves/slot1", "p1 dusk")
    write(f"{apps}/Dusk.desktop", f'[Desktop Entry]\nExec="{game}/dusk.sh"\nX-Asgard-Saves=saves; .; ../..; ../../..\n')
    dusk = ("steam", f"{apps}/Dusk.desktop", "", "")
    run(env, "use", *dusk, 2)
    run(env, "apply", *dusk, os.getpid())
    assert not os.path.exists(f"{game}/saves") and read(f"{game}/dusk.sh") == "#!/bin/sh"
    run(env, "restore", "steam", f"{apps}/Dusk.desktop")
    assert read(f"{game}/saves/slot1") == "p1 dusk"
    write(f"{apps}/Unknown.desktop", f'[Desktop Entry]\nExec="{game}/dusk.sh"\n')
    assert "X-Asgard-Saves" in run(env, "list", "steam", f"{apps}/Unknown.desktop", "", "")["reason"]

# ---- Home: Select > Save profiles, A picks one, the rename row asks for a name
import home_harness as hh  # noqa: E402
from home_harness import Root  # noqa: E402

LISTING = {"available": True, "reason": "", "active": 1, "running": None,
           "profiles": [{"n": n, "name": "Main" if n == 1 else f"Profile {n}", "saves": n == 1} for n in range(1, 11)]}


def copy(root):
    out = f"{root.path}/.qml"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(f"{hh.SRC}/qml", out)
    text = open(f"{out}/Settings.qml").read()
    text = text.replace("backend.exec(", "fakeExec(")
    text = text.replace("    function close() {", """    function fakeExec(cmd, done) {
        console.log("exec: " + cmd)
        const out = /asgard-saveprofiles.py (list|use|rename)/.test(cmd) ? %s : ""
        if (done) Qt.callLater(done, out)
    }
    function close() {""" % json.dumps(json.dumps(LISTING)), 1)
    open(f"{out}/Settings.qml", "w").write(text)
    return {"ASGARD_HOME_QML": out}


with Root() as r:
    r.library()
    assert r.run("a select", ms=300).shows("Save profiles")                        # in the game's actions
    page = r.run("a select down down down down a", env=copy(r), ms=400)
    assert page.shows("Plays on Main") and page.shows("Rename Main") and page.shows("Profile 10"), page.log
    assert "asgard-saveprofiles.py list 'gba' '/storage/roms/gba/Metroid.gba' 'retroarch' 'mgba'" in page.log
    pick = r.run("a select down down down down a down down down a", env=copy(r), ms=400)     # the second profile
    assert "asgard-saveprofiles.py use 'gba' '/storage/roms/gba/Metroid.gba' 'retroarch' 'mgba' 2" in pick.log, pick.log
    ask = r.run("a select down down down down a down a", env=copy(r), ms=400)                 # the rename row: the keyboard
    assert ask.shows("Name of profile 1"), ask.log

with Root() as r:      # Tools: no Save profiles row
    r.write("usr/config/emulationstation/es_systems.cfg",
            "<systemList><system><name>music</name><fullname>Music Player</fullname><path>/storage/.config/gmu/playlists</path>"
            '<extension>.sh</extension><emulators><emulator name="asgard-music"><cores><core default="true">x</core></cores>'
            "</emulator></emulators></system></systemList>")
    r.write("storage/.config/gmu/playlists/Files.sh", "#!/bin/sh\n")
    actions = r.run("a select", ms=300)
    assert actions.shows("Details") and not actions.shows("Save profiles"), actions.texts

# Home's launch of a .desktop app swaps around its command, as runemu.sh does
backend = open(os.path.join(HERE, "../../asgard-home/src/backend.cpp")).read()
a = backend.index("asgard-saveprofiles.py apply \\\"$2\\\" \\\"$1\\\" \\\"$4\\\" \\\"$4\\\" $$")
assert a < backend.index('"L=${EXEC_LOG') < backend.index("asgard-saveprofiles.py restore \\\"$2\\\" \\\"$1\\\"")

# runemu.sh swaps before every launch and back after the game, before the cloud backup
runemu = open(os.path.join(HERE, "../../asgardos/sources/scripts/runemu.sh")).read()
apply = runemu.index('asgard-saveprofiles.py apply "${PLATFORM}" "${ROMNAME}" "${EMULATOR}" "${CORE}" $$')
restore = runemu.index('asgard-saveprofiles.py restore "${PLATFORM}" "${ROMNAME}"')
assert apply < runemu.index("game_scope ${RUNTHIS}") < restore < runemu.index("cloud_backup")
print("OK")
