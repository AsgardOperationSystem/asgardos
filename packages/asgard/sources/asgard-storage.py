#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Asgard OS
"""What fills the internal storage or the SD card, for Settings > Hardware > Storage (SET-5), and deleting from it.

  asgard-storage.py scan <internal|sd>                 JSON: total, used, free, and games, music, system, other
  asgard-storage.py delete <internal|sd> <games|music|other> <path>   JSON: {"freed": bytes} or {"error": why}

The volumes: internal is /storage, the SD card is /storage/games-external when a card is mounted there. Each has its own
ROMs folder (games-internal/roms or games-external/roms: /storage/roms is one of them bound, or both as an overlay),
which this reads directly, so a file is counted on the volume that holds it.
- games: what Home lists, by each system's extensions in es_systems.cfg, in the system's folder and one level of
  subfolders. A game in a subfolder of its own is that whole folder; a file at the top of the system's folder, itself.
- music: every file under the ROMs folder's music/ (Asgard Music's folder).
- other: every other file, except in the volume's hidden top-level folders (/storage/.config, .local, .cache, .update...).
  Listed largest first, at most OTHER_LIMIT of them.
- system: what's left of the used space: settings, emulator and app data in those hidden folders, and the file system's
  own. On the SD card that's mostly the file system.
Sizes are the space on disk (blocks), so they add up to df's used. Deleting takes an item only as a fresh scan lists it
in that category: nothing else on the volume can be named."""
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET

ROOT = os.environ.get("ASGARD_ROOT", "")
ES_SYSTEMS = ROOT + "/usr/config/emulationstation/es_systems.cfg"
STORAGE = ROOT + "/storage"
SD = ROOT + "/storage/games-external"
ROMS = "/storage/roms"     # the systems' paths in es_systems.cfg start here
OTHER_LIMIT = 200
HIDDEN = ("music", "steam")   # Tools and PC (apps, not games); music is its own category


def size_of(path):
    """Space on disk, a folder's whole tree (no symlinks followed)."""
    try:
        st = os.lstat(path)
    except OSError:
        return 0
    if not os.path.isdir(path) or os.path.islink(path):
        return st.st_blocks * 512
    total = st.st_blocks * 512
    for dirpath, dirs, files in os.walk(path):
        for n in dirs + files:
            try:
                s = os.lstat(os.path.join(dirpath, n))
            except OSError:
                continue
            total += s.st_blocks * 512
    return total


def volume(name):
    """(top, roms folder) for internal or sd, or None (no card)."""
    if name == "internal":
        roms = f"{STORAGE}/games-internal/roms"
        return STORAGE, roms if os.path.isdir(roms) else STORAGE + "/roms"
    if name == "sd" and (os.path.ismount(SD) or os.environ.get("ASGARD_STORAGE_SD_MOUNTED") == "1"):   # the test's card
        return SD, SD + "/roms"
    return None


def systems():
    """[(folder name under roms, full name, {extensions})], as Home reads es_systems.cfg."""
    out = []
    try:
        tree = ET.parse(ES_SYSTEMS)
    except (OSError, ET.ParseError):
        return out
    for s in tree.getroot().iter("system"):
        name, path = (s.findtext("name") or "").strip(), (s.findtext("path") or "").strip()
        if not name or name in HIDDEN or not path.startswith(ROMS + "/"):
            continue
        sub = path[len(ROMS) + 1:]
        if not sub or "/" in sub:
            continue
        exts = {e.lower() for e in (s.findtext("extension") or "").split() if e.startswith(".")}
        out.append((sub, (s.findtext("fullname") or name).strip(), exts))
    return out


def game_items(roms):
    """[{name, system, path, size}]: each game file, or its own folder when it sits in one."""
    items = []
    for sub, fullname, exts in systems():
        d = os.path.join(roms, sub)
        try:
            entries = sorted(os.scandir(d), key=lambda e: e.name.lower())
        except OSError:
            continue
        for e in entries:
            if e.name.startswith("."):
                continue
            if e.is_dir(follow_symlinks=False):
                try:
                    inside = [s.name for s in os.scandir(e.path) if s.is_file(follow_symlinks=False)
                              and not s.name.startswith(".") and os.path.splitext(s.name)[1].lower() in exts]
                except OSError:
                    continue
                if inside:
                    items.append({"name": e.name, "system": fullname, "path": e.path, "size": size_of(e.path)})
            elif e.is_file(follow_symlinks=False) and os.path.splitext(e.name)[1].lower() in exts:
                items.append({"name": os.path.splitext(e.name)[0], "system": fullname, "path": e.path,
                              "size": size_of(e.path)})
    return items


def walk_files(top, skip):
    """Every file under top, but not under the paths in skip, on top's file system only."""
    try:
        dev = os.lstat(top).st_dev
    except OSError:
        return
    for dirpath, dirs, files in os.walk(top):
        keep = []
        for n in dirs:
            p = os.path.join(dirpath, n)
            try:
                if p in skip or os.path.islink(p) or os.lstat(p).st_dev != dev:
                    continue
            except OSError:
                continue
            keep.append(n)
        dirs[:] = keep
        for n in files:
            p = os.path.join(dirpath, n)
            if p not in skip:
                yield p


def scan(name, limit=OTHER_LIMIT):
    v = volume(name)
    if not v:
        return {"error": "No SD card in" if name == "sd" else "Can't read " + name}
    top, roms = v
    st = os.statvfs(top)
    total, free = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
    used = (st.f_blocks - st.f_bfree) * st.f_frsize
    games = sorted(game_items(roms), key=lambda g: -g["size"])
    taken = {g["path"] for g in games}
    music_dir = os.path.join(roms, "music")
    music = sorted(({"name": os.path.relpath(p, music_dir), "path": p, "size": size_of(p)}
                    for p in walk_files(music_dir, set()) if os.path.isdir(music_dir)), key=lambda m: -m["size"])
    skip = taken | {music_dir}
    try:
        skip |= {e.path for e in os.scandir(top) if e.name.startswith(".")}   # the hidden top-level folders: system
    except OSError:
        pass
    if name == "internal":
        skip |= {STORAGE + "/roms", SD}   # /storage/roms is games-internal/roms (or the card) again; the card's its own
    other = [{"name": os.path.relpath(p, top), "path": p, "size": size_of(p)} for p in walk_files(top, skip)]
    other.sort(key=lambda o: -o["size"])
    sums = {k: sum(i["size"] for i in items) for k, items in (("games", games), ("music", music), ("other", other))}
    return {"volume": name, "top": top, "total": total, "used": used, "free": free,
            "games": {"size": sums["games"], "items": games},
            "music": {"size": sums["music"], "items": music},
            "other": {"size": sums["other"], "count": len(other), "items": other[:limit]},
            "system": {"size": max(0, used - sums["games"] - sums["music"] - sums["other"])}}


def delete(name, kind, path):
    if kind not in ("games", "music", "other"):
        return {"error": "Can't delete " + kind}
    s = scan(name, limit=None)      # other's whole list, not only the first OTHER_LIMIT
    if "error" in s:
        return s
    if path not in {i["path"] for i in s[kind]["items"]}:
        return {"error": "Not in " + kind + " any more"}
    freed = size_of(path)
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
    except OSError as e:
        return {"error": e.strerror or str(e)}
    return {"freed": freed}


def main(argv):
    if len(argv) == 2 and argv[0] == "scan":
        out = scan(argv[1])
    elif len(argv) == 4 and argv[0] == "delete":
        out = delete(*argv[1:])
    else:
        sys.exit(__doc__)
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:])
