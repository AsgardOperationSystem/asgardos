#!/usr/bin/env python3
# spec: SET-5
# requires: cmd:python3
"""Run: python -I test_storage.py  (no Thor): asgard-storage.py against a fake /storage and SD card. Each volume's games
(by the systems' extensions; a game in its own folder is the folder), music and other files are counted on the volume that
holds them (games-internal/roms or the card's, never /storage/roms again, never the card from inside), the hidden
top-level folders are left to System, and delete takes only what a fresh scan lists in that category."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "asgard-storage.py")


def run(root, *args, sd=True):
    env = {"PATH": os.environ["PATH"], "ASGARD_ROOT": root, "ASGARD_STORAGE_SD_MOUNTED": "1" if sd else "0"}
    p = subprocess.run([sys.executable, "-I", SCRIPT, *args], env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def write(path, size=5000):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"x" * size)


def names(result, kind):
    return [i["name"] for i in result[kind]["items"]]


with tempfile.TemporaryDirectory() as root:
    systems = "".join(f"<system><name>{n}</name><fullname>{f}</fullname><path>{p}</path><extension>{e}</extension></system>"
                      for n, f, p, e in (("gba", "Game Boy Advance", "/storage/roms/gba", ".gba .zip"),
                                         ("psx", "PlayStation", "/storage/roms/psx", ".cue .m3u"),
                                         ("music", "Music", "/storage/.config/gmu/playlists", ".m3u"),
                                         ("scummvm", "ScummVM", "/storage/.config/scummvm/games", ".scummvm")))
    write(f"{root}/usr/config/emulationstation/es_systems.cfg", 0)
    open(f"{root}/usr/config/emulationstation/es_systems.cfg", "w").write(f"<systemList>{systems}</systemList>")
    S, I, C = f"{root}/storage", f"{root}/storage/games-internal/roms", f"{root}/storage/games-external"
    write(f"{I}/gba/Metroid.gba", 40000)
    write(f"{I}/gba/notes.txt", 100)                        # not a game: other
    write(f"{I}/psx/Final Fantasy VII/FF7 (Disc 1).cue", 100)   # a game in its own folder: the whole folder
    write(f"{I}/psx/Final Fantasy VII/FF7 (Disc 1).bin", 90000)
    write(f"{I}/bios/scph1001.bin", 20000)                 # other
    write(f"{I}/music/Album/song.flac", 30000)
    write(f"{I}/music/single.mp3", 10000)
    write(f"{S}/roms/gba/Metroid.gba", 40000)              # /storage/roms is games-internal/roms bound again: not counted
    write(f"{S}/.config/system/configs/system.cfg", 7000)  # hidden top level: System, never listed
    write(f"{S}/.local/share/Steam/game.pak", 50000)
    write(f"{S}/Downloads/patch.zip", 60000)               # other
    write(f"{C}/roms/gba/Zelda.gba", 30000)                # the card's own
    write(f"{C}/roms/music/card.ogg", 8000)
    write(f"{C}/photo.png", 3000)

    inside = run(root, "scan", "internal")
    assert names(inside, "games") == ["Final Fantasy VII", "Metroid"], inside["games"]
    assert [g["system"] for g in inside["games"]["items"]] == ["PlayStation", "Game Boy Advance"]
    folder = inside["games"]["items"][0]
    assert folder["path"] == f"{I}/psx/Final Fantasy VII" and folder["size"] >= 90100
    assert names(inside, "music") == ["Album/song.flac", "single.mp3"]
    assert set(names(inside, "other")) == {"Downloads/patch.zip", "games-internal/roms/bios/scph1001.bin",
                                           "games-internal/roms/gba/notes.txt"}, names(inside, "other")
    assert names(inside, "other")[0] == "Downloads/patch.zip"   # largest first
    for k in ("games", "music", "other"):
        assert inside[k]["size"] == sum(i["size"] for i in inside[k]["items"]) > 0
    assert inside["system"]["size"] == inside["used"] - inside["games"]["size"] - inside["music"]["size"] \
        - inside["other"]["size"] >= 0
    assert inside["total"] >= inside["used"] > 0 and inside["free"] > 0

    card = run(root, "scan", "sd")
    assert names(card, "games") == ["Zelda"] and names(card, "music") == ["card.ogg"] and names(card, "other") == ["photo.png"]
    assert run(root, "scan", "sd", sd=False) == {"error": "No SD card in"}

    # delete: only what a fresh scan lists, in that category
    for kind, path in (("other", f"{S}/.config/system/configs/system.cfg"),   # System's: not listed anywhere
                       ("other", f"{I}/gba/Metroid.gba"),                     # a game, asked as other
                       ("games", f"{I}/gba/notes.txt"),                        # other, asked as a game
                       ("games", f"{S}/roms/gba/Metroid.gba"),                 # /storage/roms's name for it
                       ("music", f"{I}/music/../gba/Metroid.gba"),
                       ("games", f"{C}/roms/gba/Zelda.gba")):                  # the card's, asked of internal
        assert "error" in run(root, "delete", "internal", kind, path), (kind, path)
        assert os.path.exists(path), path
    assert "error" in run(root, "delete", "internal", "system", f"{S}/Downloads/patch.zip")
    freed = run(root, "delete", "internal", "games", f"{I}/psx/Final Fantasy VII")
    assert freed["freed"] >= 90100 and not os.path.exists(f"{I}/psx/Final Fantasy VII") and os.path.isdir(f"{I}/psx")
    assert "freed" in run(root, "delete", "internal", "music", f"{I}/music/Album/song.flac")
    assert "freed" in run(root, "delete", "internal", "other", f"{S}/Downloads/patch.zip")
    assert "freed" in run(root, "delete", "sd", "games", f"{C}/roms/gba/Zelda.gba")
    after = run(root, "scan", "internal")
    assert names(after, "games") == ["Metroid"] and names(after, "music") == ["single.mp3"]
    assert "Downloads/patch.zip" not in names(after, "other")
    assert os.path.exists(f"{S}/.config/system/configs/system.cfg") and os.path.exists(f"{S}/roms/gba/Metroid.gba")
print("ok")
