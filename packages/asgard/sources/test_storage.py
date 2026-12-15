#!/usr/bin/env python3
# spec: SET-5
# requires: cmd:python3
"""Run: python -I test_storage.py  (no Thor): asgard-storage.py against a fake /storage and SD card.

- Categories: games (Home's rules, a game's own folder whole, a file game with the files its .cue/.m3u name, its stem's
  other files, its Switch updates and DLC), PC apps' folders from the .desktop Exec lines (Steam's library games apart),
  music, scraped media, BIOS, other (whole folders holding nothing else), and System for the rest (hidden top-level
  folders, RetroArch's and ES-DE's own, emulator data in a system's folder, saves beside games).
- A file counts once, on the volume that holds it: /storage/roms isn't games-internal/roms again, the card isn't read
  from inside, and a ROMs folder reached by another name (the card's roms -> ROMs) is still the ROMs folder.
- The cache: scan answers from it, a refresh reads only the folders that changed (and always the listed ones), a day-old
  cache is read whole, a broken one is measured anew.
- Add-ons go with their game, by the IDs its file carries (a 3DS cartridge's title ID, a Wii disc's game ID): an HD
  texture pack's or mod's folder, the highest one holding no other game's ID; a port's data, by its script. Game files
  outside the ROM folders are games; music folders are Music; backups and Android's apps and data have their own.
- delete takes only what a fresh measure lists in that category, with a game's companions; never BIOS or Steam itself."""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "asgard-storage.py")


def run(root, *args, sd=True, raw=False):
    env = {"PATH": os.environ["PATH"], "ASGARD_ROOT": root, "ASGARD_STORAGE_SD_MOUNTED": "1" if sd else "0"}
    p = subprocess.run([sys.executable, "-I", SCRIPT, *args], env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    return p.stdout if raw else json.loads(p.stdout)


def write(path, size=5000, text=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w" if text is not None else "wb") as f:
        f.write(text if text is not None else b"x" * size)


def ncsd(title_id):
    """A 3DS cartridge image's start: its title ID at 0x108, after the NCSD magic."""
    return bytes(0x100) + b"NCSD" + bytes(4) + title_id.to_bytes(8, "little") + bytes(0x1000)


def wii_disc(game_id):
    return game_id.encode() + bytes(0x12) + b"\x5d\x1c\x9e\xa3" + bytes(0x1000)


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def names(result, kind):
    return [i["name"] for i in result[kind]["items"]]


def item(result, kind, name):
    return next(i for i in result[kind]["items"] if i["name"] == name)


with tempfile.TemporaryDirectory() as root:
    systems = "".join(f"<system><name>{n}</name><fullname>{f}</fullname><path>{p}</path><extension>{e}</extension></system>"
                      for n, f, p, e in (("gba", "Game Boy Advance", "/storage/roms/gba", ".gba .zip"),
                                         ("psx", "PlayStation", "/storage/roms/psx/", ".cue .m3u .chd"),
                                         ("switch", "Nintendo Switch", "/storage/roms/switch", ".nsp .xci"),
                                         ("3ds", "Nintendo 3DS", "/storage/roms/3ds", ".3ds .cia"),
                                         ("wii", "Wii", "/storage/roms/wii", ".iso .rvz"),
                                         ("ports", "Ports", "/storage/roms/ports", ".sh"),
                                         ("music", "Music", "/storage/.config/gmu/playlists", ".m3u"),
                                         ("steam", "Steam", "/storage/.local/share/applications", ".desktop"),
                                         ("scummvm", "ScummVM", "/storage/.config/scummvm/games", ".scummvm")))
    write(f"{root}/usr/config/emulationstation/es_systems.cfg", text=f"<systemList>{systems}</systemList>")
    S, I, C = f"{root}/storage", f"{root}/storage/games-internal/roms", f"{root}/storage/games-external"
    write(f"{I}/gba/Metroid.gba", 40000)
    write(f"{I}/gba/Metroid.srm", 8000)                     # a save beside it: System, not Metroid's, not other
    write(f"{I}/gba/notes.txt", 100)                        # not a game: other
    write(f"{I}/psx/Final Fantasy VII/FF7 (Disc 1).cue", 100)   # a game in its own folder: the whole folder
    write(f"{I}/psx/Final Fantasy VII/FF7 (Disc 1).bin", 90000)
    write(f"{I}/psx/Crash.cue", text='FILE "Crash (Track 1).bin" BINARY\nFILE "Crash (Track 2).bin" BINARY\n')
    write(f"{I}/psx/Crash (Track 1).bin", 70000)            # named by the .cue: Crash's
    write(f"{I}/psx/Crash (Track 2).bin", 20000)
    write(f"{I}/psx/Crash.sbi", 300)                        # its stem: Crash's
    write(f"{I}/psx/Crash.srm", 300)                        # its save: System
    write(f"{I}/psx/MGS.m3u", text="MGS (Disc 1).cue\nMGS (Disc 2).cue\n")   # the .m3u is the game; its discs aren't
    for d in (1, 2):
        write(f"{I}/psx/MGS (Disc {d}).cue", text=f'FILE "MGS (Disc {d}).bin" BINARY\n')
        write(f"{I}/psx/MGS (Disc {d}).bin", 60000)
    write(f"{I}/psx/Dino.m3u", text=".discs/Dino 1.chd\n.discs/Dino 2.chd\n")
    write(f"{I}/psx/.discs/Dino 1.chd", 30000)
    write(f"{I}/psx/.discs/Dino 2.chd", 30000)
    write(f"{I}/psx/Parasite.m3u", text="Parasite/Parasite 1.chd\nParasite/Parasite 2.chd\n")
    write(f"{I}/psx/Parasite/Parasite 1.chd", 25000)        # a folder of nothing but the .m3u's discs: Parasite's
    write(f"{I}/psx/Parasite/Parasite 2.chd", 25000)
    write(f"{I}/psx/images/Crash.png", 4000)                # scraped art in the system's folder: media
    write(f"{I}/psx/gamelist.xml", 500)
    write(f"{I}/switch/Zelda [0100AAAA00000000][v0].nsp", 100000)
    write(f"{I}/switch/Zelda [0100AAAA00000800][v1].nsp", 30000)   # its update: Zelda's
    write(f"{I}/switch/Zelda [0100AAAA00001001][DLC].nsp", 20000)  # its DLC: Zelda's
    write(f"{I}/switch/Mario [0100BBBB00000800][v2].nsp", 15000)   # an update with no game here: a game item itself
    write_bytes(f"{I}/3ds/Pokemon.3ds", ncsd(0x0004000000011111) + bytes(45000))
    write_bytes(f"{I}/wii/TP.iso", wii_disc("GZ2E01") + bytes(30000))
    write(f"{S}/Textures/GZ2E01/hd.png", 12000)             # Dolphin's textures, by TP's disc ID: TP's; Textures/ isn't
    write(f"{S}/Textures/notes.txt", 100)
    write(f"{I}/ports/lf2.sh", text='#!/bin/sh\ncd /storage/games/lf2/data/app\nexec "/storage/games/lf2/bin/lf2" > /storage/games/lf2/lf2.log\n')
    write(f"{S}/games/lf2/bin/lf2", 20000)                  # the port's data (its script names it): the port's
    write(f"{S}/games/lf2/data/app/x.dat", 5000)
    write(f"{S}/apps/tool-backup-2026/old.gba", 7000)       # a backup, kept whole (not a stray game)
    write(f"{S}/Textures2/0004000000055D00/x.png", 6000)     # an add-on here of a game on the card (Pokemon X)
    write(f"{S}/games/cardport/data/d.bin", 6000)            # the data here of a port on the card
    write(f"{I}/3ds/azahar/sdmc/save.bin", 50000)           # an emulator's data: System, not walked
    write(f"{I}/bios/scph1001.bin", 20000)                  # BIOS
    write(f"{I}/savestates/gba/Metroid.state1", 9000)        # emulators' data in the ROMs folder: System
    write(f"{I}/gba/Mcd001.ps2", 9000)                       # a memory card: System
    write(f"{I}/bezels/psx.png", 3000)                      # media
    write(f"{I}/backups/old.zip", 9000)                     # a backup
    write(f"{I}/steam/steam.sh", 7000)                      # the Steam client; its library's games apart
    write(f"{I}/steam/steamapps/common/Celeste/Celeste.exe", 45000)
    write(f"{I}/music/Album/song.flac", 30000)
    write(f"{I}/music/single.mp3", 10000)
    write(f"{S}/roms/gba/Metroid.gba", 40000)               # /storage/roms is games-internal/roms bound again: not counted
    write(f"{S}/.config/system/configs/system.cfg", 7000)   # hidden top level: System, never listed
    write(f"{S}/.local/share/Steam/game.pak", 50000)
    write(f"{S}/cores/core.so", 60000)                      # RetroArch's own: System
    write(f"{S}/ES-DE/themes/t/theme.xml", 6000)            # ES-DE's own: System
    write(f"{S}/ES-DE/downloaded_media/psx/covers/Crash.png", 8000)   # scraped: media
    write(f"{S}/thumbnails/Sony/Crash.png", 2000)           # RetroArch's thumbnails: media
    write(f"{S}/Downloads/patch.zip", 60000)                # other: the folder
    write(f"{S}/Downloads/deep/a/b/c/readme.txt", 1000)
    write(f"{S}/big.bin", 50000)                            # other: a file at the top
    write(f"{S}/apps/tool/run.sh", 4000)                    # a PC app's folder (Exec names it)
    write(f"{S}/apps/tool/data/x.pak", 40000)
    # The card: Android's ROMs folder, which Asgard reaches as roms (on exFAT one folder, here a link to it)
    write(f"{C}/ROMs/gba/Zelda.gba", 30000)
    os.symlink("ROMs", f"{C}/roms")
    write(f"{C}/ROMs/music/card.ogg", 8000)
    write(f"{C}/photo.png", 3000)
    write(f"{C}/README.md", 100)                             # not a Genesis game
    write_bytes(f"{C}/ROMs/3ds/Pokemon X.3ds", ncsd(0x0004000000055D00) + bytes(60000))
    write(f"{C}/HD Repack/Pokemon X/0004000000055D00/tex.png", 40000)   # its pack: the whole folder, extras with it
    write(f"{C}/HD Repack/Pokemon X/extras/readme.txt", 100)
    write(f"{C}/HD Repack/Pokemon X/extras/4K/user/load/textures/0004000000055D00/tex4k.png", 30000)
    write(f"{C}/HD Repack/Pokemon X/extras/4K/user/load/textures/0004000000055E00/eur.png", 3000)   # its other region
    write(f"{C}/HD Repack/Pokemon X/extras/4K/user/load/textures/00040000000D6E00/jpn.png", 3000)   # deep in a bundle: in
    write(f"{C}/HD Repack/Mixed/0004000000055D00/a.png", 9000)       # a folder of two games' packs: only Pokemon X's ID
    write(f"{C}/HD Repack/Mixed/0004000000AAAA00/b.png", 9000)       # a game not here: other
    write(f"{C}/Mods/Freecam/0004000000055D00/code.ips", 2000)        # a mod: Mods/Freecam is Pokemon X's, Mods/ isn't
    write(f"{C}/Switch2/OoT [04004860224DEC000].nup", 40000)          # a game outside the ROM folders
    write(f"{C}/Music/Music/song.mp3", 30000)               # a folder of music: Music
    write(f"{C}/Music/Music/cover.jpg", 2000)
    write(f"{C}/APKs/emu.apk", 20000)                       # Android's
    write(f"{C}/APKs/README.md", 100)
    write(f"{C}/Android/data/app/x.dat", 4000)
    write(f"{C}/Backups/abl/abl.img", 6000)                  # a backup
    write(f"{C}/ROMs/ports/cardport.sh", text='#!/bin/sh\nexec /storage/games/cardport/data/d.bin\n')
    write(f"{C}/saves/retroarch/Zelda.srm", 8000)            # saves at the top: System
    PC = f"{C}/PC Games"
    write(f"{PC}/proton-nosteam.sh", 2000)                  # beside the apps' folders: other
    write(f"{PC}/Undertale/UNDERTALE.exe", 35000)
    write(f"{PC}/Peanuts/peanuts.sh", 1000)
    write(f"{PC}/Peanuts/lib/peanuts.so", 64000)
    write(f"{PC}/Leftover/game.exe", 11000)                 # no app names it, but it's among them: PC
    desk = f"{S}/.local/share/applications"
    for fn, name, ex in (("Undertale", "Undertale", '"/storage/games-external/PC Games/proton-nosteam.sh" 391540 "Undertale/UNDERTALE.exe"'),
                         ("P4G", "Persona 4 Golden", '"/storage/games-external/PC Games/Peanuts/peanuts.sh" 0100'),
                         ("P5R", "Persona 5 Royal", '"/storage/games-external/PC Games/Peanuts/peanuts.sh" 0100'),
                         ("Tool", "Tool", "/storage/apps/tool/run.sh --fast"),
                         ("OoT3D", "OoT3D", '"/storage/games-external/PC Games/Peanuts/peanuts.sh" "/storage/roms/3ds/Pokemon.3ds"'),
                         ("Steam", "Steam", "steam")):
        write(f"{desk}/{fn}.desktop", text=f"[Desktop Entry]\nName={name}\nExec={ex}\n")

    inside = run(root, "scan", "internal")
    assert inside["cached"] is False
    games = {i["name"]: i for i in inside["games"]["items"]}
    assert set(games) == {"Final Fantasy VII", "Metroid", "Crash", "MGS", "Dino", "Parasite", "TP", "lf2",
                          "Zelda [0100AAAA00000000][v0]", "Mario [0100BBBB00000800][v2]", "Pokemon"}, sorted(games)
    assert games["TP"]["addons"] == ["Textures/GZ2E01"] and games["TP"]["size"] >= 42000
    assert games["lf2"]["addons"] == ["games/lf2"] and games["lf2"]["also"] == [f"{S}/games/lf2"]
    assert "addons" not in games["Pokemon"] and "where" not in games["Metroid"]
    assert games["Final Fantasy VII"]["path"] == f"{I}/psx/Final Fantasy VII" and games["Final Fantasy VII"]["size"] >= 90100
    assert games["Final Fantasy VII"]["system"] == "PlayStation" and games["Metroid"]["system"] == "Game Boy Advance"
    also = lambda n: sorted(os.path.relpath(p, I) for p in games[n].get("also", []))
    assert also("Metroid") == [] and games["Metroid"]["size"] < 48000        # its save isn't part of it
    assert also("Crash") == ["psx/Crash (Track 1).bin", "psx/Crash (Track 2).bin", "psx/Crash.sbi"], also("Crash")
    assert games["Crash"]["size"] >= 90300
    assert also("MGS") == ["psx/MGS (Disc 1).bin", "psx/MGS (Disc 1).cue", "psx/MGS (Disc 2).bin", "psx/MGS (Disc 2).cue"]
    assert games["MGS"]["size"] >= 120000
    assert also("Dino") == ["psx/.discs/Dino 1.chd", "psx/.discs/Dino 2.chd"]
    assert also("Parasite") == ["psx/Parasite"] and games["Parasite"]["size"] >= 50000
    assert also("Zelda [0100AAAA00000000][v0]") == ["switch/Zelda [0100AAAA00000800][v1].nsp",
                                                    "switch/Zelda [0100AAAA00001001][DLC].nsp"]
    assert games["Zelda [0100AAAA00000000][v0]"]["size"] >= 150000
    assert names(inside, "games")[0] == "Zelda [0100AAAA00000000][v0]"     # largest first, with its update and DLC
    pc = {i["name"]: i for i in inside["pc"]["items"]}
    assert set(pc) == {"tool", "Steam", "Celeste"}, pc
    assert pc["tool"]["path"] == f"{S}/apps/tool" and pc["tool"]["apps"] == ["Tool"] and pc["tool"]["size"] >= 44000
    assert pc["Celeste"]["size"] >= 45000 and pc["Steam"].get("fixed") and 7000 <= pc["Steam"]["size"] < 45000
    assert names(inside, "music") == ["Album/song.flac", "single.mp3"]
    assert set(names(inside, "media")) == {"PlayStation: images", "PlayStation: gamelist.xml", "Bezels",
                                           "PlayStation: scraped media", "RetroArch thumbnails"}, names(inside, "media")
    assert names(inside, "bios") == ["scph1001.bin"]
    assert set(names(inside, "other")) == {"Downloads/", "big.bin", "games-internal/roms/gba/notes.txt", "Textures/notes.txt",
                                           "Textures2/", "games/cardport/"}, names(inside, "other")   # the card not measured yet
    assert names(inside, "other")[0] == "Downloads/" and item(inside, "other", "Downloads/")["size"] >= 61000
    assert set(names(inside, "backups")) == {"games-internal/roms/backups/", "apps/tool-backup-2026/"}
    kinds = ("games", "pc", "music", "media", "bios", "backups", "android", "other")
    for k in kinds:
        assert inside[k]["size"] == sum(i["size"] for i in inside[k]["items"]) and inside[k]["count"] == len(inside[k]["items"]), k
    assert inside["system"]["size"] == inside["used"] - sum(inside[k]["size"] for k in kinds) >= 0
    assert inside["total"] >= inside["used"] > 0 and inside["free"] > 0
    listed = json.dumps(inside)
    for system in ("system.cfg", "core.so", "theme.xml", "azahar", ".srm", "savestates", "Mcd001", "/storage/roms/"):
        assert system not in listed.replace(S + "/roms/", "/storage/roms/") or system == "/storage/roms/" \
            and f'"{S}/roms/' not in listed, system

    card = run(root, "scan", "sd")
    assert set(names(card, "games")) == {"Zelda", "Pokemon X", "OoT [04004860224DEC000]", "cardport"}, names(card, "games")
    assert item(card, "games", "Zelda")["path"] == f"{C}/ROMs/gba/Zelda.gba" and "where" not in item(card, "games", "Zelda")
    px = item(card, "games", "Pokemon X")
    assert px["addons"] == ["HD Repack/Mixed/0004000000055D00", "HD Repack/Pokemon X", "Mods/Freecam"], px
    assert px["size"] >= 60000 + 40000 + 30000 + 9000 + 2000
    oot = item(card, "games", "OoT [04004860224DEC000]")
    assert oot["system"] == "Nintendo Switch 2" and oot["where"] == "outside the ROM folders" and oot["path"] == f"{C}/Switch2/OoT [04004860224DEC000].nup"
    assert names(card, "music") == ["Music/", "card.ogg"]
    assert {i["name"]: i["apps"] for i in card["pc"]["items"]} == {"Peanuts": ["OoT3D", "Persona 4 Golden", "Persona 5 Royal"],
                                                                   "Undertale": ["Undertale"], "Leftover": []}
    assert set(names(card, "android")) == {"APKs/", "Android/"} and names(card, "backups") == ["Backups/"]
    assert set(names(card, "other")) == {"photo.png", "PC Games/proton-nosteam.sh", "README.md",
                                         "HD Repack/Mixed/0004000000AAAA00/"}, names(card, "other")   # the region's in the pack
    assert "Zelda.srm" not in json.dumps(card)                          # the card's saves: System
    assert not any("ROMs" in i["name"] for i in card["other"]["items"])   # the ROMs folder isn't counted again as other
    assert run(root, "scan", "sd", sd=False) == {"error": "No SD card in"}

    # The cache: scan answers from it; a refresh reads the listed folders and those whose mtime moved, nothing else
    again = run(root, "scan", "internal")
    assert again["cached"] is True and again["games"] == inside["games"] and again["other"] == inside["other"]
    nothing = run(root, "refresh", "internal")              # nothing changed: only the listed folders are read
    deep = 12   # Downloads/deep/a, b, c, apps/tool/data, steam/steamapps/common, Celeste, downloaded_media/psx, covers,
    #             games/lf2/bin, data, data/app, games/cardport/data
    assert nothing["read"] == inside["read"] - deep, (nothing["read"], inside["read"])
    # Now the card's measure is known: this volume's add-on and port data of the card's games go with their names
    away = {i["name"]: i for i in nothing["games"]["items"] if i.get("where", "").startswith("the game itself")}
    assert set(away) == {"Pokemon X", "cardport"}, away
    assert away["Pokemon X"]["path"] == f"{S}/Textures2/0004000000055D00" and away["Pokemon X"]["system"] == "Nintendo 3DS"
    assert away["Pokemon X"]["where"] == "the game itself is on the SD card" and away["cardport"]["path"] == f"{S}/games/cardport"
    assert [i for i in nothing["games"]["items"] if i["name"] not in away] == inside["games"]["items"]
    write(f"{S}/Downloads/deep/a/b/c/new.txt", 30000)        # a new file deep down: its folder's mtime moves
    with open(f"{S}/apps/tool/data/x.pak", "ab") as f:      # a file that grows in place, deep: seen at the next full read
        f.write(b"y" * 100000)
    write(f"{I}/gba/Advance Wars.gba", 20000)                # a new game: a listed folder, always read
    step = run(root, "refresh", "internal")
    assert step["cached"] is False and step["read"] == nothing["read"] + 1, step["read"]   # and c
    assert "Advance Wars" in names(step, "games")
    assert item(step, "other", "Downloads/")["size"] >= item(inside, "other", "Downloads/")["size"] + 30000
    assert item(step, "pc", "tool")["size"] == pc["tool"]["size"]
    assert run(root, "scan", "internal")["games"] == step["games"]
    cache = f"{S}/.cache/asgard-storage/internal.json"
    c = json.load(open(cache))
    c["full_at"] = time.time() - 2 * 86400                  # a day old: read whole
    json.dump(c, open(cache, "w"))
    day = run(root, "refresh", "internal")
    assert day["read"] == inside["read"] and item(day, "pc", "tool")["size"] >= pc["tool"]["size"] + 100000
    open(cache, "w").write("{broken")
    assert run(root, "scan", "internal")["cached"] is False
    assert run(root, "refresh", "all", raw=True) == "" and os.path.exists(f"{S}/.cache/asgard-storage/sd.json")
    assert "asgard-storage" not in json.dumps(run(root, "refresh", "internal"))   # its own cache is System

    # delete: only what a fresh measure lists, in that category
    for kind, path in (("other", f"{S}/.config/system/configs/system.cfg"),   # System's: not listed anywhere
                       ("other", f"{I}/gba/Metroid.gba"),                     # a game, asked as other
                       ("games", f"{I}/gba/notes.txt"),                        # other, asked as a game
                       ("games", f"{S}/roms/gba/Metroid.gba"),                 # /storage/roms's name for it
                       ("games", f"{I}/psx/MGS (Disc 1).cue"),                 # an .m3u's disc: not a game itself
                       ("other", f"{I}/gba/Metroid.srm"),                      # a save: System
                       ("music", f"{I}/music/../gba/Metroid.gba"),
                       ("bios", f"{I}/bios/scph1001.bin"),                     # BIOS: listed, not deleted here
                       ("pc", f"{I}/steam"),                                   # the Steam client: not here
                       ("other", f"{I}/3ds/azahar"),
                       ("games", f"{C}/ROMs/gba/Zelda.gba")):                  # the card's, asked of internal
        assert "error" in run(root, "delete", "internal", kind, path), (kind, path)
        assert os.path.exists(path), path
    assert "error" in run(root, "delete", "internal", "system", f"{S}/Downloads/patch.zip")
    freed = run(root, "delete", "internal", "games", f"{I}/psx/Final Fantasy VII")
    assert freed["freed"] >= 90100 and not os.path.exists(f"{I}/psx/Final Fantasy VII") and os.path.isdir(f"{I}/psx")
    mgs = run(root, "delete", "internal", "games", f"{I}/psx/MGS.m3u")       # the .m3u, its discs and what they name
    assert mgs["freed"] >= 120000 and not any(f.startswith("MGS") for f in os.listdir(f"{I}/psx"))
    assert run(root, "delete", "internal", "games", f"{I}/psx/Parasite.m3u")["freed"] >= 50000
    assert not os.path.exists(f"{I}/psx/Parasite")
    assert run(root, "delete", "internal", "games", f"{I}/psx/Crash.cue")["freed"] >= 90300
    assert sorted(os.listdir(f"{I}/psx")) == [".discs", "Crash.srm", "Dino.m3u", "gamelist.xml", "images"]   # its save stays
    assert "freed" in run(root, "delete", "internal", "music", f"{I}/music/Album/song.flac")
    assert "freed" in run(root, "delete", "internal", "other", f"{S}/Downloads")
    assert "freed" in run(root, "delete", "internal", "pc", f"{I}/steam/steamapps/common/Celeste")
    assert "freed" in run(root, "delete", "internal", "media", f"{S}/ES-DE/downloaded_media/psx")
    assert "freed" in run(root, "delete", "sd", "games", f"{C}/ROMs/gba/Zelda.gba")
    assert "freed" in run(root, "delete", "sd", "pc", f"{PC}/Undertale")
    assert run(root, "delete", "sd", "games", f"{C}/ROMs/3ds/Pokemon X.3ds")["freed"] >= 141000   # with its packs and mod
    assert not os.path.exists(f"{C}/HD Repack/Pokemon X") and not os.path.exists(f"{C}/Mods/Freecam")
    assert os.path.exists(f"{C}/HD Repack/Mixed/0004000000AAAA00/b.png") and os.path.isdir(f"{C}/Mods")
    assert run(root, "delete", "internal", "games", f"{I}/ports/lf2.sh")["freed"] >= 25000
    assert not os.path.exists(f"{S}/games/lf2") and os.path.isdir(f"{S}/games")
    assert "freed" in run(root, "delete", "sd", "android", f"{C}/APKs")
    assert "freed" in run(root, "delete", "sd", "backups", f"{C}/Backups")
    assert "error" in run(root, "delete", "sd", "other", f"{C}/saves")
    after = run(root, "scan", "internal")                   # from the cache the deletes left
    assert after["cached"] is True
    assert "Final Fantasy VII" not in names(after, "games") and "MGS" not in names(after, "games")
    assert names(after, "music") == ["single.mp3"] and "Downloads/" not in names(after, "other")
    assert "Celeste" not in names(after, "pc") and "PlayStation: scraped media" not in names(after, "media")
    assert os.path.exists(f"{S}/.config/system/configs/system.cfg") and os.path.exists(f"{S}/roms/gba/Metroid.gba")
    assert os.path.exists(f"{PC}/Peanuts/peanuts.sh") and sorted(names(run(root, "scan", "sd"), "games")) == ["OoT [04004860224DEC000]", "cardport"]
print("ok")
