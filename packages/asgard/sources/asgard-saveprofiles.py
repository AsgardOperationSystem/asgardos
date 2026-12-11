#!/usr/bin/env python3
"""A game's save profiles (SAVE-1): 10 per game, chosen and renamed in Asgard Home (Select on a game > Save profiles).

  asgard-saveprofiles.py list <system> <rom path> <emulator> <core>     JSON: {"available", "reason", "active",
                                                                         "running", "profiles": [{"n", "name", "saves"}]}
  asgard-saveprofiles.py use <system> <rom path> <emulator> <core> <n>     the profile the next launch plays (JSON as list)
  asgard-saveprofiles.py rename <system> <rom path> <emulator> <core> <n> <name>   "" puts back "Profile <n>"
  asgard-saveprofiles.py apply <system> <rom path> <emulator> <core> <pid>   runemu.sh, before the launch
  asgard-saveprofiles.py restore <system> <rom path>                         runemu.sh, after the game exits
  asgard-saveprofiles.py recover                                             finish a swap whose launcher is gone

Profile 1 is the game's saves where they always were: the emulators' own places, untouched while it's chosen, so the
saves from before profiles existed are profile 1 with nothing to convert. Profiles 2-10 live in
STORE/<system>/<rom file>/<n>/, each file or folder at its absolute path under it, listed in that folder's manifest.json.

A launch on profile n (not 1) swaps for as long as the game runs: profile 1's saves are moved into STORE/.../1/ (parked),
profile n's are moved into the emulator's places, and when the game exits the emulator's (now profile n's) are moved
back to n/ and profile 1's back into place. A move is a rename on one filesystem, else a copy that's complete before the
original goes. Every step is in the game's journal.json first, and repeating a step is harmless, so a swap cut short (a
crash, the battery) is finished by `recover` at the next list or launch, once the launcher that started it is gone.

What a game's saves are depends on its emulator: battery saves and save states named after the ROM file (RetroArch and
most standalone emulators), a folder named after the game's title ID inside a shared save tree (Azahar, Eden, Eden Duo,
Lichii, PPSSPP, Dolphin's Wii NAND), or, for an emulator that keeps every game together (PS2 and GameCube memory cards,
Dreamcast VMUs, Saturn backup memory, the Xbox disk, Vita, PS3 and Wii U save folders...), the whole card, disk or
folder: only the game that plays writes to it, and the other games' saves wait in profile 1. A PC app's (.desktop) are
the paths its X-Asgard-Saves= names, else what its launcher is known to use (Peanuts Native, Banana Native, Pocket
Native, Hookshot, proton-nosteam.sh's prefix). Tools, Steam's own games (Steam Cloud), saves inside disk images and
emulators Asgard doesn't know have none: list says why.
"""
import fcntl
import glob
import importlib.util
import json
import os
import re
import shlex
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STORAGE = os.environ.get("ASGARD_SAVEPROFILES_STORAGE", "/storage")
STORE = os.environ.get("ASGARD_SAVEPROFILES_STORE", STORAGE + "/.config/asgard/save-profiles")
COUNT = 10

# Battery saves named after the ROM file (beside it, or in the system's ROM folder where DraStic and melonDS keep them):
# RetroArch's .srm/.rtc, GBA DS's .srm, melonDS's and SkyEmu's .sav, DraStic's .dsv, mupen64plus cores' and others' own
# extensions; Mednafen's <rom>.<md5>.<ext>.
SAVE_LEAF = r"(\.(srm|rtc|sav|dsv|eep|sra|fla|mpk|ldci)|\.[0-9a-f]{32}\.(sav|eep|bkr|bcr))"
# Save states in /storage/roms/savestates/<system>: RetroArch's .state, .stateN, .state.auto and their .png, melonDS's
# .mlN, DraStic's _N.dss, Mednafen's <md5>.mcN.
STATE_LEAF = r"(\.state(\d+|\.auto)?|\.ml\d+|_\d+\.dss|\.[0-9a-f]{32}\.mc[0-9a-z])(\.png)?"
PER_ROM = {"retroarch", "mednafen", "drastic", "melonds", "dsperate", "gba-ds", "skyemu", "nanoboyadvance", "ares"}
# The rest keep every game's saves together: one memory card, disk or folder. For those a profile is all of it: while
# one game plays, only that game writes there, so the other games' saves wait in profile 1's parked copy and come back
# untouched. A new profile starts without it, and each of these emulators makes a blank card or disk when it finds none
# (xemu unzips its blank disk).
NOTHING = "These games keep their saves inside their disk images, so there's nothing for a profile to hold"
WHY_NOT = {
    "hatarisa": NOTHING, "amiberry": NOTHING, "vicesa": NOTHING,
    "portmaster": "Each port keeps its saves its own way inside its folder, which Asgard can't tell apart yet",
    "wine": "Windows games keep their saves in their Wine prefix, which Asgard can't tell apart yet",
    "heroic": "Heroic's games keep their saves in their Wine prefix, which Asgard can't tell apart yet",
    "moonlight": "A streamed game keeps its saves on the PC", "mplayer": "Videos have no saves",
    "hypseus-singe": "Laserdisc games have no saves", "hypseus": "Laserdisc games have no saves",
    "bigpemu": "BigPEmu keeps its saves with its settings, which Asgard can't tell apart yet",
    "touchhle": "touchHLE keeps its saves with its settings, which Asgard can't tell apart yet",
}


def cheats():
    """asgard-cheats.py, for the title IDs it already reads from ROMs."""
    spec = importlib.util.spec_from_file_location("asgard_cheats", os.path.join(HERE, "asgard-cheats.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def container(system, rom, emulator, core):
    """The shared card, disk or folder of an emulator that keeps every game's saves together, by (parent, leaf, kind)."""
    S, st = STORAGE, f"{STORAGE}/roms/savestates"
    e = glob.escape
    if emulator in ("aethersx2", "armsx2", "pcsx2"):
        return [(e(f"{S}/roms/ps2"), r"^Mcd00[12]\.ps2$", "any"), (e(f"{st}/ps2"), r"\.p2s$", "file")]
    if emulator == "dolphin":     # GameCube: raw cards, GCI folders
        return [(e(f"{S}/roms/bios/GC"), r"^MemoryCard[AB]\..*\.raw$", "file"), (e(f"{S}/roms/bios/GC") + "/*",
                r"\.gci$", "file"), (e(f"{st}/gamecube"), r"\.s\d\d$", "file")]
    if emulator == "flycast" or emulator == "retroarch" and core.startswith("flycast"):
        return [(e(f"{S}/roms/bios/dc"), r"^vmu_save_[A-D][1-4]\.bin$", "file")]
    if emulator == "yabasanshiro":
        return [(e(f"{S}/roms/bios/yabasanshiro"), r"^backup\.bin$", "file"),
                (e(f"{st}/saturn/yabasanshiro"), r".", "file")]
    if emulator == "xemu":
        return [(e(f"{S}/roms/bios/xemu/hdd"), r"^xbox_hdd\.qcow2$", "file")]
    if emulator == "duckstation":       # cards named by DuckStation's own titles, states by serial
        return [(e(f"{S}/roms/psx"), r"\.mcd$", "file"), (e(f"{st}/psx"), r"^[A-Z]+-[0-9A-Z]+_(\d+|resume)\.sav$", "file")]
    if emulator in ("mupen64plus", "daedalusx64"):     # saves named by the ROM header's name, all in roms/n64
        return [(e(f"{S}/roms/n64"), r"\.(eep|sra|fla|mpk|st\d)$", "file"), (e(f"{st}/n64/daedalus"), r".", "file")]
    if emulator == "gopher64":
        return [(e(f"{S}/.local/share/gopher64/saves"), r".", "any")]
    if emulator == "vita3k":
        return [(e(f"{S}/roms/psvita/vita3k/ux0/user/00/savedata"), r".", "dir")]
    if emulator == "rpcs3":
        return [(e(f"{S}/roms/bios/rpcs3/dev_hdd0/home/00000001/savedata"), r".", "dir")]
    if emulator == "cemu":
        return [(e(f"{S}/roms/bios/cemu/mlc01/usr/save/00050000"), r".", "dir")]
    if emulator in ("scummvm", "scummvm-sa"):
        return [(e(f"{S}/.local/share/scummvm/saves"), r".", "file")]
    if emulator in ("gzdoom", "lzdoom"):
        return [(e(f"{S}/roms/gzdoom"), r"\.zds$", "file")]
    if emulator in ("azahar", "azahar-rf", "eden", "eden-duo", "lichii"):    # a title ID not read: every title's
        if emulator.startswith("azahar"):
            return [(e(f"{S}/roms/3ds/azahar/sdmc/Nintendo 3DS") + "/*/*/title/00040000", r".", "dir")]
        data = f"{S}/.local/share/" + ("lichii" if emulator == "lichii" else "eden")
        return [(e(data + "/nand/user/save/0000000000000000") + "/*", r".", "dir")]
    if emulator == "ppsspp" or emulator == "retroarch" and core.startswith("ppsspp"):
        return [(e(f"{S}/roms/psp/PSP/SAVEDATA"), r".", "psp"), (e(f"{S}/roms/psp"), r".", "psp"),
                (e(f"{st}/psp/ppsspp-sa"), r"\.(ppst|jpg)$", "file")]
    return None


def desktop(path):
    """A .desktop entry's keys (the first of each)."""
    keys = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                k, sep, v = line.partition("=")
                if sep and k.strip() not in keys:
                    keys[k.strip()] = v.strip()
    except OSError:
        pass
    return keys


def app_spec(rom):
    """A PC app's (.desktop) saves: X-Asgard-Saves, else the ports Asgard knows by their launcher."""
    keys = desktop(rom)
    try:
        args = shlex.split(keys.get("Exec", ""))
    except ValueError:
        args = []
    if not args:
        return None, "This entry has no command"
    if args[0] == "steam":
        return None, "Steam keeps this game's saves itself, with Steam Cloud"
    script = next((a for a in args if a.endswith(".sh")), args[0])
    home = os.path.dirname(script)
    after = args[args.index(script) + 1:] if script in args else []
    own = keys.get("X-Asgard-Saves", "")
    if own:     # paths (globs) separated by ";", relative to the launcher's folder: each match is a save file or folder
        return [(os.path.join(home, p.strip()), script, "path") for p in own.split(";") if p.strip()], None
    name = os.path.basename(script)
    tid = after[0] if after and re.fullmatch(r"[0-9A-Fa-f]{16}", after[0]) else None
    if name in ("peanuts.sh", "banana.sh") and tid:     # data/save/<title ID>, and its .work twin
        return [(glob.escape(home + "/data/save"), "^(?i:" + tid + r")(\.work)?$", "dir")], None
    if name == "pocket-native.sh" and tid:
        return [(glob.escape(f"{home}/pocket-native/games/{tid}/data"), r"^user$", "dir")], None
    if name == "hookshot.sh":
        return [(glob.escape(home + "/user"), r"^save$", "dir")], None
    if name == "proton-nosteam.sh" and after and after[0].isdigit():
        # the Windows user's folders in the game's own Proton prefix, but not Wine's own (Microsoft, Temp)
        users = [f"{STORAGE}/{r}/steam/steamapps/compatdata/{after[0]}/pfx/drive_c/users/steamuser"
                 for r in ("roms", "games-internal/roms", "games-external/roms")]
        return [(glob.escape(u) + "/" + sub, r"^(?!(Microsoft|Temp)$)", "any") for u in users
                for sub in ("AppData/Local", "AppData/LocalLow", "AppData/Roaming", "Documents", "Saved Games")], None
    return None, "Asgard doesn't know where this app keeps its saves: add X-Asgard-Saves= to its .desktop entry"


def saves_spec(system, rom, emulator, core):
    """([(parent glob, leaf regex, kind)], why not): where this game's saves are. kind: "file", "dir", "any" (either),
    "psp" (a folder holding PARAM.SFO), "path" (the parent is itself a glob of saves; no leaf)."""
    core = core or ""
    if system == "music":
        return None, "Tools have no saves"
    if rom.endswith(".desktop"):
        return app_spec(rom)
    if emulator in WHY_NOT:
        return None, WHY_NOT[emulator]
    base = re.escape(os.path.splitext(os.path.basename(rom))[0])
    folders = sorted({os.path.dirname(rom), f"{STORAGE}/roms/{system}"})
    states = f"{STORAGE}/roms/savestates/{system}"
    per_rom = [(glob.escape(d), "^" + base + SAVE_LEAF + "$", "file") for d in folders]
    per_rom.append((glob.escape(states), "^" + base + STATE_LEAF + "$", "file"))
    if emulator == "retroarch" and core.startswith("ppsspp") or emulator == "ppsspp":
        disc = cheats().disc_id_psp(rom)
        if not disc:            # a .chd: every game's save folders
            return per_rom + container(system, rom, emulator, core), None
        disc = re.escape(disc.replace("-", ""))
        return per_rom + [(glob.escape(f"{STORAGE}/roms/psp/PSP/SAVEDATA"), f"^{disc}[A-Z0-9_]*$", "psp"),
                          (glob.escape(f"{STORAGE}/roms/psp"), f"^{disc}[A-Z0-9_]*$", "psp"),
                          (glob.escape(f"{states}/ppsspp-sa"), f"^{disc}_\\d+\\.(ppst|jpg)$", "file")], None
    if emulator == "retroarch" and core.startswith("mame"):    # <rom folder>/<core>/{nvram,hi}/<rom name>...
        sets = glob.escape(os.path.dirname(rom)) + "/" + glob.escape(core.replace("_", "-")) + "*/"
        return per_rom + [(sets + "nvram", "^" + base + r"(\.\w+)?$", "any"),
                          (sets + "hi", "^" + base + r"\.hi$", "file")], None
    if emulator == "retroarch" and core.startswith("flycast"):
        return per_rom + container(system, rom, emulator, core), None
    if emulator == "retroarch" and core.startswith("dolphin"):
        return None, "RetroArch's Dolphin core keeps saves in its own folder, which Asgard doesn't know yet: use Dolphin"
    if emulator in PER_ROM:
        return per_rom, None
    if emulator == "supermodel":
        cfg = glob.escape(f"{STORAGE}/.config/supermodel")
        return [(cfg + "/NVRAM", "^" + base + r"\.nv$", "file"), (cfg + "/Saves", "^" + base + r"\.st\d$", "file")], None
    if emulator.lower() == "openbor":
        return [(glob.escape(f"{STORAGE}/openbor/Saves"), "^" + base + r"\.", "file")], None
    if emulator in ("azahar", "azahar-rf"):     # Azahar RF plays from Azahar's sdmc and states
        tid = cheats().title_id_3ds(rom)
        if not tid:
            return container(system, rom, emulator, core), None
        sd = glob.escape(f"{STORAGE}/roms/3ds/azahar/sdmc/Nintendo 3DS")
        return [(sd + "/*/*/title/00040000", "^(?i:" + tid[8:] + ")$", "dir"),
                (glob.escape(states), "^(?i:" + tid + ")\\.", "file")], None
    if emulator in ("eden", "eden-duo", "lichii"):
        tid = cheats().title_id_switch(rom)
        if not tid:
            return container(system, rom, emulator, core), None
        data = f"{STORAGE}/.local/share/" + ("lichii" if emulator == "lichii" else "eden")
        return [(glob.escape(data + "/nand/user/save/0000000000000000") + "/*", "^(?i:" + tid + ")$", "dir")], None
    if emulator == "dolphin" and system == "wii":
        gid = cheats().game_id_dolphin(rom)
        nand = glob.escape(f"{STORAGE}/.config/dolphin-emu/Wii/title/00010000")
        if not gid:
            return [(nand, r".", "dir"), (glob.escape(f"{STORAGE}/roms/savestates/wii"), r"\.s\d\d$", "file")], None
        return [(nand, "^" + gid[:4].encode().hex() + "$", "dir"),
                (glob.escape(f"{STORAGE}/roms/savestates/wii"), "^" + gid + "\\.s\\d\\d$", "file")], None
    spec = container(system, rom, emulator, core)
    if spec:
        return spec, None
    return None, f"Asgard doesn't know where {emulator or 'this emulator'} keeps its saves yet"


def live_saves(spec):
    """The saves in the emulators' places now, by spec."""
    out = []
    for parent, leaf, kind in spec:
        if kind == "path":
            out += [os.path.normpath(p) for p in sorted(glob.glob(parent)) if safe_path(p, leaf)]
            continue
        for d in sorted(glob.glob(parent)):
            try:
                names = sorted(os.listdir(d))
            except OSError:
                continue
            for name in names:
                p = os.path.join(d, name)
                if not re.search(leaf, name):
                    continue
                if kind == "file" and os.path.isfile(p) and not os.path.islink(p):
                    out.append(p)
                # a folder only when it's a save: a PSP one has its PARAM.SFO (a ROM folder never matches)
                elif kind == "dir" and os.path.isdir(p) and not os.path.islink(p):
                    out.append(p)
                elif kind == "any" and (os.path.isfile(p) or os.path.isdir(p)) and not os.path.islink(p):
                    out.append(p)
                elif kind == "psp" and os.path.isfile(os.path.join(p, "PARAM.SFO")) and not os.path.islink(p):
                    out.append(p)
    return sorted(set(out))


def safe_path(p, launcher):
    """A path an X-Asgard-Saves line may move: a real file or folder at least three levels into /storage, never the
    store, the app's launcher or a folder holding it, a ROM folder itself or anything above one."""
    p = os.path.normpath(p)
    if (os.path.normpath(launcher) + os.sep).startswith(p + os.sep):
        return False
    rel = os.path.relpath(p, STORAGE)
    if os.path.islink(p) or not os.path.exists(p) or rel.startswith("..") or rel.count(os.sep) < 2:
        return False
    if (p + os.sep).startswith(os.path.normpath(STORE) + os.sep) or os.path.normpath(STORE).startswith(p + os.sep):
        return False
    return os.path.basename(os.path.dirname(p)) != "roms" and os.path.basename(p) != "roms"


# ---- the store

def game_dir(system, rom):
    return os.path.join(STORE, system, os.path.basename(rom))


def read_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w") as f:
        json.dump(value, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(path + ".new", path)


def stored(gdir, n, path):
    return os.path.join(gdir, str(n), path.lstrip("/"))


def manifest(gdir, n):
    return read_json(os.path.join(gdir, str(n), "manifest.json"), [])


def set_manifest(gdir, n, paths):
    write_json(os.path.join(gdir, str(n), "manifest.json"), sorted(set(paths)))


def remove(path):
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.remove(path)


def fsync_tree(path):
    for root, _, files in os.walk(path) if os.path.isdir(path) else [(os.path.dirname(path), [], [os.path.basename(path)])]:
        for name in files:
            with open(os.path.join(root, name), "rb") as f:
                os.fsync(f.fileno())


def move(src, dst):
    """src replaces dst. A rename, else a complete copy before the original goes. While src exists it's the one that
    counts, so a dst left by a move cut short is replaced."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    remove(dst)
    try:
        os.rename(src, dst)
        return
    except OSError as e:
        if e.errno != 18:     # EXDEV: another filesystem (ROMs on the SD card)
            raise
    part = dst + ".asgard-part"
    remove(part)
    if os.path.isdir(src):
        shutil.copytree(src, part, symlinks=True)
    else:
        shutil.copy2(src, part)
    fsync_tree(part)
    os.rename(part, dst)
    remove(src)


def store_out(gdir, n, paths):
    """Saves from the emulators' places into profile n, listed first so a cut-short move is found again."""
    set_manifest(gdir, n, manifest(gdir, n) + paths)
    for p in paths:
        move(p, stored(gdir, n, p))


def store_in(gdir, n):
    """Profile n's saves into the emulators' places."""
    for p in manifest(gdir, n):
        if os.path.lexists(stored(gdir, n, p)):
            move(stored(gdir, n, p), p)
    set_manifest(gdir, n, [])


# ---- the swap: park (1 out), load (n in), play, save (n out), unpark (1 in)

def journal_path(gdir):
    return os.path.join(gdir, "journal.json")


def forward(gdir, j):
    """From wherever the swap stopped up to the game playing."""
    if j["phase"] == "park":
        store_out(gdir, 1, live_saves(j["spec"]))
        j["phase"] = "load"
        write_json(journal_path(gdir), j)
        os.sync()
    if j["phase"] == "load":
        store_in(gdir, j["profile"])
        j["phase"] = "play"
        write_json(journal_path(gdir), j)
        os.sync()


def finish(gdir, j):
    """From the game's end (or wherever the way back stopped) to profile 1 in place again."""
    if j["phase"] in ("park", "load"):
        forward(gdir, j)
    if j["phase"] == "play":
        j["phase"] = "save"
        write_json(journal_path(gdir), j)
    if j["phase"] == "save":
        store_out(gdir, j["profile"], live_saves(j["spec"]))
        j["phase"] = "unpark"
        write_json(journal_path(gdir), j)
        os.sync()
    if j["phase"] == "unpark":
        store_in(gdir, 1)
        os.remove(journal_path(gdir))
        os.sync()


def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id") as f:
            return f.read().strip()
    except OSError:
        return ""


def launcher_alive(j):
    return j.get("boot") == boot_id() and os.path.exists(f"/proc/{j.get('pid')}")


def recover():
    for path in glob.glob(os.path.join(glob.escape(STORE), "*", "*", "journal.json")):
        j = read_json(path, None)
        if j and not launcher_alive(j):
            finish(os.path.dirname(path), j)


class Lock:
    """One change to the store at a time (a launch and Home's page can both recover)."""
    def __enter__(self):
        os.makedirs(STORE, exist_ok=True)
        self.f = open(os.path.join(STORE, ".lock"), "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)

    def __exit__(self, *a):
        self.f.close()


# ---- profiles

def settings(gdir):
    s = read_json(os.path.join(gdir, "profiles.json"), {})
    active = s.get("active", 1)
    return {"active": active if isinstance(active, int) and 1 <= active <= COUNT else 1,
            "names": s.get("names", {}) if isinstance(s.get("names"), dict) else {}}


def listing(system, rom, emulator, core):
    spec, why = saves_spec(system, rom, emulator, core)
    gdir = game_dir(system, rom)
    s = settings(gdir)
    j = read_json(journal_path(gdir), None)
    running = j["profile"] if j else None
    here = bool(spec) and bool(live_saves(spec))     # the saves in place: profile 1's, or the running profile's
    profiles = []
    for n in range(1, COUNT + 1):
        if n == (running or 1):
            saves = here
        else:
            saves = bool(manifest(gdir, n))
        profiles.append({"n": n, "name": s["names"].get(str(n)) or f"Profile {n}", "saves": saves})
    return {"available": bool(spec), "reason": why or "", "active": s["active"], "running": running,
            "profiles": profiles}


def main(argv):
    cmds = {"list": 5, "use": 6, "rename": 7, "apply": 6, "restore": 3, "recover": 1}
    if not argv or argv[0] not in cmds or len(argv) < cmds[argv[0]]:
        sys.exit(__doc__)
    cmd = argv[0]
    with Lock():
        if cmd == "recover":
            recover()
            return
        system, rom = argv[1], argv[2]
        gdir = game_dir(system, rom)
        if cmd == "restore":
            j = read_json(journal_path(gdir), None)
            if j:
                finish(gdir, j)
            return
        emulator, core = argv[3], argv[4]
        if cmd == "apply":
            recover()
            n = settings(gdir)["active"]
            spec, _ = saves_spec(system, rom, emulator, core)
            if n == 1 or not spec or os.path.exists(journal_path(gdir)):
                return
            j = {"system": system, "rom": rom, "profile": n, "spec": spec, "pid": int(argv[5]), "boot": boot_id(),
                 "phase": "park"}
            write_json(journal_path(gdir), j)
            forward(gdir, j)
            return
        recover()
        if cmd in ("use", "rename"):
            n = int(argv[5])
            if not 1 <= n <= COUNT:
                sys.exit(f"profile {n}: 1 to {COUNT}")
            s = settings(gdir)
            if cmd == "use":
                s["active"] = n
            else:
                name = " ".join(argv[6].split())[:40]
                if name and name != f"Profile {n}":
                    s["names"][str(n)] = name
                else:
                    s["names"].pop(str(n), None)
            write_json(os.path.join(gdir, "profiles.json"), s)
        print(json.dumps(listing(system, rom, emulator, core)))


if __name__ == "__main__":
    main(sys.argv[1:])
