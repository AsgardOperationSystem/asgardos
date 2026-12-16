# spec: TOOL-1 PORT-4
# requires: file:build/AsgardOS-SM8550.aarch64/toolchain/usr/local/qt6/lib/libQt6Quick.so cmd:cmake
"""Run: python -I test_tools.py  (no Thor): the Tools. Asgard Files' copy, move, rename and delete, run for real across a fake
root's SD card, ROMs and internal storage. Asgard Music's playlists with a fake mpv. Home listing the Tools and starting them.
The start scripts' screens and keyboards, read as source. What this can't see, the windows on the right panels, playback with
the screens off, and Firefox, Terminal and Moonlight themselves, is for the device and human checks."""
import os
import shutil
import stat
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGES = os.path.join(HERE, "../..")
sys.path.insert(0, os.path.join(HERE, "../../../tools/test"))
from home_harness import Root  # noqa: E402

SD, ROMS, THOR = "storage/games-external", "storage/roms", "storage"
WINDOWS = ("Asgard Files", "Asgard Files (Bottom)")


def files(root, keys):
    return root.run(keys, args=["--files"], ms=800)


def wait(check):
    for _ in range(40):
        if check():
            return True
        time.sleep(0.05)
    return False


# ---- Asgard Files. It opens on the SD card; RB: next place. The actions: Y, then copy 0, move 1, paste 2, rename 3, delete 5.
PASTE_AFTER_COPY = "y down a"              # the cursor is still on Copy
PASTE_AFTER_MOVE = "y down left a"         # on Move
with Root() as r:
    r.write(f"{SD}/a.rom", "payload")
    os.makedirs(f"{r.path}/{ROMS}")
    res = files(r, "")
    assert all(res.window(w) for w in WINDOWS), res.log[-300:]
    assert "a.rom" in res.window(WINDOWS[0])

    files(r, f"y a rb {PASTE_AFTER_COPY}")                                  # SD card to ROMs: copied, the original stays
    assert wait(lambda: r.exists(f"{ROMS}/a.rom")) and r.read(f"{ROMS}/a.rom") == "payload"
    assert r.exists(f"{SD}/a.rom")

    files(r, f"y right a rb rb {PASTE_AFTER_MOVE}")                         # SD card to internal storage: moved
    assert wait(lambda: r.exists(f"{THOR}/a.rom")) and r.read(f"{THOR}/a.rom") == "payload"
    assert wait(lambda: not r.exists(f"{SD}/a.rom"))

    r.write(f"{SD}/b.rom", "other")
    typed = files(r, "y down right a")                                      # rename: the on-screen keyboard, with its name
    assert any("Rename b.rom" in t for t in typed.texts)
    files(r, "y down right a a start")                                      # A types the first key
    assert r.read(f"{SD}/b.romq") == "other" and not r.exists(f"{SD}/b.rom")

    delete = "y down down right a"
    asked = files(r, f"{delete}")
    assert any("Delete b.romq" in t for t in asked.texts) and r.exists(f"{SD}/b.romq")
    files(r, f"{delete} b")
    assert r.exists(f"{SD}/b.romq")
    files(r, f"{delete} a")
    assert wait(lambda: not r.exists(f"{SD}/b.romq"))

# ---- Asgard Music: the playlists folder, picked with the pad; mpv is faked and never plays
bin_dir = tempfile.mkdtemp()
open(f"{bin_dir}/mpv", "w").write("#!/bin/sh\nexec sleep 30\n")
os.chmod(f"{bin_dir}/mpv", os.stat(f"{bin_dir}/mpv").st_mode | stat.S_IEXEC)
with Root() as r:
    r.write("storage/.config/gmu/playlists/Road Trip.m3u", "song.mp3\n")
    res = r.run("", args=["--music"], env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}, ms=500)
    assert res.window("Asgard Music") and res.window("Asgard Music (Bottom)"), res.log[-300:]
    assert res.shows("Road Trip")
shutil.rmtree(bin_dir)

# ---- Motion Clarity Test: one window per screen; the ball runs down the top one, across the hinge, back up
with Root() as r:
    res = r.run("", args=["--motion"], ms=600)
    assert res.window("Motion Clarity Test") and res.window("Motion Clarity Test (Bottom)"), res.log[-300:]
    assert res.shows("1440 px/s") and not res.shows("paused")
    travel = int(res.props["travel"])
    assert travel == 2 * 1080 + int(res.props["hinge"]) - int(res.props["ball"])
    assert 0 < float(res.props["dist"]) < 2 * travel, res.props            # it moved, within one round trip
    assert 0 <= float(res.props["pos"]) <= travel
    assert r.run("up up", args=["--motion"], ms=300).shows("2880 px/s")
    assert r.run("down down down down", args=["--motion"], ms=300).shows("480 px/s")          # stops at the slowest
    paused = r.run("a", args=["--motion"], ms=600)
    assert paused.shows("paused") and float(paused.props["dist"]) < 1440 * 0.6, paused.props  # A stopped it early

# ---- Home: the Tools system, from ROCKNIX's music system, with Asgard's own art and names
with Root() as r:
    r.write("usr/config/emulationstation/es_systems.cfg",
            "<systemList><system><name>music</name><fullname>Music Player</fullname><path>/storage/.config/gmu/playlists</path>"
            '<extension>.sh .m3u</extension><emulators><emulator name="asgard-music"><cores><core default="true">x</core></cores>'
            "</emulator></emulators></system></systemList>")
    r.write("usr/share/asgard-home/media/music/gamelist.xml", open(os.path.join(PACKAGES, "asgard-home/src/media/music/gamelist.xml")).read())
    tools = ("Firefox", "Files", "Moonlight", "Motion Clarity Test", "Terminal", "Start Music Player")
    for tool in tools:
        r.write(f"storage/.config/gmu/playlists/{tool}.sh", "#!/bin/sh\n")
    assert r.run("", ms=300).shows("Tools")
    opened = r.run("a", ms=300).window("Asgard Home")
    for tool in tools:
        assert tool in opened, tool
    assert "launch /storage/.config/gmu/playlists/Files.sh (music)" in r.run("a a", ms=300).log     # alphabetical: Files first

# ---- Steam itself is a tool: Tools lists it and starts it as the PC system's Steam.desktop, as before; PC keeps the rest
STEAM_SYSTEMS = ("<systemList><system><name>music</name><fullname>Music Player</fullname><path>/storage/.config/gmu/playlists</path>"
                 '<extension>.sh .m3u</extension><emulators><emulator name="asgard-music"><cores><core default="true">x</core></cores>'
                 "</emulator></emulators></system><system><name>steam</name><fullname>Steam</fullname>"
                 "<path>/storage/.local/share/applications</path><extension>.desktop</extension><emulators>"
                 '<emulator name="steam"><cores><core default="true">steam</core></cores></emulator></emulators></system></systemList>')
with Root() as r:
    r.write("usr/config/emulationstation/es_systems.cfg", STEAM_SYSTEMS)
    r.write("storage/.config/gmu/playlists/Files.sh", "#!/bin/sh\n")
    r.write("storage/.local/share/applications/Steam.desktop", "[Desktop Entry]\nName=Steam\nExec=steam\n")
    r.write("storage/.local/share/applications/Gen1 Recomp.desktop", "[Desktop Entry]\nName=Gen1\nExec=/x/gen1.sh\n")
    tools = r.run("a", ms=300).window("Asgard Home")
    assert "Steam" in tools and "Files" in tools and "Gen1 Recomp" not in tools, tools
    assert "MUS" not in tools and "STE" not in tools, tools                # Tools' apps get no badge
    assert "launch /storage/.local/share/applications/Steam.desktop (steam)" in r.run("a down a", ms=300).log \
        or "launch /storage/.local/share/applications/Steam.desktop (steam)" in r.run("a right a", ms=300).log
    pc = r.run("right a", ms=300).window("Asgard Home")
    assert "Gen1 Recomp" in pc and "Steam" not in [t for t in pc if t == "Steam"], pc
with Root() as r:       # Steam was PC's only entry: no empty PC system left
    r.write("usr/config/emulationstation/es_systems.cfg", STEAM_SYSTEMS)
    r.write("storage/.config/gmu/playlists/Files.sh", "#!/bin/sh\n")
    r.write("storage/.local/share/applications/Steam.desktop", "[Desktop Entry]\nName=Steam\nExec=steam\n")
    home = r.run("", ms=300)
    assert home.shows("Tools") and not home.shows("PC"), home.texts

# ---- PORT-4: a PC app with X-Asgard-System sits in that tile (Ports, or Switch 2 with no games of its own), started as
# the PC's; the ones without it stay in PC, and a PC left empty is gone
def tile(name, full):
    return (f"<system><name>{name}</name><fullname>{full}</fullname><path>/storage/roms/{name}</path><extension>.sh"
            f'</extension><emulators><emulator name="x"><cores><core default="true">x</core></cores></emulator>'
            "</emulators></system>")
TILE_SYSTEMS = STEAM_SYSTEMS.replace("<systemList>", "<systemList>" + tile("ports", "Ports") + tile("switch2", "Switch 2"))
APPS = "storage/.local/share/applications"
with Root() as r:
    r.write("usr/config/emulationstation/es_systems.cfg", TILE_SYSTEMS)
    r.write("storage/.config/gmu/playlists/Files.sh", "#!/bin/sh\n")
    r.write("storage/roms/ports/Doom.sh", "#!/bin/sh\n")
    os.makedirs(f"{r.path}/storage/roms/switch2")
    r.write(f"{APPS}/Gen1 Recomp.desktop", "[Desktop Entry]\nName=Gen1\nExec=/x/gen1.sh\nX-Asgard-System=ports\n")
    r.write(f"{APPS}/Ocarina.desktop", "[Desktop Entry]\nName=Oot\nExec=/x/oot.sh\nX-Asgard-System=switch2\n")
    r.write(f"{APPS}/Hollow Knight.desktop", "[Desktop Entry]\nName=HK\nExec=/x/hk.sh\n")
    r.write(f"{APPS}/Nowhere.desktop", "[Desktop Entry]\nName=N\nExec=/x/n.sh\nX-Asgard-System=nosuch\n")
    home = r.run("", ms=300)
    assert home.texts.count("SWITCH2") == 1 and "PORTS" in home.texts and "STEAM" in home.texts, home.texts   # es order
    ports = r.run("a", ms=300).window("Asgard Home")
    assert "Doom" in ports and "Gen1 Recomp" in ports and "Hollow Knight" not in ports, ports
    assert ports.count("POR") == 2 and "STE" not in ports, ports          # the badge names Ports, not sys "steam"
    log = r.run("a right a", ms=300).log
    assert f"launch /{APPS}/Gen1 Recomp.desktop (steam)" in log, log      # still the PC's: its settings and saves stay
    switch2 = r.run("right a", ms=300).window("Asgard Home")
    assert "Ocarina" in switch2 and "Gen1 Recomp" not in switch2, switch2
    pc = r.run("right right right a", ms=300).window("Asgard Home")
    assert "Hollow Knight" in pc and "Nowhere" in pc and "Ocarina" not in pc and "Gen1 Recomp" not in pc, pc
with Root() as r:       # every PC app has a tile: no PC left, and Switch 2 stays hidden with nothing in it
    r.write("usr/config/emulationstation/es_systems.cfg", TILE_SYSTEMS)
    r.write("storage/.config/gmu/playlists/Files.sh", "#!/bin/sh\n")
    r.write(f"{APPS}/Gen1 Recomp.desktop", "[Desktop Entry]\nName=Gen1\nExec=/x/gen1.sh\nX-Asgard-System=ports\n")
    home = r.run("", ms=300)
    assert "PORTS" in home.texts and "STEAM" not in home.texts and "SWITCH2" not in home.texts, home.texts

# ---- The start scripts: each entry is made at boot, its windows go where they should
tuning = open(os.path.join(HERE, "../autostart/090-asgard-tuning")).read()
for link in ("/usr/bin/start_firefox.sh /storage/.config/gmu/playlists/Firefox.sh",
             "/usr/share/asgard/start_terminal.sh /storage/.config/gmu/playlists/Terminal.sh",
             "/usr/bin/start_moonlight-qt.sh /storage/.config/gmu/playlists/Moonlight.sh",
             "/usr/bin/start_asgard-files.sh /storage/.config/gmu/playlists/Files.sh",
             '/usr/bin/start_asgard-motion.sh "/storage/.config/gmu/playlists/Motion Clarity Test.sh"'):
    assert f"ln -sfn {link}" in tuning, link
TOP = "move container to output DSI-2, fullscreen enable"
BOTTOM = "move container to output DSI-1, fullscreen enable"
KEYBOARD = f"'[title=\"^Asgard Keyboard$\"] {BOTTOM}'"
SCRIPTS = {"apps/firefox/sources/start_firefox.sh": (TOP, KEYBOARD, "--osk firefox"),
           "asgard/sources/start_terminal.sh": (TOP, KEYBOARD, "--osk qterminal"),
           "apps/moonlight-qt/sources/start_moonlight-qt.sh": (TOP,),
           "asgard-home/src/start_asgard-files.sh": (TOP, BOTTOM),
           "asgard-home/src/start_asgard-music.sh": (TOP, BOTTOM),
           "asgard-home/src/start_asgard-motion.sh": (TOP, BOTTOM)}
for script, wanted in SCRIPTS.items():
    text = open(os.path.join(PACKAGES, script)).read()
    for part in wanted:
        assert part in text, (script, part)
print("ok")
