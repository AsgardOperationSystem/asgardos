#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Asgard OS
#
# Azahar RF (an Azahar fork for Adreno GPUs): its own options, then Azahar's start script runs it (AZAHAR_NAME), so it
# gets every Azahar option and behaviour. It keeps its own config (/storage/.config/azahar-rf) but plays the same
# games from the same saves: Azahar's sdmc, nand and states (start_azahar.sh links those for both), and its cheats,
# mods and textures (load/) and system files (sysdata) are linked below.

. /etc/profile

CONF_DIR="/storage/.config/azahar-rf"
CONF_FILE="${CONF_DIR}/qt-config.ini"
AZAHAR_DIR="/storage/.config/azahar"

[ ! -d "${CONF_DIR}" ] && cp -r /usr/config/azahar-rf /storage/.config
[ ! -f "${CONF_FILE}" ] && cp /usr/config/azahar-rf/qt-config.ini "${CONF_DIR}"
for d in cheats load sysdata; do
  mkdir -p "${AZAHAR_DIR}/${d}"
  if [ ! -L "${CONF_DIR}/${d}" ]; then
    rm -rf "${CONF_DIR:?}/${d}"
    ln -sf "${AZAHAR_DIR}/${d}" "${CONF_DIR}/${d}"
  fi
done

GAME=$(echo "${1}" | sed "s#^/.*/##")
PLATFORM=$(echo "${2}" | sed "s#^/.*/##")

# One Qt setting: [section] key=value with key\default=false; an empty value puts back Azahar RF's default
qt_set() {
  python3 - "${CONF_FILE}" "$@" <<'PY'
import sys
path, section, key, value = sys.argv[1:5]
try:
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
except FileNotFoundError:
    lines = []
want = {key + "\\default": "true" if value == "" else "false"}
if value != "":
    want[key] = value
head = "[" + section + "]"
start = next((i for i, l in enumerate(lines) if l.strip() == head), None)
if start is None:
    lines += ([""] if lines and lines[-1].strip() else []) + [head]
    start = len(lines) - 1
end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("[")), len(lines))
for k, v in want.items():
    hit = next((i for i in range(start + 1, end) if lines[i].split("=", 1)[0] == k), None)
    if hit is None:
        lines.insert(start + 1, f"{k}={v}")
        end += 1
    else:
        lines[hit] = f"{k}={v}"
open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
PY
}
opt() { get_setting "$1" "${PLATFORM}" "${GAME}"; }
onoff() { case "$1" in 1) echo true ;; 0) echo false ;; *) echo "" ;; esac; }

# Built-in mods (the Android app's Mods screen): a frame-rate mod and add-ons, joined by "+" ("fps60+freecam"). The
# core uses each only for the game version it was made for (a notice in the log otherwise).
MODS=$(opt frame_rate_mod)
[ "${MODS}" = none ] && MODS=""
[ "$(opt free_camera)" = "1" ] && MODS="${MODS:+${MODS}+}freecam"
[ "$(opt high_detail_models)" = "1" ] && MODS="${MODS:+${MODS}+}nolod"
qt_set Renderer fps_mod "${MODS}"
# 16:9 top screen: the game drawn wide (with its 16:9 add-on where there's one), the Thor's top screen's own shape
qt_set Layout wide_top_screen "$(onoff "$(opt wide_top_screen)")"
qt_set Renderer stand_in_shaders "$(opt stand_in_shaders)"          # 0 off, 1 auto, 2 on
qt_set Renderer dynamic_resolution "$(onoff "$(opt dynamic_resolution)")"
qt_set Layout screen_upscaling "$(opt screen_upscaling)"            # 0 filter, 1 SGSR, 2 SGSR edge, 3 light, 4 cubic
qt_set Layout screen_upscaling_sharpness "$(opt upscaling_sharpness)"
qt_set Layout screen_upscaling_bottom "$(onoff "$(opt upscale_bottom_screen)")"

AZAHAR_NAME=azahar-rf exec /usr/bin/start_azahar.sh "$@"
