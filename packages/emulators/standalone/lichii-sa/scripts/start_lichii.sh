#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Asgard OS

# Lichii: Switch and Switch 2 games (an Eden fork, Qt frontend). Its own profile, separate from Eden's: config in
# /storage/.config/lichii (seeded once from the image), data in /storage/.local/share/lichii.
. /etc/profile
set_kill set "lichii"

CONF_DIR="/storage/.config/lichii"
DATA_DIR="/storage/.local/share/lichii"
BIOS_DIR="/storage/roms/bios/NSO"   # prod.keys, title.keys, Firmware.<version>.zip (own console)

[ ! -d "${CONF_DIR}" ] && cp -r /usr/config/lichii /storage/.config
# Lichii's first GUI start offers to import Eden's profile (it finds /storage/.local/share/eden) in a dialog the pad
# can't be counted on to answer. Mark its import resolved as "start fresh": keys and firmware come from the card below.
MIGRATION="/storage/.local/share/lichii.migration"
[ -e "${MIGRATION}/complete" ] || [ -e "${MIGRATION}/fresh" ] || [ -e "${MIGRATION}/pending" ] || \
  { mkdir -p "${MIGRATION}" && touch "${MIGRATION}/fresh"; }
mkdir -p "${DATA_DIR}/keys"

# As start_eden.sh: Lichii links SDL3, which numbers the Thor's pad (InputPlumber's DualSense) in HIDAPI order (south
# east west north back guide start lstick rstick l r; axes lx ly rx ry l2 r2) under its own GUID. The handheld slot
# (player 8, the only connected pad) is set on every start, so a config seeded from an SDL2-era Eden still works.
PAD="engine:sdl,port:0,guid:030000004c050000e60c000000006800"
sed -i -e "s/guid:030000004c050000e60c000011810000/guid:030000004c050000e60c000000006800/g" "${CONF_DIR}/qt-config.ini"
for b in a:button:1 b:button:0 x:button:3 y:button:2 l:button:9 r:button:10 minus:button:4 plus:button:6 \
         lstick:button:7 rstick:button:8 zl:axis:4,threshold:0.5,invert:+ zr:axis:5,threshold:0.5,invert:+; do
  sed -i -e "s|^player_8_button_${b%%:*}=.*|player_8_button_${b%%:*}=\"${PAD},${b#*:}\"|" \
         -e "s|^player_8_button_${b%%:*}\\\\default=.*|player_8_button_${b%%:*}\\\\default=false|" "${CONF_DIR}/qt-config.ini"
done
sed -i -e "s|^player_8_rstick=.*|player_8_rstick=\"${PAD},axis_x:2,axis_y:3,offset_x:0,offset_y:0,invert_x:+,invert_y:+,deadzone:0.1,range:1\"|" \
    "${CONF_DIR}/qt-config.ini"

# Keys: refreshed from the card on every start, so a new dump only needs copying there.
for k in prod.keys title.keys; do
  [ -f "${BIOS_DIR}/${k}" ] && ! cmp -s "${BIOS_DIR}/${k}" "${DATA_DIR}/keys/${k}" && cp "${BIOS_DIR}/${k}" "${DATA_DIR}/keys/"
done

# Firmware: a dump zip is just the system NCAs, which is all Eden's own Install Firmware does too.
# Reinstalled when a different zip shows up on the card.
FW_ZIP=$(ls -1 "${BIOS_DIR}"/Firmware*.zip 2>/dev/null | sort -V | tail -1)
FW_DIR="${DATA_DIR}/nand/system/Contents/registered"
if [ -n "${FW_ZIP}" ] && [ "$(cat "${FW_DIR}/.asgard-firmware" 2>/dev/null)" != "$(basename "${FW_ZIP}")" ]; then
  rm -rf "${FW_DIR}" && mkdir -p "${FW_DIR}"
  unzip -o -q "${FW_ZIP}" -d "${FW_DIR}" && basename "${FW_ZIP}" > "${FW_DIR}/.asgard-firmware"
fi

GAME=$(echo "${1}" | sed "s#^/.*/##")
PLATFORM=$(echo "${2}" | sed "s#^/.*/##")

# Emulator options (Asgard Home > game or Switch settings > Emulator options, es_features.cfg's lichii-sa), written into
# Lichii's config on every start: Eden saves its whole config on exit, so a value set while it runs wouldn't stick.
# Unset = the defaults below (Eden's own).
eden_set() {   # key value: the value, and \default=false so Eden reads it
  sed -i -e "s|^${1}=.*|${1}=${2}|" -e "s|^${1}\\\\default=.*|${1}\\\\default=false|" "${CONF_DIR}/qt-config.ini"
}
GPU_ACC=$(get_setting gpu_accuracy "${PLATFORM}" "${GAME}")
ASTC=$(get_setting astc_decoding "${PLATFORM}" "${GAME}")
ASYNC_GPU=$(get_setting async_gpu_emulation "${PLATFORM}" "${GAME}")
case "${GPU_ACC}" in 0|2) ;; *) GPU_ACC=1;; esac
case "${ASTC}" in 0|2) ;; *) ASTC=1;; esac
[ "${ASYNC_GPU}" = 0 ] && ASYNC_GPU=false || ASYNC_GPU=true
eden_set gpu_accuracy "${GPU_ACC}"
eden_set accelerate_astc "${ASTC}"
eden_set use_asynchronous_gpu_emulation "${ASYNC_GPU}"
# Screen filter (VID-1): the game's, the system's, Settings > Display's, else bilinear
/usr/share/asgard/asgard-screen-filter.sh apply lichii "${PLATFORM}" "${GAME}"
# Turnip flushes and invalidates its caches before every draw: Luminescent Platinum (BD) drew stray red/green
# "fireworks" without it, on Mesa 26.2.4 + Eden master-58c1e20ee5 (2026-10-17; GPU accuracy, ASTC, async GPU,
# sysmem, nolrz and noubwc didn't help). Costs some speed, so per game.
[ "$(get_setting flush_gpu_caches "${PLATFORM}" "${GAME}")" = 1 ] && export TU_DEBUG=flushall

# Off the A510s by default: NCE runs the Switch's 4 cores as host threads, plus the GPU and shader threads.
CORES=$(get_setting "cores" "${PLATFORM}" "${GAME}")
EMUPERF="${FAST_CORES}"
[ "${CORES}" = "little" ] && EMUPERF="${SLOW_CORES}"
[ "${CORES}" = "all" ] && EMUPERF=""

# Eden's docs: Wayland is slower and buggier than X11 for it (Lichii is the same frontend).
export QT_QPA_PLATFORM=xcb

sway_fullscreen "lichii" &
${EMUPERF} /usr/bin/lichii -f -g "${1}"
