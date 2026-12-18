# spec: SET-1 SET-6 SET-3 SET-4 SET-5 NET-1 NET-2 NET-3 NET-4 LOOK-2 LOOK-3 OLED-2 SND-4 XFER-3
# requires: file:build/AsgardOS-SM8550.aarch64/toolchain/usr/local/qt6/lib/libQt6Quick.so cmd:cmake
"""Run: python -I test_home_settings.py  (no Thor): Settings on the host, offscreen, driven by pad presses. On a host commands
are logged, not run, and a QML copy answers backend.exec with canned output, so this checks what is offered and what it
would run, never that a radio joins or a sound plays (device and human checks). SET-3: the confirmations and the offer, the
.tar-only listing is test_update_offer.py. SET-4: live changes and the row that says it needs a restart; whether every
setting that could apply live does is a human check. OLED-2: the switch, its re-send and the boot path; the driver is
test_ultra_black_driver.py. LOOK-3: Theme's timings; test_look_motion.py for what still moves with animations off. SND-4: the
settings and the code path; hearing them is a human check."""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../tools/test"))
import home_harness as hh  # noqa: E402
from home_harness import CFG, Root  # noqa: E402

# Settings' sidebar: Start opens it on General; the rest are this many downs away, then A enters the list.
GENERAL, APPEARANCE, LIBRARY, ACHIEVEMENTS, HARDWARE, ABOUT, POWER = range(7)
AUDIO, DISPLAY, PERFORMANCE, NETWORK, STORAGE = range(5)   # rows of Hardware


def keys(*parts):
    return " ".join(p for p in parts if p)


def cat(n):
    return keys("start", *["down"] * n, "a")


def row(n, then="a"):
    return keys(*["down"] * n, then)


def hardware(n):
    return keys(cat(HARDWARE), row(n))


TOP_SCREEN = keys(hardware(DISPLAY), row(3))     # Display: split, brightness, screens off after, then Top screen


def copy(root, answers=None, probes=False):
    """Home's QML, with backend.exec answering `answers` ({regex: output}, logged like the real one) and Theme's values on
    the root (the dump shows the root's plain properties)."""
    out = f"{root.path}/.qml"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(f"{hh.SRC}/qml", out)
    text = open(f"{out}/Settings.qml").read()
    assert "backend.exec(" in text
    text = text.replace("backend.exec(", "fakeExec(")
    text = text.replace("    function close() {", """    readonly property var answers: %s
    function fakeExec(cmd, done) {
        console.log("exec: " + cmd)
        let out = ""
        for (const k in answers) if (new RegExp(k).test(cmd)) out = answers[k]
        if (done) Qt.callLater(done, out)
    }
    function close() {""" % json.dumps(answers or {}))
    open(f"{out}/Settings.qml", "w").write(text)
    if probes:
        text = open(f"{out}/Main.qml").read()
        old = "    property int tab: 0"
        assert old in text
        text = text.replace(old, '    readonly property int themeAnim: Theme.anim\n    readonly property int themeFade: Theme.fade\n'
                                 '    readonly property string themeSel: "" + Theme.selA + Theme.selB\n' + old)
        open(f"{out}/Main.qml", "w").write(text)
    return {"ASGARD_HOME_QML": out}


def press(root, sequence, answers=None, probes=False):
    return root.run(sequence, env=copy(root, answers, probes), ms=300)


def cfg(root, key):
    values = [line.split("=", 1)[1] for line in root.read(CFG).splitlines() if line.startswith(key + "=")]
    return values[-1] if values else None


# ---- SET-1: what Settings offers
OFFERS = {GENERAL: ["Device name", "Date & time", "Emulator options"], APPEARANCE: ["Accent colour", "Animations"],
          LIBRARY: ["Rescan library"], ACHIEVEMENTS: ["Account", "Hardcore mode"], ABOUT: ["Asgard OS", "Linux", "Emulators", "Updates", "Debug"],
          POWER: ["Sleep", "Restart", "Power off"]}
with Root() as r:
    r.library()
    for n, titles in OFFERS.items():
        shown = r.run(cat(n), ms=300).window("Asgard Home")
        for title in titles:
            assert title in shown, title
    # Device name, with the on-screen keyboard: A types the first key (q), Start is Done.
    named = press(r, keys(cat(GENERAL), row(1), "a"))
    assert named.shows("Device name") and named.shows("q")
    press(r, keys(cat(GENERAL), row(1), "a", "start"))
    assert cfg(r, "system.hostname") == "TESTq"
    # Date and time zone
    dates = press(r, keys(cat(GENERAL), row(2)))
    assert dates.shows("Automatic date & time") and dates.shows("Time zone")
    assert "Europe" in press(r, keys(cat(GENERAL), row(2), row(1))).window("Asgard Home")
    zone = press(r, keys(cat(GENERAL), row(2), row(1), row(0)))       # UTC, the first row
    assert "restart tz-data" in zone.log and cfg(r, "system.timezone") == "UTC"
    # Emulator options per console
    consoles = press(r, keys(cat(GENERAL), row(3)))
    assert consoles.shows("GBA console") and consoles.shows("NDS console")
    assert press(r, keys(cat(GENERAL), row(3), row(0))).shows("Shaders, aspect ratio and more for GBA console")
    # Rescan: a second scan after the one at start
    assert press(r, cat(LIBRARY)).log.count("library:") == 1
    assert press(r, keys(cat(LIBRARY), row(1))).log.count("library:") == 2
    # RetroAchievements sign-in, hardcore
    signing = press(r, keys(cat(ACHIEVEMENTS), row(8)))               # 2 switches, 6 options, then Account
    assert signing.shows("RetroAchievements username")
    press(r, keys(cat(ACHIEVEMENTS), row(8), "a", "start", "a", "start"))
    assert cfg(r, "global.retroachievements.username") == "q" and cfg(r, "global.retroachievements.password") == "q"
    press(r, keys(cat(ACHIEVEMENTS), row(1)))
    assert cfg(r, "global.retroachievements.hardcore") == "1"
    # Debug, sleep
    assert press(r, keys(cat(ABOUT), row(6))).shows("Sleep audit")
    assert "shell: python3 /usr/share/asgard/asgard-transfers.py sleep" in press(r, keys(cat(POWER), row(0))).log   # XFER-3

# ---- SET-3: restart and power off ask first. The update row: only with something to install, and it asks too.
with Root() as r:
    r.library()
    for n, title, command in ((1, "Restart", "systemctl reboot"), (2, "Power off", "systemctl poweroff")):
        asked = press(r, keys(cat(POWER), row(n)))
        assert asked.shows(f"{title} the Thor now?") and command not in asked.log
        cancelled = press(r, keys(cat(POWER), row(n), "b"))
        assert not cancelled.shows("the Thor now?") and command not in cancelled.log
        assert f"shell: {command}" in press(r, keys(cat(POWER), row(n), "a")).log
    assert not press(r, cat(ABOUT)).shows("Install update")
    r.write("sys/class/power_supply/battery/capacity", "80\n")   # installing needs 30% or the charger (test_home_update.py)
    update = {"ls /storage/.update": "/storage/.update/AsgardOS.tar"}
    assert press(r, cat(ABOUT), update).shows("Install update")
    asked = press(r, keys(cat(ABOUT), row(5)), update)
    assert asked.shows("installs AsgardOS.tar") and "systemctl reboot" not in asked.log
    assert "shell: systemctl reboot" in press(r, keys(cat(ABOUT), row(5), "a"), update).log

# ---- SET-6: About shows the kernel and, on its own page, each shipped emulator's version from the image's list
with Root() as r:
    r.library()
    versions = {"uname -r": "7.3.1-asgard", "emulator-versions": "Azahar\t2126.2\nEden\tv0.2.1\nmelonDS\tcommit 906e9eb"}
    about = press(r, cat(ABOUT), versions)
    assert about.shows("7.3.1-asgard") and about.shows("3 emulators and their versions")
    emus = press(r, keys(cat(ABOUT), row(4)), versions)
    for text in ("Azahar", "2126.2", "Eden", "v0.2.1", "melonDS", "commit 906e9eb"):
        assert emus.shows(text), text
    assert press(r, keys(cat(ABOUT), row(4))).shows("Versions unknown")    # an image without the list

# ---- LOOK-2: the accents, aurora by default. SET-4: they apply at once. LOOK-3: timings, and the Animations switch.
with Root() as r:
    r.library()
    aurora = press(r, "", probes=True).props
    assert aurora["themeSel"] == "#47d1ff#8f7dff"
    seen = {}
    for name in ("sunset", "mint", "gold", "aurora"):                 # one step each, from the saved one
        res = press(r, keys(cat(APPEARANCE), "right"), probes=True)
        assert cfg(r, "asgard.accent") == name                        # saved, and in the running Home
        seen[name] = res.props["themeSel"]
    assert seen["aurora"] == aurora["themeSel"] and len(set(seen.values())) == 4
    assert aurora["themeAnim"] == "180" and aurora["themeFade"] == "320"
    off = press(r, keys(cat(APPEARANCE), row(1)), probes=True).props   # Animations: off, without a restart (SET-4)
    assert cfg(r, "asgard.animations") == "0" and off["themeAnim"] == "0" and off["themeFade"] == "0"
    assert press(r, "", probes=True).props["themeAnim"] == "0"        # a new start keeps it
QML = os.path.join(HERE, "../../asgard-home/src/qml")
assert "Behavior on scale { NumberAnimation { duration: Theme.anim" in open(f"{QML}/Tile.qml").read()   # the selection's move
assert open(f"{QML}/Backdrop.qml").read().count("NumberAnimation { duration: Theme.fade }") == 2        # the art's crossfade

# ---- SET-4: a change applies at once; the one that can't says so on its row
with Root() as r:
    r.library()
    assert press(r, cat(GENERAL)).shows("applies after a restart")    # Device name
    live = [(keys(hardware(AUDIO), row(2, "right")), "shell: volume 60", "audio.volume"),
            (keys(hardware(DISPLAY), row(1, "right")), "shell: brightness set 60", "display.brightness2"),
            (keys(hardware(DISPLAY), row(2, "right")), "shell: systemctl restart thor-idle-blank", "asgard.idle_blank")]
    for sequence, effect, key in live:
        assert effect in press(r, sequence).log, effect
        assert cfg(r, key), key

# ---- OLED-2: the switch in Settings re-sends it by cycling the screen; the driver and the boot path do the rest
with Root() as r:
    r.library()
    assert press(r, TOP_SCREEN).shows("OLED Ultra Black")
    res = press(r, keys(TOP_SCREEN, row(4)))
    assert cfg(r, "asgard.ultra_black") == "0"
    sent = re.search(r"shell: echo N > /sys/module/panel_chipone_icna35xx/parameters/ultra_black;(.*)", res.log)
    assert sent and sent.group(1).index("DSI-2 power off") < sent.group(1).index("DSI-2 power on")
boot = open(os.path.join(HERE, "thor-sway-rotate.sh")).read()
assert re.search(r"asgard\\\.ultra_black=.*\n.*> /sys/module/panel_chipone_icna35xx/parameters/ultra_black", boot)

# ---- NET-1
with Root() as r:
    r.library()
    r.write(CFG, "system.hostname=TEST\nbluetooth.enabled=1\nwifi.enabled=1\n")
    answers = {"wifictl list": "HomeNet\nCafe", "iso3166": "DE\tGermany\nIL\tIsrael",
               "asgardos-bluetooth list": '<device id="AA:BB" name="Pad" connected="no"/>', "^usbgadget$": "disabled",
               "asgardos-bluetooth scan_list": '<device id="AA:BB" name="Pad" type="joystick"/>\n'
                                               '<device id="CC:DD" name="Headphones" type="audio"/>'}
    network = hardware(NETWORK)
    shown = press(r, network, answers).window("Asgard Home")
    for title in ("Wi-Fi", "Bluetooth", "USB connection", "SSH", "Samba", "Syncthing", "Library Manager", "Tailscale", "ZeroTier",
                  "WireGuard"):
        assert title in shown, title
    wifi = keys(network, "a")
    assert "HomeNet" in press(r, wifi, answers).window("Asgard Home")  # scanned on opening
    assert "exec: wifictl list" in press(r, keys(wifi, row(2)), answers).log   # the switch, Country, then Scan
    typing = press(r, keys(wifi, row(3)), answers)                     # the first network: its password, on the keyboard
    assert typing.shows("Password for HomeNet")
    joined = press(r, keys(wifi, row(3), "a", "start"), answers)
    assert "exec: wifictl connect 'HomeNet' 'q'" in joined.log and cfg(r, "wifi.ssid") == "HomeNet"
    # NET-4: the country, from tzdata's list; unset says what it costs. Picking one saves it and applies it at once.
    assert press(r, wifi, answers).shows("Not set: 5 GHz networks are found slowly")
    countries = press(r, keys(wifi, row(1)), answers)                  # Not set, then the countries by name
    assert countries.shows("Germany") and countries.shows("Israel")
    picked = press(r, keys(wifi, row(1), row(2)), answers)             # Israel
    assert "exec: iw reg set 'IL'" in picked.log and cfg(r, "wifi.country") == "IL"
    assert press(r, wifi, answers).shows("Israel (IL)")
    cleared = press(r, keys(wifi, row(1), row(0)), answers)            # Not set: the world domain again
    assert "exec: iw reg set 00" in cleared.log and cfg(r, "wifi.country") in ("", None)
    bt = keys(network, row(1))
    pairing = keys(bt, row(1))                                         # a list of what's nearby, already paired left out
    found = press(r, pairing, answers)
    assert "exec: asgardos-bluetooth scan_start" in found.log and "exec: asgardos-bluetooth scan_list" in found.log
    assert found.shows("Headphones") and "scan_stop" not in found.log
    assert "exec: asgardos-bluetooth trust CC:DD" in press(r, keys(pairing, row(1)), answers).log   # first row of the list
    assert "exec: asgardos-bluetooth scan_stop" in press(r, keys(pairing, "b"), answers).log        # leaving stops the scan
    assert "exec: asgardos-bluetooth scan_stop" in press(r, keys(pairing, "start"), answers).log    # so does closing Settings
    assert "Pad" in press(r, bt, answers).window("Asgard Home")
    failing = {**answers, "asgardos-bluetooth connect": "INFO: Attempting to connect...\nERROR: Couldn't connect. Is the device on and nearby?"}
    tried = press(r, keys(bt, row(2), "a"), failing)                   # Connect that fails says so, on the page
    assert "exec: asgardos-bluetooth connect AA:BB" in tried.log and tried.shows("Couldn't connect"), tried.log
    charged = {**answers, "asgardos-bluetooth list": '<device id="AA:BB" name="Pad" connected="yes" battery="64"/>'}
    assert press(r, bt, charged).shows("battery 64%")                  # a connected device's battery, in the list
    assert press(r, keys(bt, row(2)), charged).shows("64%")            # and on its page
    playing = {**answers, "asgardos-bluetooth list": '<device id="AA:BB" name="Phones" connected="yes" battery="" codec="LDAC"/>'}
    assert press(r, bt, playing).shows("Connected  ·  LDAC")           # a connected device's audio codec, in the list
    assert press(r, keys(bt, row(2)), playing).shows("Audio codec")    # and on its page
    choosing = {**answers, "asgardos-bluetooth list":
                '<device id="AA:BB" name="Phones" connected="yes" battery="" codec="LDAC" codecs="LDAC,AAC,SBC-XQ,SBC"/>'}
    assert "exec: asgardos-bluetooth codec AA:BB 'AAC'" in press(r, keys(bt, row(2), row(2, "right")), choosing).log
    assert "exec: asgardos-bluetooth codec AA:BB 'SBC'" in press(r, keys(bt, row(2), row(2, "left")), choosing).log  # wraps
    reopening = {**answers, "asgardos-bluetooth list":
                 '<device id="AA:BB" name="Phones" connected="yes" battery="" codec="" codecs="LDAC,AAC,SBC-XQ,SBC"/>'}
    assert press(r, keys(bt, row(2)), reopening).shows("Audio codec")  # mid-switch, no codec yet: the row stays
    asked = press(r, keys(bt, row(2), row(1)), answers)                # the device's page: Forget, which asks
    assert asked.shows("Forget Pad?") and "asgardos-bluetooth remove" not in asked.log
    assert "exec: asgardos-bluetooth remove AA:BB" in press(r, keys(bt, row(2), row(1), "a"), answers).log
    assert "usbgadget network" in press(r, keys(network, row(2, "right")), answers).log
    for n, key, unit in ((4, "ssh.enabled", "sshd"), (5, "samba.enabled", "smbd nmbd"), (6, "syncthing.enabled", "syncthing")):
        res = press(r, keys(network, row(n)), answers)
        assert cfg(r, key) == "1" and f"shell: systemctl start {unit}" in res.log, key

# ---- NET-2
with Root() as r:
    r.library()
    r.write(CFG, "system.hostname=TEST\ntailscale.up=1\nzerotier.up=1\n")
    network = hardware(NETWORK)
    tailscale = {"tailscale status": json.dumps({"BackendState": "NeedsLogin", "AuthURL": "https://login.tailscale.com/a/x1"})}
    # rows: Wi-Fi, Bluetooth, USB, IP, SSH, Samba, Syncthing, Library Manager (LIB-5), then the VPNs
    page = press(r, keys(network, row(8)), tailscale)
    assert page.shows("login.tailscale.com/a/x1")                      # the sign-in link, on screen
    assert " up --hostname=" in press(r, keys(network, row(8), row(1)), tailscale).log
    zerotier = keys(network, row(9), row(2))                           # the switch, node ID, then Join a network
    ident = " ".join(["up"] + ["a"] * 16 + ["start"])                  # up: the digits row; 16 times the 1
    assert press(r, zerotier).shows("ZeroTier network ID")
    assert "join 1111111111111111" in press(r, keys(zerotier, ident)).log
    bad = press(r, keys(zerotier, "up a start"))                       # one character: not an ID, and said so
    assert bad.shows("Not a network ID") and " join " not in bad.log
    wireguard = {"wireguard": "F:home\nC:office:wireguard:activated"}
    page = press(r, keys(network, row(10)), wireguard)
    assert page.shows("home") and page.shows("office") and page.shows("/storage/.config/wireguard")
    imported = press(r, keys(network, row(10), "a"), wireguard)
    assert "nmcli connection import type wireguard file '/storage/.config/wireguard/home.conf'" in imported.log
    # NET-3: the command it ran, run here against a fake nmcli: a split tunnel loses the catch-all DNS, a full one keeps it
    cmd = re.search(r"exec: (\(set --.*\) 2>&1)", imported.log).group(1)
    for allowed, split in (("192.168.50.0/24, 192.168.49.0/24", True), ("0.0.0.0/0, ::/0", False), ("10.0.0.0/8,::/0", False)):
        d = f"{r.path}/net3"
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(f"{d}/bin")
        r.write("net3/home.conf", f"[Interface]\nDNS = 10.0.0.1\n[Peer]\nEndpoint = vpn.example:51820\nAllowedIPs = {allowed}\n")
        r.write("net3/bin/nmcli", 'for a in "$@"; do printf "<%s>" "$a"; done >> "$NMLOG"; echo >> "$NMLOG"\n')
        os.chmod(f"{d}/bin/nmcli", 0o755)
        subprocess.run(["sh", "-c", cmd.replace("/storage/.config/wireguard", d)], check=True, capture_output=True,
                       env={"PATH": f"{d}/bin:/usr/bin:/bin", "NMLOG": f"{d}/log"})
        calls = open(f"{d}/log").read().splitlines()
        assert calls[0].startswith("<connection><import>") and calls[-1] == "<connection><up><home>", calls
        modify = calls[1]
        assert modify.startswith("<connection><modify><home><connection.autoconnect><yes>"), calls
        assert ("<ipv4.dns-search><><ipv6.dns-search><><ipv4.never-default><yes><ipv6.never-default><yes>" in modify) == split, \
            (allowed, modify)

# ---- SET-5: Storage, from df (the Thor's own answer, 2026-11-08): internal, SD card, games folder, system; no card
DF = "df -PkT"
with Root() as r:
    r.library()
    card = {DF: "/storage /dev/sda19 ext4 197797304 62741964 135038956 32% /storage\n"
                "/storage/games-external /dev/mmcblk0p1 exfat 488552448 156551680 332000768 32% /storage/games-external\n"
                "/flash /dev/sda18 vfat 2092928 1668644 424284 80% /flash\n"
                "/storage/roms /dev/mmcblk0p1 exfat 488552448 156551680 332000768 32% /storage/games-external"}
    assert press(r, cat(HARDWARE), card).shows("138 GB free inside  ·  340 GB free on the SD card")
    page = press(r, hardware(STORAGE), card)
    assert "exec: for p in /storage /storage/games-external /flash /storage/roms; do" in page.log
    for text in ("138 GB free of 203 GB  ·  64.2 GB used (32%)", "340 GB free of 500 GB  ·  160 GB used (32%)  ·  exfat",
                 "On the SD card  ·  /storage/roms", "434 MB free of 2.14 GB  ·  1.71 GB used (80%)"):
        assert page.shows(text), text
    # No card: games-external is a folder on /storage, so df names /storage as its mount; a path df can't read is empty
    none = {DF: "/storage /dev/sda19 ext4 197797304 62741964 135038956 32% /storage\n"
                "/storage/games-external /dev/sda19 ext4 197797304 62741964 135038956 32% /storage\n/flash \n"
                "/storage/roms /dev/sda19 ext4 197797304 62741964 135038956 32% /storage"}
    page = press(r, hardware(STORAGE), none)
    assert page.shows("No SD card in") and page.shows("On the internal storage") and not page.shows("System")
    assert "asgard-storage.py scan sd" not in press(r, keys(hardware(STORAGE), "down", "a"), none).log   # no card: nothing to open
    assert press(r, cat(HARDWARE), none).shows("138 GB free inside  ·  No SD card")
    # A volume's breakdown: Internal storage opens it from asgard-storage.py's cache (scan, canned), then measures it
    # again (refresh) and shows that; its categories list their items largest first, A on one asks, Delete runs the
    # delete for that exact path, then measures again (games: and rescans). BIOS and Steam itself aren't deletable.
    def measured(cached, game_gb):
        return {"volume": "internal", "top": "/storage", "total": 202544439296, "used": 64247771136, "free": 138279890944,
                "at": 1765700000, "cached": cached,
                "games": {"size": (game_gb + 1.5) * 1e9, "count": 3, "items": [
                    {"name": "Final Fantasy VII", "system": "PlayStation", "path": "/storage/games-internal/roms/psx/Final Fantasy VII", "size": game_gb * 1e9},
                    {"name": "Crash", "system": "PlayStation", "path": "/storage/games-internal/roms/psx/Crash.cue", "size": 1e9,
                     "also": ["/storage/games-internal/roms/psx/Crash (Track 1).bin", "/storage/games-internal/roms/psx/Crash (Track 2).bin"]},
                    {"name": "Pokemon X", "system": "Nintendo 3DS", "path": "/storage/games-external/ROMs/3ds/Pokemon X.3ds", "size": 5e8,
                     "also": ["/storage/games-external/HD Repack/Pokemon X"], "addons": ["HD Repack/Pokemon X"]},
                    {"name": "OoT", "system": "Nintendo Switch 2", "where": "outside the ROM folders",
                     "path": "/storage/games-external/Switch2/OoT.nup", "size": 1e8}]},
                "pc": {"size": 4e9, "count": 2, "items": [
                    {"name": "Peanuts Native", "path": "/storage/games-external/PC Games/Peanuts Native", "size": 3e9, "apps": ["Persona 4 Golden", "Persona 5 Royal"]},
                    {"name": "Steam", "path": "/storage/games-internal/roms/steam", "size": 1e9, "apps": ["Steam"], "fixed": True}]},
                "music": {"size": 5e7, "count": 1, "items": [{"name": "it's.mp3", "path": "/storage/games-internal/roms/music/it's.mp3", "size": 5e7}]},
                "media": {"size": 0, "count": 0, "items": []},
                "bios": {"size": 2e7, "count": 1, "items": [{"name": "scph1001.bin", "path": "/storage/games-internal/roms/bios/scph1001.bin", "size": 2e7}]},
                "backups": {"size": 3e8, "count": 1, "items": [{"name": "Backups/", "path": "/storage/Backups", "size": 3e8}]},
                "android": {"size": 2e8, "count": 1, "items": [{"name": "APKs/", "path": "/storage/APKs", "size": 2e8}]},
                "other": {"size": 6e8, "count": 250, "items": [{"name": "Downloads/", "path": "/storage/Downloads", "size": 6e8}]},
                "system": {"size": 6e10}}
    inside = dict(card, **{"asgard-storage.py scan internal": json.dumps(measured(True, 2)),
                           "asgard-storage.py refresh internal": json.dumps(measured(False, 5)),
                           "asgard-storage.py delete": '{"freed": 2000000000}'})
    GAMES, PC, MUSIC, BIOS, BACKUPS, ANDROID, OTHER = 2, 3, 4, 5, 6, 7, 8   # under the volume's space and when; no Media
    page = press(r, keys(hardware(STORAGE), "a"), inside)
    assert "exec: python3 /usr/share/asgard/asgard-storage.py scan internal" in page.log
    assert "exec: python3 /usr/share/asgard/asgard-storage.py refresh internal" in page.log   # the cache, then measured again
    for text in ("138 GB free of 203 GB  ·  64.2 GB used (32%)", "6.50 GB  ·  3 games", "4.00 GB  ·  2 folders",
                 "300 MB  ·  1 item", "200 MB  ·  1 item",
                 "50 MB  ·  1 file", "20 MB  ·  1 file", "600 MB  ·  250 items",
                 "60.0 GB  ·  settings, saves, emulator and app data, the file system"):
        assert page.shows(text), text
    assert not page.shows("Scraped art and videos") and page.shows("Measured again every 30 minutes, reading only what changed")
    games = press(r, keys(hardware(STORAGE), "a", row(GAMES)), inside)
    assert games.shows("5.00 GB  ·  PlayStation") and games.shows("1.00 GB  ·  PlayStation  ·  with 2 other files")
    assert games.texts.index("Final Fantasy VII") < games.texts.index("Crash")
    assert games.shows("500 MB  ·  Nintendo 3DS  ·  with HD Repack/Pokemon X")      # its texture pack: no "other files"
    assert games.shows("100 MB  ·  Nintendo Switch 2, outside the ROM folders")
    pack = press(r, keys(hardware(STORAGE), "a", row(GAMES), row(2)), inside)
    assert pack.shows("It and the 1 file or folder that go with it are deleted for good") and pack.shows("That includes HD Repack/Pokemon X.")
    ask = press(r, keys(hardware(STORAGE), "a", row(GAMES), "a"), inside)
    assert ask.shows("Delete Final Fantasy VII") and ask.shows("there's no trash. Its saves stay.")
    assert "asgard-storage.py delete" not in ask.log
    done = press(r, keys(hardware(STORAGE), "a", row(GAMES), "a", "a"), inside)
    assert ("exec: python3 /usr/share/asgard/asgard-storage.py delete internal games "
            "'/storage/games-internal/roms/psx/Final Fantasy VII'") in done.log
    assert done.log.count("asgard-storage.py scan internal") == 2 and done.shows("Deleted Final Fantasy VII, 2.00 GB freed")
    assert done.log.count("library: ") == 2, done.log                       # Home rescanned its library
    crash = press(r, keys(hardware(STORAGE), "a", row(GAMES), row(1)), inside)
    assert crash.shows("It and the 2 files and folders that go with it are deleted for good")
    pc = press(r, keys(hardware(STORAGE), "a", row(PC), "a"), inside)
    assert pc.shows("Persona 4 Golden, Persona 5 Royal start from it: not without it.")
    steam = press(r, keys(hardware(STORAGE), "a", row(PC), row(1)), inside)  # Steam itself: shown, not deleted
    assert steam.shows("1.00 GB  ·  Steam") and not steam.shows("Delete Steam")
    bios = press(r, keys(hardware(STORAGE), "a", row(BIOS), "a"), inside)
    assert bios.shows("scph1001.bin") and not bios.shows("Delete scph1001.bin")
    song = press(r, keys(hardware(STORAGE), "a", row(MUSIC), "a", "a"), inside)    # a quote in the name stays one argument
    assert "delete internal music '/storage/games-internal/roms/music/it'\\''s.mp3'" in song.log, song.log
    assert song.log.count("library: ") == 1
    backup = press(r, keys(hardware(STORAGE), "a", row(BACKUPS), "a"), inside)
    assert backup.shows("Delete Backups/") and backup.shows("A backup can't be made again")
    apk = press(r, keys(hardware(STORAGE), "a", row(ANDROID), "a"), inside)
    assert apk.shows("Delete APKs/") and apk.shows("Asgard doesn't run Android apps.")
    other = press(r, keys(hardware(STORAGE), "a", row(OTHER)), inside)
    assert other.shows("The 1 largest of 250 items") and other.shows("Downloads/")
    assert press(r, keys(hardware(STORAGE), "a", row(OTHER), "down", "a"), inside).shows("The folder is deleted for good")
    # PWR-5: while asgard-charge-limit.sh has a recalibration due, the Charge limit row says the next charge goes to 100%
    due = {"cat /run/asgard-charge-recal": "6680000 7091000"}
    assert "exec: cat /run/asgard-charge-recal" in press(r, hardware(PERFORMANCE), due).log
    assert press(r, keys(hardware(PERFORMANCE), *["down"] * 8), due).shows("to recalibrate the battery gauge")
    assert not press(r, keys(hardware(PERFORMANCE), *["down"] * 8)).shows("to recalibrate the battery gauge")

# ---- SND-4: the settings; pw-play and no Qt Multimedia
with Root() as r:
    r.library()
    audio = hardware(AUDIO)
    shown = press(r, audio).window("Asgard Home")
    assert "Menu sounds" in shown and "Menu sound volume" in shown and "Charger sounds" in shown
    press(r, keys(audio, "a"))
    assert cfg(r, "asgard.sounds") == "0"
    press(r, keys(audio, row(1, "left")))
    assert cfg(r, "asgard.sounds_volume") == "25"
    press(r, keys(audio, row(7)))                                      # past the volume, the EQ and tone rows
    assert cfg(r, "asgard.charger_sounds") == "0"
home = os.path.join(HERE, "../../asgard-home/src")
backend = open(f"{home}/backend.cpp").read()
assert re.search(r'void Backend::sound\(.*?\{[^}]*getSetting\("asgard\.sounds", "1"\) == "1"\)\s*play\(name\)', backend, re.S)
assert re.search(r'getSetting\("asgard\.charger_sounds", "1"\) == "1"\)\s*play\(', backend)
assert re.search(r'void Backend::play\(.*?startDetached\("pw-play", \{"--volume=" \+ .*?asgard\.sounds_volume', backend, re.S)
linked = re.search(r"find_package\(Qt6 REQUIRED COMPONENTS (.*?)\)", open(f"{home}/CMakeLists.txt").read()).group(1)
assert "Multimedia" not in linked
for name in os.listdir(f"{home}/qml"):
    if name.endswith(".qml"):
        assert "import QtMultimedia" not in open(f"{home}/qml/{name}").read(), name
print("ok")
