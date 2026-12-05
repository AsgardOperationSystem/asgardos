#!/usr/bin/env python3
# spec: GAME-11 INP-1
# Reads the emulators' shipped pad configs and checks each against the pad games see: InputPlumber's virtual DualSense
# (GAME-9), as SDL2 numbers it through evdev (GUID 0300fd57...11810000, checked on a Thor 2026-11-21). The emulated A is
# the Thor's printed A (east), B is B (south), X is X (north), Y is Y (west); a PlayStation's Cross is south. Home alone
# is Asgard's (MENU-1), so nothing binds it alone. A config numbered for the raw Thor pad (AYN Odin2 Gamepad: Select b6,
# Start b7, Home b8, d-pad b11-b14) binds the wrong buttons here.
import glob
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
SA = os.path.join(ROOT, "packages", "emulators", "standalone")

# SDL2 joystick buttons of the virtual DualSense: hid-playstation's keys in keycode order.
SOUTH, EAST, NORTH, WEST, L1, R1, L2, R2, SELECT, START, HOME, L3, R3 = range(13)
THOR_A, THOR_B, THOR_X, THOR_Y = EAST, SOUTH, NORTH, WEST

failures = []


def read(*path):
    with open(os.path.join(SA, *path)) as f:
        return f.read()


def keys(text, sep="="):
    """key -> value of key=value / key = value lines (the last one wins)."""
    out = {}
    for line in text.splitlines():
        if sep in line and not line.lstrip().startswith(("#", ";", "[")):
            k, v = line.split(sep, 1)
            out[k.strip()] = v.strip()
    return out


def expect(what, got, want):
    if got != want:
        failures.append(f"{what}: {got!r}, want {want!r}")


def section(text, name):
    """key = value lines of one [name] section of an ini."""
    m = re.search(rf"^\[{re.escape(name)}\]\n(.*?)(?=^\[|\Z)", text, re.M | re.S)
    if not m:
        raise KeyError(f"[{name}]")
    return keys(m.group(1))


def sticks(what, pad, axis):
    """Both sticks point the way they're pushed: left/up on the axis' minus side. axis(name) gives the binding."""
    for stick, side in (("L", "Left"), ("R", "Right")):
        for direction, sign, xy in (("Left", "-", "X"), ("Right", "+", "X"), ("Up", "-", "Y"), ("Down", "+", "Y")):
            expect(f"{what} {stick}{direction}", pad[f"{stick}{direction}"], axis(sign, side, xy))


def duckstation():
    pad = section(read("duckstation-sa", "config", "InputPlumber", "settings.ini"), "Pad1")
    for button, name in (("Cross", "A"), ("Circle", "B"), ("Triangle", "Y"), ("Square", "X")):  # SDL names: by position
        expect(f"DuckStation {button}", pad[button], f"SDL-0/{name}")
    sticks("DuckStation", pad, lambda sign, side, xy: f"SDL-0/{sign}{side}{xy}")


def pcsx2(what, text):
    """ARMSX2 and AetherSX2 (PCSX2's ini): Cross is south, and Home alone opens the pause menu through the Esc that
    thor_ayn_button.py sends, and does nothing in the game."""
    pad = section(text, "Pad1")
    for button, names in (("Cross", ("A", "FaceSouth")), ("Circle", ("B", "FaceEast")),
                          ("Triangle", ("Y", "FaceNorth")), ("Square", ("X", "FaceWest"))):
        if pad[button] not in (f"SDL-0/{n}" for n in names):
            failures.append(f"{what} {button}: {pad[button]!r}, want south/east/north/west by position")
    sticks(what, pad, lambda sign, side, xy: f"SDL-0/{sign}{side}{xy}")
    for k, v in pad.items():
        if v == "SDL-0/Guide":
            failures.append(f"{what}: the PS2's {k} is bound to Home alone")
    hotkeys = re.search(r"^\[Hotkeys\]\n(.*?)(?=^\[|\Z)", text, re.M | re.S).group(1)
    if "OpenPauseMenu = Keyboard/Escape" not in hotkeys.splitlines():
        failures.append(f"{what}: Esc (Home's tap) doesn't open the pause menu")


def armsx2():
    pcsx2("ARMSX2", read("armsx2-sa", "config", "inputplumber", "ARMSX2", "inis", "PCSX2.ini"))


def aethersx2():
    pcsx2("AetherSX2", read("aethersx2-sa", "config", "InputPlumber", "aethersx2", "inis", "PCSX2.ini"))


FLYCAST_PAD = ("flycast-sa", "config", "InputPlumber", "SDL_Sony Interactive Entertainment DualSense Wireless Controller.cfg")


def flycast():
    """Flycast's pad file holds the Home combos (menu, load, save, quit, fast-forward). A gptokeyb beside it pressed
    each of them a second time, which toggled fast-forward straight back off."""
    combos = section(read(*FLYCAST_PAD), "combo").values()
    for action in ("btn_menu", "btn_jump_state", "btn_quick_save", "btn_escape", "btn_fforward"):
        if not any(v.startswith(f"{HOME},") and f":{action}:" in v for v in combos):
            failures.append(f"Flycast: no Home combo for {action}")
    digital = {v.split(":")[1]: int(v.split(":")[0]) for v in section(read(*FLYCAST_PAD), "digital").values()}
    for button, want in (("btn_a", THOR_A), ("btn_b", THOR_B), ("btn_x", THOR_X), ("btn_y", THOR_Y)):
        expect(f"Flycast Dreamcast {button[4:].upper()}", digital.get(button), want)
    launcher = read("flycast-sa", "scripts", "start_flycast.sh")
    if re.search(r"^[^#]*(GPTOKEYB|gptokeyb)", launcher, re.M):
        failures.append("Flycast: start_flycast.sh runs gptokeyb beside the pad file's own Home combos")


def eden():
    """Eden (SDL3 since the 2026-11-26 nightly, by GUID and button number): the Switch's A on the Thor's A, and its
    motion from asgard-motiond's DSU server (INP-1) for player 1 and the handheld; Eden's default leaves motion on the
    keys 7 and 8. Eden Duo's config is seeded from this one. SDL3 gives the pad another GUID than SDL2 and numbers it
    in HIDAPI order, so a config left in SDL2's matched no pad: no button worked (Link's Awakening, 2026-12-05).
    start_eden.sh rewrites the handheld's bindings on every start, so an install's older config gets the same ones."""
    S_SOUTH, S_EAST, S_WEST, S_NORTH, S_BACK, S_GUIDE, S_START, S_L3, S_R3, S_L1, S_R1 = range(11)
    sdl3 = {"a": f"button:{S_EAST}", "b": f"button:{S_SOUTH}", "x": f"button:{S_NORTH}", "y": f"button:{S_WEST}",
            "l": f"button:{S_L1}", "r": f"button:{S_R1}", "minus": f"button:{S_BACK}", "plus": f"button:{S_START}",
            "lstick": f"button:{S_L3}", "rstick": f"button:{S_R3}", "zl": "axis:4", "zr": "axis:5"}
    guid = "guid:030000004c050000e60c000000006800"
    mk = read("eden-sa", "package.mk")
    if not re.search(r'PKG_DEPENDS_TARGET="[^"]*\bSDL3\b', mk):
        failures.append("Eden: package.mk doesn't build against SDL3, the SDL its config is numbered for")
    cfg = section(read("eden-sa", "config", "qt-config.ini"), "Controls")
    launcher = read("eden-sa", "scripts", "start_eden.sh")
    motiond = read("..", "..", "asgard", "sources", "asgard-motiond.py")
    port = re.search(r"^PORT\s*=\s*(\d+)", motiond, re.M)
    for player in (0, 8):
        for button, want in sdl3.items():
            value = cfg[f"player_{player}_button_{button}"]
            if guid not in value:
                failures.append(f"Eden player {player} {button}: {value!r} isn't SDL3's GUID for the pad")
            m = re.search(r",((?:button|axis):\d+)", value)
            expect(f"Eden player {player} {button.upper()}", m and m.group(1), want)
        expect(f"Eden player {player} right stick", re.search(r"axis_x:\d+,axis_y:\d+", cfg[f"player_{player}_rstick"])
               .group(0), "axis_x:2,axis_y:3")
        for side in ("left", "right"):
            motion = cfg.get(f"player_{player}_motion{side}", "")
            if "engine:cemuhookudp" not in motion or not port or f"port:{port.group(1)}" not in motion:
                failures.append(f"Eden player {player} motion{side}: {motion!r} isn't asgard-motiond's DSU server")
    pad = re.search(r'^PAD="([^"]+)"', launcher, re.M)
    if not pad or guid not in pad.group(1):
        failures.append("Eden: start_eden.sh doesn't rebind the handheld to SDL3's GUID")
    for button, want in sdl3.items():
        if not re.search(rf"\b{button}:{re.escape(want)}\b", launcher):
            failures.append(f"Eden: start_eden.sh doesn't set the handheld's {button} to {want}")
    if "player_8_rstick" not in launcher or "axis_x:2,axis_y:3" not in launcher:
        failures.append("Eden: start_eden.sh doesn't set the handheld's right stick to SDL3's axes")


def retroarch_n64():
    """Mupen64Plus-Next (RetroArch's N64 default) reads the N64's A from RetroPad B and its B from RetroPad Y. Its remap
    makes the Thor's A (RetroPad A) act as B and the Thor's B act as Y, so A is A and B is B as printed, and no other
    button also presses them. setsettings.sh seeds it where the user has no remap of their own."""
    B, Y, A, X = 0, 1, 8, 9   # RetroPad ids
    rmp = keys(open(os.path.join(ROOT, "packages", "emulators", "libretro", "retroarch", "sources", "SM8550",
                                 "Mupen64Plus-Next.rmp")).read())
    acts = {pad: int(rmp.get(f"input_player1_btn_{pad}", '"%d"' % own).strip('"'))
            for pad, own in (("a", A), ("b", B), ("x", X), ("y", Y))}
    expect("RetroArch N64: the Thor's A acts as", acts["a"], B)
    expect("RetroArch N64: the Thor's B acts as", acts["b"], Y)
    for pad in ("x", "y"):
        if acts[pad] in (B, Y):
            failures.append(f"RetroArch N64: the Thor's {pad.upper()} also presses the N64's A or B")
    seed = open(os.path.join(ROOT, "packages", "asgardos", "sources", "scripts", "setsettings.sh")).read()
    if not re.search(r'cp "/usr/config/retroarch/Mupen64Plus-Next\.rmp" "/storage/remappings/Mupen64Plus-Next/', seed):
        failures.append("RetroArch N64: setsettings.sh doesn't seed the remap")


def mupen64plus():
    """mupen64plus standalone (SDL2 joystick numbers): the N64's A and B on the Thor's A and B, the C-buttons' extra
    face buttons on neither, and every hotkey a combo with Home (button 10), never with a game button."""
    base = os.path.join("mupen64plus-sa", "mupen64plus-sa-input-sdl", "config", "InputPlumber", "default.ini")
    pad = section(read(base).replace("\r", ""), "Sony Interactive Entertainment DualSense Wireless Controller")
    expect("mupen64plus N64 A", pad["A Button"], f"button({THOR_A})")
    expect("mupen64plus N64 B", pad["B Button"], f"button({THOR_B})")
    for k, v in pad.items():
        if k.startswith("C Button") and re.search(rf"button\(({THOR_A}|{THOR_B})\)", v):
            failures.append(f"mupen64plus: {k} also presses the Thor's A or B")
    cfg = keys(read("mupen64plus-sa", "mupen64plus-sa-core", "config", "SM8550", "mupen64plus.cfg"))
    for k, v in cfg.items():
        if k.startswith("Joy Mapping ") and v.strip('"'):
            buttons = re.findall(r"B(\d+)", v)
            if len(buttons) != 2 or int(buttons[0]) != HOME:
                failures.append(f"mupen64plus: {k} = {v} isn't Home plus a button")


def dolphin_gc():
    """GameCube (Dolphin, SDL gamepad names by position): with no profile set, A is the Thor's A (east). The Wii
    launcher's GameCube pad (its hotkeys) uses the same profile."""
    profile = section(read("dolphin-sa", "config", "controllers", "GamecubeControllerProfiles", "GCPadNew.ini.east.stacked"),
                      "GCPad1")
    for button, side in (("A", "E"), ("B", "S"), ("X", "N"), ("Y", "W")):
        expect(f"Dolphin GC east profile {button}", profile[f"Buttons/{button}"], f"`Button {side}`")
    gc = read("dolphin-sa", "scripts", "start_dolphin_gc.sh")
    default = re.search(r"^\s*else\n\s*cp -r \S*/GCPadNew\.ini\.(\w+)\.", gc, re.M)
    expect("Dolphin GC launcher's default profile", default and default.group(1), "east")
    wii = read("dolphin-sa", "scripts", "start_dolphin_wii.sh")
    if not re.search(r"^\s*cp -r \S*GCPadNew\.ini\.east\.stacked\S* \S*/GCPadNew\.ini", wii, re.M):
        failures.append("Dolphin Wii: the GameCube pad isn't the east profile")


def dolphin_hotkey():
    """Dolphin's hotkey modifier is Home unless hotkey_enable_button is select: Select is a game button (the Wii's -),
    and Home held with another button is the modifier everywhere (MENU-1)."""
    for launcher in ("start_dolphin_gc.sh", "start_dolphin_wii.sh"):
        text = read("dolphin-sa", "scripts", launcher)
        blocks = re.findall(r'if \[ "\$HKEY" (=|!=) "(\w+)" \]; then\n\s*sed -i [^\n]*Hotkey = (\w+)', text)
        if not blocks:
            failures.append(f"Dolphin {launcher}: no hotkey modifier block found")
        for op, value, button in blocks:
            unset_takes_branch = (op == "!=")      # HKEY unset: "" != value holds, "" = value doesn't
            got = button if unset_takes_branch else ("Back" if button == "Guide" else "Guide")
            expect(f"Dolphin {launcher}: the modifier with nothing set", got, "Guide")


def dolphin_wii():
    """The Wii remote's motion: every shipped profile binds the accelerometer and gyroscope to the DSU device the Wii
    launcher sets up, by its name, on asgard-motiond's port (INP-1)."""
    launcher = read("dolphin-sa", "scripts", "start_dolphin_wii.sh")
    entry = re.search(r"Entries = (\w+):127\.0\.0\.1:(\d+);", launcher)
    port = re.search(r"^PORT\s*=\s*(\d+)", read("..", "..", "asgard", "sources", "asgard-motiond.py"), re.M)
    if not entry or not port or entry.group(2) != port.group(1):
        failures.append("Dolphin Wii: the launcher doesn't point Dolphin's DSU client at asgard-motiond")
        return
    classic = section(read("dolphin-sa", "config", "controllers", "WiiControllerProfiles", "classic.ini"), "Wiimote1")
    for button, side in (("A", "E"), ("B", "S"), ("X", "N"), ("Y", "W")):
        expect(f"Dolphin Wii Classic {button}", classic[f"Classic/Buttons/{button}"], f"`Button {side}`")
    # The remote's A and B are lettered too, so they take the Thor's printed A and B; held sideways the remote's 1 sits
    # left of 2, so 1 is B (south) and 2 is A (east), the same order.
    for name, binds in (("vremote", (("A", "E"), ("B", "S"))), ("nunchuck", (("A", "E"), ("B", "S"))),
                        ("hremote", (("1", "S"), ("2", "E")))):
        profile = section(read("dolphin-sa", "config", "controllers", "WiiControllerProfiles", f"{name}.ini"), "Wiimote1")
        for button, side in binds:
            expect(f"Dolphin Wii {name} {button}", profile[f"Buttons/{button}"], f"`Button {side}`")
    default = re.search(r"^  else\n(?:\s*#.*\n)*\s*cp -r \S*/WiiControllerProfiles/(\w+)\.ini \S*/WiimoteNew\.ini", launcher, re.M)
    expect("Dolphin Wii launcher's default profile", default and default.group(1), "vremote")
    for name in ("classic", "hremote", "nunchuck", "vremote"):
        profile = section(read("dolphin-sa", "config", "controllers", "WiiControllerProfiles", f"{name}.ini"), "Wiimote1")
        for group, controls, source in (
                ("IMUAccelerometer", ("Up", "Down", "Left", "Right", "Forward", "Backward"), "Accel"),
                ("IMUGyroscope", ("Pitch Up", "Pitch Down", "Roll Left", "Roll Right", "Yaw Left", "Yaw Right"), "Gyro")):
            for control in controls:
                expect(f"Dolphin Wii {name} {group}/{control}", profile.get(f"{group}/{control}"),
                       f"`DSUClient/0/{entry.group(1)}:{source} {control}`")


def home_alone():
    """Home tapped alone opens Asgard's in-game menu (MENU-1), so no emulator binds it alone as well: the tap would
    press the game's own HOME, PS or coin button too. Dolphin's take Home+Select; Azahar and RPCS3 can't bind a
    combo, so theirs are unbound."""
    for folder, kind in (("WiiControllerProfiles", "*.ini"), ("GamecubeControllerProfiles", "GCPadNew.ini.*")):
        for path in glob.glob(os.path.join(SA, "dolphin-sa", "config", "controllers", folder, kind)):
            for k, v in keys(open(path).read()).items():
                if v == "`Guide`":
                    failures.append(f"Dolphin {os.path.basename(path)}: {k} is Home alone")
    for k, v in keys(read("azahar-sa", "config", "InputPlumber", "qt-config.ini")).items():
        if re.search(rf'(^|[",])button:{HOME}[,"]', v):
            failures.append(f"Azahar: {k} is Home alone")
    rpcs3 = read("rpcs3-sa", "config", "InputPlumber", "global", "Default.yml")
    if re.search(r"^\s*[^:#]+:\s*Guide\s*$", rpcs3, re.M):
        failures.append("RPCS3: a PS3 button is Home alone")


def drastic():
    """DraStic numbers joystick buttons 1024 + n. The d-pad is a hat, which reaches it as keys from gptokeyb."""
    cfg = keys(read("drastic-sa", "config", "SM8550", "drastic.cfg"))
    b = lambda name: cfg[f"controls_b[CONTROL_INDEX_{name}]"]
    for name, button in (("A", THOR_A), ("B", THOR_B), ("X", THOR_X), ("Y", THOR_Y), ("L", L1), ("R", R1),
                         ("SELECT", SELECT), ("START", START), ("TOUCH_CURSOR_PRESS", R3)):
        expect(f"DraStic {name}", b(name), str(1024 + button))
    for k, v in cfg.items():
        if v == str(1024 + HOME):
            failures.append(f"DraStic: {k} is bound to Home alone")
        if v.isdigit() and 1024 + 13 <= int(v) < 1024 + 64:
            failures.append(f"DraStic: {k} = {v} is a button the virtual DualSense doesn't have")
    gptk = keys(read("drastic-sa", "config", "drastic.gptk"))
    for direction in ("UP", "DOWN", "LEFT", "RIGHT"):
        key = gptk[direction.lower()]
        if len(key) != 1:
            failures.append(f"DraStic: gptokeyb sends no key for the d-pad's {direction.lower()}")
            continue
        for prefix in ("", "UI_"):
            expect(f"DraStic controls_a {prefix}{direction}", cfg[f"controls_a[CONTROL_INDEX_{prefix}{direction}]"],
                   str(ord(key)))


def main():
    for check in (drastic, duckstation, armsx2, aethersx2, flycast, eden, retroarch_n64, mupen64plus, dolphin_gc, dolphin_hotkey, dolphin_wii, home_alone):
        try:
            check()
        except (KeyError, OSError) as e:
            failures.append(f"{check.__name__}: missing {e}")
    if failures:
        sys.exit("FAIL:\n  " + "\n  ".join(failures))
    print("OK")


if __name__ == "__main__":
    main()
