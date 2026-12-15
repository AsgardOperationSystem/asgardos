#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Asgard OS
"""What fills the internal storage or the SD card, for Settings > Hardware > Storage (SET-5), and deleting from it.

  asgard-storage.py scan <internal|sd>        JSON: the last measure (cached: true) or, with none, a new one
  asgard-storage.py refresh <internal|sd>     JSON: measured again, reading only the folders that changed
  asgard-storage.py refresh all               both volumes, no output (asgard-storage.timer, every 30 min)
  asgard-storage.py delete <internal|sd> <games|pc|music|media|backups|android|other> <path>
                                              JSON: {"freed": bytes} or {"error": why}

The volumes: internal is /storage, the SD card is /storage/games-external when a card is mounted there. Each has its own
ROMs folder (games-internal/roms or the card's roms: /storage/roms is one of them bound, or both as an overlay). One walk
of the volume reads it; a folder is known by its identity (device and inode), not its name, so a file counts once, on the
volume that holds it, however it's reached (/storage/roms bound again, exFAT's ROMs and roms being one folder).

The categories, each item with its size on disk (blocks), so they add up to df's used:
- games: what Home lists, by each system's extensions in es_systems.cfg (Home's own rules: Switch updates and DLC, 3DS
  DLC .cia and the music system's playlists aren't games), in the system's folder and one level of subfolders. A game in
  a subfolder of its own is that whole folder. A game file at the top of the system's folder brings its companions: the
  files its .cue, .gdi or .m3u names (an .m3u's discs aren't games of their own then, nor a folder of nothing but its
  discs), the files with the same name and another extension (X.sbi beside X.cue), and on Switch the updates and DLC of
  its title ID. Saves beside a game (.srm, .sav, .state...) stay out of it: they're System.
  A game also takes its add-ons, wherever they are outside the ROM folders: an HD texture pack's or a mod's folder, found
  by the game ID it's filed under (as Azahar's, Eden's and Dolphin's load folders want it) matching the ID the game's
  file carries (a 3DS cartridge's title ID, a GameCube or Wii disc's game ID, a Switch [title ID]); the folder taken is
  the highest one (never a top-level one) whose tree holds no other game's ID, so HD Repack/<game>/ with its readme and
  other resolutions is the game's and HD Repack/ isn't. A port (a .sh game) takes its data: the folder holding the
  folders its script names (ROCKNIX's /storage/games/<port>).
  Game files outside the ROM folders, of an extension no other kind of file uses (.nsp, .3ds, .rvz, .nup... not .iso,
  .bin or .zip), are games too, "outside the ROM folders": Home doesn't list them.
- pc: the folders the PC system's apps (.desktop entries) start from: an app's folder is the deepest folder its Exec
  line names that holds no other app's folder (PC Games/proton-nosteam.sh "Undertale/UNDERTALE.exe" is
  PC Games/Undertale). The other folders beside an app's (PC Games/<a game no .desktop starts>) are PC games too. The
  Steam client in the ROMs folder's steam/ is one item, each game in its steamapps/common one more.
- music: every file under the ROMs folder's music/ (Asgard Music's folder), and elsewhere every folder that's mostly
  (SHARE) audio files and every audio file.
- media: scraped art and videos: ES-DE's downloaded_media (one item a system), a system folder's media, images, videos
  and manuals folders and its gamelist.xml, the ROMs folder's bezels, RetroArch's thumbnails.
- bios: the ROMs folder's bios/, each file (listed, not deletable here: emulators need them).
- backups: what's named a backup (backup, backups, .bak, .old), each kept whole.
- android: what only Android runs: folders mostly of .apk and .obb, those files, and the card's Android/ folder.
- other: what's left, as the largest folders that hold nothing of the above (a whole folder is one item) and the files
  beside them. Listed largest first, at most OTHER_LIMIT of them, with the count.
- system: the rest of the used space: the volume's hidden top-level folders (settings, emulator and app data), RetroArch's
  and ES-DE's own folders on the internal storage (cores, shaders, themes...), emulator data inside a system's folder
  (nand, sdmc, azahar...), saves beside games and in a top-level saves/, and the file system's own. Never walked, never
  listed.

The measure is cached in CACHE, one file a volume with each folder's mtime, size and contents. A refresh stats every
folder but reads again only those whose mtime moved; the folders whose files are listed by name (the top two levels,
the ROMs folder's top three, music) are always read again, so a file that grew in place there shows. Once a day (FULL_EVERY)
everything is read again. The SD card's cache is the card's: another card is measured anew.

Deleting takes an item only as a fresh measure lists it in that category (and the game's companions with it): nothing
else on the volume can be named."""
import fcntl
import json
import os
import re
import shlex
import shutil
import sys
import time
import xml.etree.ElementTree as ET

ROOT = os.environ.get("ASGARD_ROOT", "")
ES_SYSTEMS = ROOT + "/usr/config/emulationstation/es_systems.cfg"
STORAGE = ROOT + "/storage"
SD = ROOT + "/storage/games-external"
ROMS = "/storage/roms"     # the systems' paths in es_systems.cfg start here
CACHE = ROOT + "/storage/.cache/asgard-storage"
VERSION = 3
OTHER_LIMIT = 200
FULL_EVERY = 24 * 3600
HIDDEN = ("music", "steam")   # Tools and PC (apps, not games); music is its own category
DELETABLE = ("games", "pc", "music", "media", "backups", "android", "other")
KINDS = ("games", "pc", "music", "media", "bios", "backups", "android", "other")
# On the internal storage: RetroArch's folders (/tmp/cores... overlay these) and ES-DE's own. System.
SYSTEM_DIRS = {"cores", "shaders", "overlays", "assets", "database", "joypads", "remappings", "playlists", "lost+found",
               "ES-DE/themes", "ES-DE/gamelists", "ES-DE/settings", "ES-DE/logs", "ES-DE/collections",
               "ES-DE/controllers", "ES-DE/custom_systems", "ES-DE/scripts", "ES-DE/screensavers"}
# Inside a system's folder: an emulator's own data (Azahar's, Eden's NAND and SD...). System.
DATA_DIRS = {"nand", "sdmc", "azahar", "citra", "user", "saves", "save", "states", "savestates", "memcards", "cheats",
             "shadercache", "cache", "load", "dump"}
MEDIA_DIRS = {"media", "images", "videos", "manuals", "downloaded_images", "downloaded_videos", "boxart", "snap", "snaps",
              "screenshots", "titles", "marquees", "wheel", "covers", "thumbnails", "fanart"}
SAVE = re.compile(r"\.(srm|sav|rtc|eep|fla|sra|mpk|mcr|mcd|dsv|ps2|auto|state\d*|ss\d)$", re.I)   # .ps2: a memory card
SWITCH_EXTRA = re.compile(r"\[[0-9a-f]{13}(?!000\])[0-9a-f]{3}\]|\[dlc", re.I)   # Home's: updates and DLC
TITLE_ID = re.compile(r"\[([0-9a-f]{16})\]", re.I)
CTR_EXTRA = re.compile(r"\b(DLC|Update)\b", re.I)
# What a folder's files are, by extension, summed in each folder of the tree: audio (Music), Android's (apps and their
# data) and game files no other system shares (.iso, .bin, .zip are anything's), found outside the ROM folders.
AUDIO = {".mp3", ".flac", ".ogg", ".opus", ".m4a", ".aac", ".wav", ".wma", ".ape", ".wv", ".mka"}
ANDROID = {".apk", ".apks", ".xapk", ".obb"}
GAME_EXTS = {".nsp", ".xci", ".nup", ".3ds", ".cci", ".cia", ".3dsx", ".nds", ".gba", ".gbc", ".gb", ".sfc", ".smc",
             ".n64", ".z64", ".v64", ".nes", ".fds", ".gcm", ".rvz", ".wia", ".wbfs", ".wua", ".wux", ".rpx", ".chd", ".cso",
             ".pbp", ".gdi", ".cdi", ".gen", ".sms", ".gg", ".pce", ".ngp", ".ngc", ".ws", ".wsc", ".lnx"}   # not .md: Markdown
GAME_EXT_NAMES = {".nup": "Nintendo Switch 2"}   # not in any system's extensions
CLASSES = (("a", AUDIO), ("k", ANDROID), ("g", GAME_EXTS))
SHARE = 0.75      # a folder is Music (Android's) when this much of it is audio (Android's)
BACKUP = re.compile(r"(^|[^a-z])(backups?|bak)([^a-z]|$)|\.(bak|old)$", re.I)
GAME_ID = re.compile(r"^([0-9a-f]{16}|[A-Z0-9]{6})$", re.I)   # a 3DS/Switch title ID, a GameCube/Wii game ID
NAMES_DEPTH = 2   # folders this deep under the volume (and under its ROMs folder) keep their files by name


def now():
    return time.time()


def ext(name):
    return os.path.splitext(name)[1].lower()


def volume(name):
    """(top, roms folder) for internal or sd, or None (no card)."""
    if name == "internal":
        roms = f"{STORAGE}/games-internal/roms"
        return STORAGE, roms if os.path.isdir(roms) else STORAGE + "/roms"
    if name == "sd" and (os.path.ismount(SD) or os.environ.get("ASGARD_STORAGE_SD_MOUNTED") == "1"):   # the test's card
        return SD, SD + "/roms"
    return None


def ident(path, follow=True):
    try:
        st = os.stat(path) if follow else os.lstat(path)
    except OSError:
        return None
    return st.st_dev, st.st_ino


def systems():
    """[(name, folder name under roms, full name, {extensions})], as Home reads es_systems.cfg; the PC system's path; and
    {name: full name} of every system."""
    out, pc, full = [], None, {}
    try:
        tree = ET.parse(ES_SYSTEMS)
    except (OSError, ET.ParseError):
        return out, pc, full
    for s in tree.getroot().iter("system"):
        name, path = (s.findtext("name") or "").strip(), (s.findtext("path") or "").strip().rstrip("/")
        full[name] = {"steam": "PC", "music": "Tools"}.get(name, (s.findtext("fullname") or name).strip())   # Home's names
        if name == "steam":
            pc = path
        if not name or name in HIDDEN or not path.startswith(ROMS + "/"):
            continue
        sub = path[len(ROMS) + 1:]
        if not sub or "/" in sub:
            continue
        exts = {e.lower() for e in (s.findtext("extension") or "").split() if e.startswith(".")}
        out.append((name, sub, full[name], exts))
    return out, pc, full


def listed(system, fname, exts):
    """Whether Home lists this file as a game (backend.cpp's scan)."""
    e = ext(fname)
    if e not in exts or fname.startswith("."):
        return False
    if system in ("switch", "switch2") and SWITCH_EXTRA.search(fname):
        return False
    if system == "3ds" and e == ".cia" and CTR_EXTRA.search(fname):
        return False
    return True


class Tree:
    """The volume's folders: rel path -> [mtime_ns, bytes of the folder and its files, [subfolders], [[file, bytes]] or None,
    {class: bytes of its files of that class (CLASSES)}]. Files are kept by name only where they're listed or matched
    (want()); elsewhere only their sums."""

    def __init__(self, name, top, roms, old, full):
        self.name, self.top, self.full = name, top, full
        self.old = old or {}
        self.nodes = {}
        self.read_count = 0
        self.roms_id, self.music_id = ident(roms), ident(os.path.join(roms, "music"))
        self.roms_rel = self.music_rel = None
        self.system_dirs = set(SYSTEM_DIRS) if name == "internal" else set()
        if name == "internal":   # the card's mount point; /storage/roms when it's games-internal/roms (or the card) again
            self.system_dirs |= {"games-external"} | ({"roms"} if roms != STORAGE + "/roms" else set())

    def abs(self, rel):
        return os.path.join(self.top, rel) if rel else self.top

    def under(self, rel, base):
        return base is not None and (rel == base or base == "" or rel.startswith(base + "/"))

    def depth_below(self, rel, base):
        return 0 if rel == base else rel[len(base) + 1:].count("/") + 1 if base else rel.count("/") + 1

    def want(self, rel):
        if not rel or rel.count("/") + 1 <= NAMES_DEPTH:
            return True
        if self.under(rel, self.roms_rel) and self.depth_below(rel, self.roms_rel) <= NAMES_DEPTH:
            return True
        return self.under(rel, self.music_rel)

    def skip(self, parent, name):
        rel = f"{parent}/{name}" if parent else name
        if not parent and (name.startswith(".") or name.lower() in ("saves", "savestates")):
            return True                    # the volume's hidden top-level folders, its saves: System
        if rel in self.system_dirs:
            return True
        if self.roms_rel is not None and self.under(parent, self.roms_rel) \
                and self.depth_below(parent, self.roms_rel) <= 1 and name.lower() in DATA_DIRS:
            return True                    # emulators' data in the ROMs folder or a system's folder: System
        return False

    def read(self, path, st, want):
        size, subs, files, stats = st.st_blocks * 512, [], ([] if want else None), {}
        try:
            with os.scandir(path) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            subs.append(e.name)
                            continue
                        if e.is_symlink():
                            continue       # another name for something (counted where it is), or nothing
                        b = e.stat(follow_symlinks=False).st_blocks * 512
                    except OSError:
                        continue
                    size += b
                    if files is not None:
                        files.append([e.name, b])
                    e_ = ext(e.name)
                    stats["f"] = stats.get("f", 0) + b   # all its files: what the classes' shares are of
                    for c, exts in CLASSES:
                        if e_ in exts:
                            stats[c] = stats.get(c, 0) + b
        except OSError:
            pass
        self.read_count += 1
        return [st.st_mtime_ns, size, sorted(subs), files, stats]

    def walk(self):
        try:
            dev = os.lstat(self.top).st_dev
        except OSError:
            return
        seen, stack = set(), [""]
        while stack:
            rel = stack.pop()
            path = self.abs(rel)
            try:
                st = os.lstat(path)
            except OSError:
                continue
            key = (st.st_dev, st.st_ino)
            if st.st_dev != dev or key in seen:
                continue                   # another file system (the card, from inside), or a folder seen by another name
            seen.add(key)
            if key == self.roms_id:
                self.roms_rel = rel
            elif key == self.music_id:
                self.music_rel = rel
            want, old = self.want(rel), self.old.get(rel)
            if old and not self.full and not want and old[0] == st.st_mtime_ns:
                node = [old[0], old[1], old[2], None, old[4] if len(old) > 4 else {}]
            else:
                node = self.read(path, st, want)
            self.nodes[rel] = node
            for n in reversed(node[2]):
                if not self.skip(rel, n):
                    stack.append(f"{rel}/{n}" if rel else n)

    def totals(self):
        tot = {rel: n[1] for rel, n in self.nodes.items()}
        cls = {rel: dict(n[4]) for rel, n in self.nodes.items()}
        for rel in sorted(tot, key=lambda r: -r.count("/") if r else 1):
            if rel:
                parent = rel.rpartition("/")[0]
                if parent in tot:
                    tot[parent] += tot[rel]
                    for c, b in cls[rel].items():
                        cls[parent][c] = cls[parent].get(c, 0) + b
        self.total, self.classes = tot, cls

    def share(self, rel, c):
        """How much of a folder's files (not its folders' own blocks) is of class c, 0 to 1."""
        cls = self.classes.get(rel, {})
        return cls.get(c, 0) / max(1, cls.get("f", 0))

    def files(self, rel):
        """{name: bytes} of a folder's own files (read now if the tree kept only their sum)."""
        n = self.nodes.get(rel)
        if n is None:
            return {}
        if n[3] is None:
            n[3] = []
            try:
                with os.scandir(self.abs(rel)) as it:
                    for e in it:
                        try:
                            if not e.is_dir(follow_symlinks=False) and not e.is_symlink():
                                n[3].append([e.name, e.stat(follow_symlinks=False).st_blocks * 512])
                        except OSError:
                            pass
            except OSError:
                pass
        return dict(n[3])

    def subs(self, rel):
        n = self.nodes.get(rel)
        return [s for s in (n[2] if n else []) if (f"{rel}/{s}" if rel else s) in self.nodes]


def join(rel, name):
    return f"{rel}/{name}" if rel else name


def refs(path, e):
    """The files a .cue, .gdi or .m3u names, relative to its folder."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read(1 << 16)
    except OSError:
        return []
    if e == ".cue":
        return [a or b for a, b in re.findall(r'^\s*FILE\s+(?:"([^"]+)"|(\S+))', text, re.M | re.I)]
    if e == ".gdi":
        return [a or b for a, b in re.findall(r'^\s*\d+\s+\d+\s+\d+\s+\d+\s+(?:"([^"]+)"|(\S+))', text, re.M)]
    if e == ".m3u":
        return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    return []


def game_ids(path):
    """The IDs a game file names or carries: a [title ID] in its name (Switch), a 3DS cartridge's (NCSD) title ID, a
    GameCube or Wii disc's game ID (.iso/.gcm and .rvz/.wia/.wbfs, by their headers' magic numbers)."""
    name, out = os.path.basename(path), set()
    out.update(m.upper() for m in TITLE_ID.findall(name))
    e = ext(name)
    try:
        with open(path, "rb") as f:
            if e in (".3ds", ".cci"):
                f.seek(0x100)
                head = f.read(16)
                if head[:4] == b"NCSD":
                    out.add("%016X" % int.from_bytes(head[8:16], "little"))
            elif e in (".iso", ".gcm", ".rvz", ".wia", ".wbfs"):
                head = f.read(0x260)
                disc = head[0x58:] if head[:4] in (b"RVZ\x01", b"WIA\x01") else head[0x200:] if head[:4] == b"WBFS" else head
                if disc[0x18:0x1C] == b"\x5d\x1c\x9e\xa3" or disc[0x1C:0x20] == b"\xc2\x33\x9f\x3d":   # Wii, GameCube
                    gid = disc[:6].decode("ascii", "replace")
                    if re.fullmatch(r"[A-Z0-9]{6}", gid):
                        out.add(gid)
    except OSError:
        pass
    return out


class Classifier:
    def __init__(self, tree, roms, foreign=None):
        self.t, self.roms = tree, roms
        self.foreign = foreign or {"ids": {}, "ports": []}   # the other volume's games (foreign())
        self.units = {}          # rel -> {"kind", "name", "dir", "also": [rels], ...}
        self.owned = set()       # every unit's rel and its also's
        self.ports = []          # (game unit, its script) of the systems that run .sh files

    def add(self, rel, kind, name, is_dir, **extra):
        if rel in self.units:
            return
        self.units[rel] = dict(kind=kind, name=name, dir=is_dir, also=[], **extra)
        self.owned.add(rel)

    def attach(self, unit, rel, label):
        """A folder or file that belongs to a game (its HD textures, its mods, a port's data): deleted with it."""
        u = self.units[unit]
        u["also"].append(rel)
        if label not in u.setdefault("addons", []):
            u["addons"].append(label)
        self.owned.add(rel)

    def free(self, rel):
        """Not a unit's, nor in one, nor in a backup (kept whole); never inside the ROMs folder (its own rules) or the
        volume's top itself."""
        if not rel or self.t.under(rel, self.t.roms_rel):
            return False
        p = rel
        while p:
            if p in self.owned or BACKUP.search(p.rpartition("/")[2]):
                return False
            p = p.rpartition("/")[0]
        return True

    def size(self, rel, is_dir):
        if is_dir:
            return self.t.total.get(rel, 0)
        parent, _, name = rel.rpartition("/")
        b = self.t.files(parent).get(name)
        if b is None:
            try:
                b = os.lstat(self.t.abs(rel)).st_blocks * 512
            except OSError:
                b = 0
        return b

    def run(self):
        t = self.t
        t.totals()
        all_systems, pc_path, fullnames = systems()
        r = t.roms_rel
        if r is not None:
            by_id = {}
            for s in t.subs(r):
                i = ident(t.abs(join(r, s)), follow=False)
                if i:
                    by_id[i] = join(r, s)
            claimed = set()
            for name, sub, fullname, exts in all_systems:
                rel = by_id.get(ident(os.path.join(self.roms, sub)))
                if rel and rel not in claimed:
                    claimed.add(rel)
                    self.system(rel, name, fullname, exts)
            for s in t.subs(r):
                rel, low = join(r, s), s.lower()
                if rel in claimed:
                    continue
                if low == "bios":
                    self.tree_items(rel, "bios", rel)
                elif low == "bezels":
                    self.add(rel, "media", "Bezels", True)
                elif low == "steam":
                    self.steam(rel)
        if t.music_rel is not None:
            self.tree_items(t.music_rel, "music", t.music_rel)
        for s in t.subs("ES-DE/downloaded_media") if "ES-DE/downloaded_media" in t.nodes else []:
            self.add(join("ES-DE/downloaded_media", s), "media", fullnames.get(s, s) + ": scraped media", True)
        if "thumbnails" in t.nodes:
            self.add("thumbnails", "media", "RetroArch thumbnails", True)
        if pc_path:
            self.pc(pc_path)
        self.port_data()
        self.addons()
        self.pc_siblings()
        self.strays({e: f for _, _, f, exts in all_systems for e in exts} | GAME_EXT_NAMES)
        return self.result()

    def port_data(self):
        """A port's data (ROCKNIX's /storage/games/<port>): the folder one level below the top-level one that holds every
        folder its script names, else the shallowest of them."""
        for unit, script in self.ports + [(None, f) for f in self.foreign["ports"]]:
            try:
                with open(script, encoding="utf-8", errors="replace") as f:
                    text = f.read(1 << 16)
            except OSError:
                continue
            found = []
            for path in set(re.findall(r"/storage/[^\s\"'$;|&)<>]+", text)):
                p = ROOT + path.rstrip("/")
                if os.path.exists(p):
                    rel = self.rel_of(p if os.path.isdir(p) else os.path.dirname(p))
                    if rel and "/" in rel and self.free(rel):
                        found.append(rel)
            if found:
                common = "/".join(os.path.commonpath(found).split("/")[:2])   # <top-level folder>/<the port's>
                pick = common if "/" in common and self.free(common) else min(found, key=lambda r: (r.count("/"), r))
                if unit:
                    self.attach(unit, pick, pick)
                else:                      # a port on the other volume
                    name, system, where = self.foreign["ports"][script]
                    self.add(pick, "games", name, True, system=system, where=where, addons=[pick])

    def addons(self):
        """HD texture packs and mods, by the game ID they're filed under (Azahar's, Eden's, Dolphin's load folders): the
        highest folder above the ID's (never a top-level one) holding no other pack (blocked()), so HD Repack/<game>/
        with its readme and other resolutions is the game's, and HD Repack/ isn't."""
        t, index = self.t, {}
        for rel, u in self.units.items():
            for i in u.get("ids", ()):
                index.setdefault(i.upper(), rel)
        for i in self.foreign["ids"]:
            index.setdefault(i, "@" + i)   # a game on the other volume
        prefix = {i[:13]: g for i, g in index.items() if len(i) == 16}
        found, games_in, absent = [], {}, []
        for rel in sorted(t.nodes):
            name = rel.rpartition("/")[2].upper()
            if not GAME_ID.match(name) or not self.free(rel):
                continue
            # A title ID of no game here is another game's, unless it's one of this game's other releases (a 3DS game's
            # regions often differ only past the 13th digit: ALBW is ...EC200, ...EC300, ...EC400).
            game = index.get(name) or (prefix.get(name[:13]) if len(name) == 16 else None)
            if not game:
                if len(name) == 16:
                    absent.append(rel)
                continue
            found.append((rel, game))
            p = rel
            while p:
                games_in.setdefault(p, set()).add(game)
                p = p.rpartition("/")[0]

        def blocked(folder, pack, game):
            """Another pack in it: an ID of a game here, anywhere; of a game not here, within two levels (HD Repack/<the
            other game>/<ID>), not deep in a bundle (extras/MM3D 4K/user/load/textures/<the Japanese release's ID>)."""
            if games_in.get(folder, set()) - {game}:
                return True
            return any(t.under(r, folder) and not t.under(r, pack) and t.depth_below(r, folder) <= 2 for r in absent)

        for rel, game in found:
            if not self.free(rel):
                continue                   # inside a pack already taken
            pack = rel
            while "/" in pack.rpartition("/")[0] and not blocked(pack.rpartition("/")[0], pack, game) \
                    and self.free(pack.rpartition("/")[0]):
                pack = pack.rpartition("/")[0]
            if game.startswith("@"):
                name, system, where = self.foreign["ids"][game[1:]]
                if pack not in self.units:
                    self.add(pack, "games", name, True, system=system, where=where, addons=[pack])
                    self.owned.add(pack)
            else:
                self.attach(game, pack, pack)

    def pc_siblings(self):
        """The other folders beside PC apps' folders (PC Games/<a game no .desktop starts>) are PC games too."""
        t = self.t
        containers = {r.rpartition("/")[0] for r, u in self.units.items()
                      if u["kind"] == "pc" and "Steam" not in u.get("apps", ()) and "/" in r}
        for c in sorted(containers):
            for s in t.subs(c):
                d = join(c, s)
                if self.free(d) and not BACKUP.search(s) and not s.startswith("."):
                    self.add(d, "pc", s, True, apps=[])

    def strays(self, names):
        """Game files outside the ROM folders (no other system shares their extension): Games, though Home can't list them."""
        t = self.t
        for rel in sorted(t.nodes):
            if not t.nodes[rel][4].get("g") or not (self.free(rel) or rel == ""):
                continue
            for f in t.files(rel):
                u = join(rel, f)
                if ext(f) in GAME_EXTS and not f.startswith(".") and self.free(u):
                    self.add(u, "games", os.path.splitext(f)[0], False, system=names.get(ext(f), "Game file"),
                             where="outside the ROM folders")

    def tree_items(self, base, kind, rel):
        """Every file under rel as an item of kind, named by its path under base."""
        for name in self.t.files(rel):
            f = join(rel, name)
            self.add(f, kind, os.path.relpath(f, base), False)
        for s in self.t.subs(rel):
            self.tree_items(base, kind, join(rel, s))

    def system(self, rel, system, fullname, exts):
        t = self.t
        files = t.files(rel)
        games, folders = [], []
        for s in t.subs(rel):
            d = join(rel, s)
            if s.lower() in MEDIA_DIRS:
                self.add(d, "media", f"{fullname}: {s}", True)
            elif s.startswith("."):
                continue
            elif any(listed(system, f, exts) for f in t.files(d)):
                folders.append(d)
        for f in sorted(files):
            if f.lower().startswith("gamelist.xml"):
                self.add(join(rel, f), "media", f"{fullname}: {f}", False)
            elif listed(system, f, exts):
                games.append(f)
        # A file game's companions: the files it names, its stem's other files, its Switch title's updates and DLC.
        taken, also = set(games), {}
        for g in games:
            mine = []
            for ref in refs(t.abs(join(rel, g)), ext(g)):
                p = os.path.normpath(join(rel, ref.replace("\\", "/")))
                if p != join(rel, g) and t.under(p, rel) and os.path.lexists(t.abs(p)):
                    mine.append(p)
            stem = os.path.splitext(g)[0].lower()
            for f in files:
                if f != g and os.path.splitext(f)[0].lower() == stem and not listed(system, f, exts) \
                        and not SAVE.search(f) and not f.lower().startswith("gamelist.xml"):
                    mine.append(join(rel, f))
            also[g] = mine
        if system in ("switch", "switch2"):
            bases = {}
            for g in games:
                m = TITLE_ID.search(g)
                if m:
                    bases.setdefault(m.group(1)[:12].lower(), g)
            for f in sorted(files):
                m = TITLE_ID.search(f)
                if f not in taken and ext(f) in exts and SWITCH_EXTRA.search(f) and m and m.group(1)[:12].lower() in bases:
                    also[bases[m.group(1)[:12].lower()]].append(join(rel, f))
        # An .m3u naming .cue files takes what they name too.
        at = {join(rel, g): g for g in games}
        for g in games:
            for p in list(also[g]):
                if p in at and p != join(rel, g):
                    also[g] += [x for x in also[at[p]] if x != join(rel, g)]
        named = {p for mine in also.values() for p in mine}
        for g in games:
            if join(rel, g) in named:
                continue                       # an .m3u's disc: part of that game
            u = join(rel, g)
            self.add(u, "games", os.path.splitext(g)[0], False, system=fullname, ids=game_ids(t.abs(u)))
            self.units[u]["also"] = sorted(set(also[g]))
            self.owned.update(self.units[u]["also"])
            if ext(g) == ".sh":
                self.ports.append((u, t.abs(u)))
        for d in folders:
            gf = [f for f in t.files(d) if listed(system, f, exts)]
            if all(join(d, f) in named for f in gf):    # a folder of nothing but an .m3u's discs: that game's
                for g, mine in also.items():
                    if join(d, gf[0]) in mine and join(rel, g) in self.units:
                        self.units[join(rel, g)]["also"] = sorted({p for p in mine if not t.under(p, d)} | {d})
                        self.owned.add(d)
                continue
            self.add(d, "games", os.path.basename(d), True, system=fullname,
                     ids=set().union(*(game_ids(t.abs(join(d, f))) for f in gf)))
        # Leftovers that aren't Other: Switch updates and DLC of no game here are still games; saves are System.
        for f in files:
            u = join(rel, f)
            if u in self.units or u in named:
                continue
            if SAVE.search(f):
                self.units[u] = dict(kind="system", name=f, dir=False, also=[])
            elif ext(f) in exts and not f.startswith("."):
                self.add(u, "games", os.path.splitext(f)[0], False, system=fullname, ids=game_ids(t.abs(u)))

    def steam(self, rel):
        """The Steam client, and each game of its library apart (the client's item is what's left: not deletable here)."""
        common = join(rel, "steamapps/common")
        games = [join(common, s) for s in self.t.subs(common)] if common in self.t.nodes else []
        for g in games:
            self.add(g, "pc", os.path.basename(g), True, apps=["Steam"])
        self.add(rel, "pc", "Steam", True, apps=["Steam"], holes=games, fixed=True)

    def pc(self, pc_path):
        """Each PC app's folder, from the Exec lines of the PC system's .desktop entries."""
        t, apps = self.t, {}
        d = ROOT + pc_path
        try:
            entries = sorted(os.listdir(d))
        except OSError:
            return
        for fn in entries:
            if not fn.endswith(".desktop"):
                continue
            keys = {}
            try:
                for line in open(os.path.join(d, fn), encoding="utf-8", errors="replace"):
                    k, sep, v = line.partition("=")
                    if sep and k.strip() not in keys:
                        keys[k.strip()] = v.strip()
            except OSError:
                continue
            try:
                args = shlex.split(keys.get("Exec", ""))
            except ValueError:
                continue
            paths = [a for a in args if a.startswith("/storage/")]
            bases = [os.path.dirname(ROOT + p) for p in paths]
            cands = []
            for a in args:
                full = [ROOT + a] if a.startswith("/storage/") else [os.path.join(b, a) for b in bases] if a and "/" in a else []
                for p in full:
                    if os.path.exists(p):
                        cands.append(p if os.path.isdir(p) else os.path.dirname(p))
            rels = [x for x in (self.rel_of(c) for c in cands) if x is not None]
            if rels:
                apps.setdefault(fn, (keys.get("Name") or fn[:-8], rels))
        every = {x for _, rels in apps.values() for x in rels}
        containers = {x for x in every if any(y != x and t.under(y, x) for y in every)}
        for app, rels in apps.values():
            own = [x for x in rels if x not in containers]
            if not own:
                continue
            best = max(own, key=lambda x: x.count("/"))
            if best in self.units and self.units[best]["kind"] == "pc":
                self.units[best]["apps"].append(app)
            else:
                self.add(best, "pc", os.path.basename(best), True, apps=[app])

    def rel_of(self, path):
        """A device path's folder on this volume, as the tree knows it (through /storage/roms too), else None."""
        t = self.t
        if t.roms_rel is not None and path.startswith(ROOT + ROMS + "/") and ident(ROOT + ROMS) == t.roms_id:
            path = os.path.join(self.roms, path[len(ROOT + ROMS) + 1:])
        if not path.startswith(t.top + "/"):
            return None
        rel = os.path.normpath(path[len(t.top) + 1:])
        if rel in t.nodes and rel != t.roms_rel and not (t.roms_rel is not None and rel.rpartition("/")[0] == t.roms_rel):
            return rel
        return None

    def result(self):
        t, units = self.t, self.units
        # A unit inside another (a PC app's folder in a game's folder...) is the outer one's.
        dirs = {r for r, u in units.items() if u["dir"]}
        for r in list(units):
            p = r
            while "/" in p:
                p = p.rpartition("/")[0]
                if p in dirs and r not in units[p].get("holes", ()):
                    del units[r]
                    break
        marked, claimed = {""}, set(units)
        for r, u in units.items():
            claimed.update(u["also"])
            for x in [r] + u["also"]:
                p = x
                while p:
                    p = p.rpartition("/")[0]
                    marked.add(p)
        cats = {k: [] for k in KINDS}
        for r, u in units.items():
            if u["kind"] == "system":
                continue
            size = self.size(r, u["dir"]) + sum(self.size(a, a in t.nodes) for a in u["also"]) \
                - sum(self.size(h, True) for h in u.get("holes", ()) if h in units)
            item = {"name": u["name"], "path": t.abs(r), "size": size}
            for k in ("system", "apps", "fixed", "addons", "where"):
                if k in u:
                    item[k] = u[k]
            if u.get("ids"):
                item["ids"] = sorted(u["ids"])   # for the other volume's add-ons (foreign())
            if u["also"]:
                item["also"] = [t.abs(a) for a in u["also"]]
            cats[u["kind"]].append(item)
        # Other: the folders holding nothing claimed, whole, and the files beside them.
        stack = [""]
        while stack:
            rel = stack.pop()
            for s in t.subs(rel):
                d = join(rel, s)
                if d in claimed:
                    continue
                if d in marked:
                    stack.append(d)
                else:
                    kind = "backups" if BACKUP.search(s) else "music" if t.share(d, "a") >= SHARE \
                        else "android" if t.share(d, "k") >= SHARE or (rel == "" and s == "Android" and t.name == "sd") \
                        else "other"
                    cats[kind].append({"name": d + "/", "path": t.abs(d), "size": t.total.get(d, 0)})
            for f, b in t.files(rel).items():
                if join(rel, f) not in claimed:
                    kind = "backups" if BACKUP.search(f) else "music" if ext(f) in AUDIO \
                        else "android" if ext(f) in ANDROID else "other"
                    cats[kind].append({"name": join(rel, f), "path": t.abs(join(rel, f)), "size": b})
        for items in cats.values():
            items.sort(key=lambda i: (-i["size"], i["name"].lower()))
        return cats


def statvfs(top):
    st = os.statvfs(top)
    return st, {"total": st.f_blocks * st.f_frsize, "free": st.f_bavail * st.f_frsize,
                "used": (st.f_blocks - st.f_bfree) * st.f_frsize}


def cache_path(name):
    return os.path.join(CACHE, name + ".json")


def load(name, top):
    try:
        with open(cache_path(name)) as f:
            c = json.load(f)
    except (OSError, ValueError):
        return None
    st, _ = statvfs(top)
    if c.get("version") != VERSION or c.get("top") != top or c.get("id") != f"{st.f_fsid}:{st.f_blocks}":
        return None
    return c


def save(name, c):
    try:
        os.makedirs(CACHE, exist_ok=True)
        tmp = cache_path(name) + ".tmp"
        with open(tmp, "w") as f:
            json.dump(c, f, separators=(",", ":"))
        os.replace(tmp, cache_path(name))
    except OSError:
        pass


class Lock:
    """One measure of a volume at a time (Home's and the timer's)."""
    def __init__(self, name):
        self.f = None
        try:
            os.makedirs(CACHE, exist_ok=True)
            self.f = open(os.path.join(CACHE, name + ".lock"), "w")
            fcntl.flock(self.f, fcntl.LOCK_EX)
        except OSError:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        if self.f:
            self.f.close()


def summary(name, top, cats, limit, extra):
    _, df = statvfs(top)
    out = {"volume": name, "top": top, **df, **extra}
    for k in KINDS:
        items = cats[k]
        out[k] = {"size": sum(i["size"] for i in items), "count": len(items),
                  "items": items[:limit] if k == "other" and limit else items}
    out["system"] = {"size": max(0, df["used"] - sum(out[k]["size"] for k in KINDS))}
    return out


def foreign(name):
    """The other volume's games, from its last measure: {"ids": {game ID: (name, system, where)}, "ports": {script:
    (name, system, where)}}, so this volume's add-ons and port data of a game kept there go with that game's name."""
    other = "sd" if name == "internal" else "internal"
    v = volume(other)
    c = load(other, v[0]) if v else None
    out = {"ids": {}, "ports": {}}
    where = "the game itself is " + ("on the SD card" if other == "sd" else "inside")
    for g in (c or {}).get("cats", {}).get("games", []):
        if g.get("where"):
            continue                       # not a game there, only something of one
        for i in g.get("ids", ()):
            out["ids"].setdefault(i.upper(), (g["name"], g.get("system", ""), where))
        if g["path"].endswith(".sh"):
            out["ports"][g["path"]] = (g["name"], g.get("system", ""), where)
    return out


def measure(name, limit=OTHER_LIMIT, full=False):
    """Measure a volume again from its cache (a full read when it has none, it's a day old, or full)."""
    v = volume(name)
    if not v:
        return {"error": "No SD card in" if name == "sd" else "Can't read " + name}
    top, roms = v
    with Lock(name):
        old = load(name, top)
        t0 = now()
        full = full or not old or t0 - old.get("full_at", 0) > FULL_EVERY
        tree = Tree(name, top, roms, (old or {}).get("tree"), full)
        tree.walk()
        cats = Classifier(tree, roms, foreign(name)).run()
        st, _ = statvfs(top)
        c = {"version": VERSION, "top": top, "id": f"{st.f_fsid}:{st.f_blocks}", "at": t0,
             "full_at": t0 if full else old["full_at"], "tree": tree.nodes, "cats": cats}
        save(name, c)
    return summary(name, top, cats, limit, {"at": int(t0), "cached": False, "read": tree.read_count})


def scan(name, limit=OTHER_LIMIT):
    """The last measure, at once; a new one when there's none."""
    v = volume(name)
    if not v:
        return {"error": "No SD card in" if name == "sd" else "Can't read " + name}
    c = load(name, v[0])
    if c and "cats" in c:
        return summary(name, v[0], c["cats"], limit, {"at": int(c["at"]), "cached": True})
    return measure(name, limit)


def delete(name, kind, path):
    if kind not in DELETABLE:
        return {"error": "Can't delete " + kind}
    s = measure(name, limit=None)      # other's whole list, not only the first OTHER_LIMIT
    if "error" in s:
        return s
    item = next((i for i in s[kind]["items"] if i["path"] == path), None)
    if not item:
        return {"error": "Not in " + kind + " any more"}
    if item.get("fixed"):
        return {"error": "Can't delete " + item["name"] + " here"}
    for p in [path] + item.get("also", []):
        try:
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
        except FileNotFoundError:
            continue
        except OSError as e:
            return {"error": e.strerror or str(e)}
    freed = item["size"]
    measure(name)                      # the cache without it
    return {"freed": freed}


def main(argv):
    if len(argv) == 2 and argv[0] == "scan":
        out = scan(argv[1])
    elif len(argv) == 2 and argv[0] == "refresh" and argv[1] == "all":
        for v in ("internal", "sd"):
            if volume(v):
                measure(v)
        return
    elif len(argv) == 2 and argv[0] == "refresh":
        out = measure(argv[1])
    elif len(argv) == 4 and argv[0] == "delete":
        out = delete(*argv[1:])
    else:
        sys.exit(__doc__)
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:])
