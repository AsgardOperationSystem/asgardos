#!/bin/bash

# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2022-present JELOS (https://github.com/JustEnoughLinuxOS)

. /etc/profile

#Check if ARMSX2 exists in .config
if [ ! -d "/storage/.config/ARMSX2" ]; then
    mkdir -p "/storage/.config/ARMSX2"
        cp -r "/usr/config/ARMSX2" "/storage/.config/"
fi

#Check if ARMSX2 ini exists in .config
if [ ! -f "/storage/.config/ARMSX2/inis/PCSX2.ini" ]; then
        cp -r "/usr/config/ARMSX2/inis/PCSX2.ini" "/storage/.config/ARMSX2/inis/"
fi

#Check if secrets ini exists in .config
if [ ! -f "/storage/.config/ARMSX2/inis/secrets.ini" ]; then
        cp -r "/usr/config/ARMSX2/inis/secrets.ini" "/storage/.config/ARMSX2/inis/"
fi

#Make ARMSX2 bios folder
if [ ! -d "/storage/roms/bios/armsx2" ]; then
    mkdir -p "/storage/roms/bios/armsx2"
fi

#Create PS2 savestates folder
if [ ! -d "/storage/roms/savestates/ps2" ]; then
    mkdir -p "/storage/roms/savestates/ps2"
fi

#Emulation Station Features
GAME=$(echo "${1}"| sed "s#^/.*/##")
PLATFORM=$(echo "${2}"| sed "s#^/.*/##")
VKDRIVER=$(get_setting vulkan_driver "${PLATFORM}" "${GAME}")
# Screen filter (VID-1): the game's, the system's, Settings > Display's, else bilinear
/usr/share/asgard/asgard-screen-filter.sh apply armsx2 "${PLATFORM}" "${GAME}"

# ARMSX2's own settings set in Asgard (the game's, its system's, global: get_setting, CFG-9), written into PCSX2.ini
# for this launch; an unset one keeps what ARMSX2's own menu saved, and the last launch's are put back first
# (armsx2_settings.py, OVR-5)
ARMSX2_SETTINGS="python3 /usr/share/asgard/armsx2_settings.py"
# (KEY= and get_setting's answer, without a subshell each: 0.45 s for the 209 rows on a Thor, 1 s with $(...))
for KEY in $(${ARMSX2_SETTINGS} names); do
  printf '%s=' "${KEY}"; get_setting "${KEY}" "${PLATFORM}" "${GAME}"; printf '\n'
done | ${ARMSX2_SETTINGS} apply
# The keys Asgard's in-game menu presses (quick save and load, screenshot, reset, ARMSX2's menu): bound where missing
${ARMSX2_SETTINGS} hotkeys

#Set the cores to use
CORES=$(get_setting "cores" "${PLATFORM}" "${GAME}")
if [ "${CORES}" = "little" ]
then
  EMUPERF="${SLOW_CORES}"
elif [ "${CORES}" = "big" ]
then
  EMUPERF="${FAST_CORES}"
else
  #All..
  unset EMUPERF
fi

#Scan out render size, from what ARMSX2 starts with; the software renderer draws at 1x
IRES=$(${ARMSX2_SETTINGS} get EmuCore/GS upscale_multiplier)
SCANOUT_SCALE=$(scanout_internal_scale "${IRES:-1}" 448 0.25 8 0.25)
[ "${SCANOUT_SCALE}" != "${IRES:-1}" ] && ${ARMSX2_SETTINGS} set EmuCore/GS upscale_multiplier "${SCANOUT_SCALE}"
[ "$(${ARMSX2_SETTINGS} get EmuCore/GS Renderer)" = "13" ] && SCANOUT_SCALE=1
case "$(${ARMSX2_SETTINGS} get EmuCore/GS AspectRatio)" in
  16:9) SCANOUT_ASPECT=16:9 ;;
  Stretch) SCANOUT_ASPECT=0 ;;
  *) SCANOUT_ASPECT=4:3 ;;
esac
scanout_render_size 448 "${SCANOUT_SCALE}" "${SCANOUT_ASPECT}"


#Retroachievements
  /usr/bin/cheevos_armsx2.sh

#Graphic driver fixes
@GRAPHICS@

#Vulkan driver: Adreno 6xx/7xx builds ship ARMSX2's own Turnip. Point the
#loader at it for this process only, unless the system driver was chosen.
ARMSX2_ICD="/usr/share/armsx2-sa/turnip/freedreno_icd.aarch64.json"
if [ -f "${ARMSX2_ICD}" ] && [ "${VKDRIVER}" != "system" ]; then
  export VK_DRIVER_FILES="${ARMSX2_ICD}"
fi

#Set QT enviornment to wayland
  export QT_QPA_PLATFORM=wayland

#Run ARMSX2 emulator
  export SDL_AUDIODRIVER=pulseaudio
  set_kill set "-9 armsx2-qt"
  ${EMUPERF} /usr/share/armsx2-sa/armsx2-qt -bigpicture -fullscreen "${1}"
RET=$?

# Asgard's settings for this game were for this run: ARMSX2's own come back
${ARMSX2_SETTINGS} restore
exit ${RET}
