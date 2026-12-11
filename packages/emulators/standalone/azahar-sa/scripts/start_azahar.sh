#!/bin/bash

# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

. /etc/profile
# AZAHAR_NAME: the build this runs, its binary and config folder: azahar, or azahar-rf (start_azahar-rf.sh)
AZ=${AZAHAR_NAME:-azahar}
set_kill set "-9 ${AZ}"

# Load gptokeyb support files
control-gen_init.sh
source /storage/.config/gptokeyb/control.ini
get_controls

# Filesystem vars
IMMUTABLE_CONF_DIR="/usr/config/${AZ}"
CONF_DIR="/storage/.config/${AZ}"
CONF_FILE="${CONF_DIR}/qt-config.ini"
ROMS_DIR="/storage/roms/3ds"
SAVESTATES_DIR="/storage/roms/savestates/3ds"
SWAY_CONFIG="/storage/.config/sway/config"

# Make sure azahar config directory exists
[ ! -d ${CONF_DIR} ] && cp -r ${IMMUTABLE_CONF_DIR} /storage/.config
[ ! -d ${CONF_DIR}/log ] && mkdir -p ${CONF_DIR}/log

# Move sdmc & nand to 3ds roms folder
[ ! -d /storage/roms/3ds/azahar/sdmc ] && mkdir -p ${ROMS_DIR}/azahar/sdmc
rm -rf ${CONF_DIR}/sdmc
ln -sf ${ROMS_DIR}/azahar/sdmc ${CONF_DIR}/sdmc

[ ! -d ${ROMS_DIR}/azahar/nand ] && mkdir -p ${ROMS_DIR}/azahar/nand
rm -rf ${CONF_DIR}/nand
ln -sf ${ROMS_DIR}/azahar/nand ${CONF_DIR}/nand

# Move states to savestates folder
[ ! -d ${SAVESTATES_DIR} ] && mkdir -p ${SAVESTATES_DIR}
rm -rf ${CONF_DIR}/states
ln -sf ${SAVESTATES_DIR} ${CONF_DIR}/states

# RK3588 - handle different config files for ACE / CM5
if [ "${HW_DEVICE}" = "RK3588" ] && [ ! -f "${CONF_FILE}" ]; then
  if echo ${QUIRK_DEVICE} | grep CM5; then
    cp ${IMMUTABLE_CONF_DIR}/qt-config_CM5.ini ${CONF_FILE}
  else
    cp ${IMMUTABLE_CONF_DIR}/qt-config_ACE.ini ${CONF_FILE}
  fi
fi

# Make sure QT config file exists
[ ! -f "${CONF_FILE}" ] && cp ${IMMUTABLE_CONF_DIR}/qt-config.ini ${CONF_DIR}

# Make sure gptokeyb mapping files exist
[ ! -f "${CONF_DIR}/azahar.gptk" ] && cp ${IMMUTABLE_CONF_DIR}/azahar.gptk ${CONF_DIR}
[ ! -f "${CONF_DIR}/azahar_mouse_addon.gptk" ] && cp ${IMMUTABLE_CONF_DIR}/azahar_mouse_addon.gptk ${CONF_DIR}

# Emulation Station Features
GAME=$(echo "${1}"| sed "s#^/.*/##")
PLATFORM=$(echo "${2}"| sed "s#^/.*/##")
CPU=$(get_setting cpu_speed "${PLATFORM}" "${GAME}")
EMOUSE=$(get_setting emulate_mouse "${PLATFORM}" "${GAME}")
RENDERER=$(get_setting graphics_backend "${PLATFORM}" "${GAME}")
RES=$(get_setting resolution_scale "${PLATFORM}" "${GAME}")
INTEGER_SCALING=$(get_setting integer_scaling "${PLATFORM}" "${GAME}")
STRETCH_TOP=$(get_setting stretch_top_screen "${PLATFORM}" "${GAME}")
STRETCH_BOTTOM=$(get_setting stretch_bottom_screen "${PLATFORM}" "${GAME}")
ROTATE=$(get_setting rotate_screen "${PLATFORM}" "${GAME}")
SLAYOUT=$(get_setting screen_layout "${PLATFORM}" "${GAME}")
SWAP=$(get_setting swap_screens "${PLATFORM}" "${GAME}")
CSHADERS=$(get_setting cache_shaders "${PLATFORM}" "${GAME}")
HSHADERS=$(get_setting hardware_shaders "${PLATFORM}" "${GAME}")
ACCURATE_HW_SHADERS=$(get_setting accurate_hardware_shaders "${PLATFORM}" "${GAME}")
ASYNC_SHADER_COMPILATION=$(get_setting async_shader_compilation "${PLATFORM}" "${GAME}")
SHADER_JIT=$(get_setting shader_jit "${PLATFORM}" "${GAME}")
DISABLE_RIGHT_EYE_RENDER=$(get_setting disable_right_eye_render "${PLATFORM}" "${GAME}")
SIMULATE_3DS_GPU_TIMINGS=$(get_setting simulate_3ds_gpu_timings "${PLATFORM}" "${GAME}")
SIMULATE_HEADPHONES_PLUGGED=$(get_setting simulate_headphones_plugged "${PLATFORM}" "${GAME}")
CUSTOM_TEXTURES=$(get_setting custom_textures "${PLATFORM}" "${GAME}")
# Screen filter (VID-1): the game's, the system's, Settings > Display's, else bilinear
/usr/share/asgard/asgard-screen-filter.sh apply "${AZ}" "${PLATFORM}" "${GAME}"

#Set the cores to use
CORES=$(get_setting "cores" "${PLATFORM}" "${GAME}")
unset EMUPERF
[ "${CORES}" = "little" ] && EMUPERF="${SLOW_CORES}"
[ "${CORES}" = "big" ] && EMUPERF="${FAST_CORES}"

# CPU Underclock - default to 100% CPU speed
sed -i '/^cpu_clock_percentage\\default=/c\cpu_clock_percentage\\default=false' ${CONF_FILE}

case "${CPU}" in
  1) sed -i '/^cpu_clock_percentage=/c\cpu_clock_percentage=90' ${CONF_FILE};;
  2) sed -i '/^cpu_clock_percentage=/c\cpu_clock_percentage=80' ${CONF_FILE};;
  3) sed -i '/^cpu_clock_percentage=/c\cpu_clock_percentage=70' ${CONF_FILE};;
  4) sed -i '/^cpu_clock_percentage=/c\cpu_clock_percentage=60' ${CONF_FILE};;
  5) sed -i '/^cpu_clock_percentage=/c\cpu_clock_percentage=50' ${CONF_FILE};;
  *) sed -i '/^cpu_clock_percentage=/c\cpu_clock_percentage=100' ${CONF_FILE};;
esac

# Custom textures (HD packs in load/textures) - default to on
sed -i '/^custom_textures\\default=/c\custom_textures\\default=false' ${CONF_FILE}

case "${CUSTOM_TEXTURES}" in
  0) sed -i '/^custom_textures=/c\custom_textures=false' ${CONF_FILE};;
  *) sed -i '/^custom_textures=/c\custom_textures=true' ${CONF_FILE};;
esac

# Motion: the Thor's gyro (asgard-motiond, a DSU server on 127.0.0.1:26760) while it runs, else Azahar's own
# mouse-tilt emulation
if systemctl -q is-active asgard-motiond; then
  sed -i '/^profiles\\1\\motion_device=/c\profiles\\1\\motion_device="engine:cemuhookudp"' ${CONF_FILE}
  sed -i '/^profiles\\1\\motion_device\\default=/c\profiles\\1\\motion_device\\default=false' ${CONF_FILE}
else
  sed -i '/^profiles\\1\\motion_device=/c\profiles\\1\\motion_device="engine:motion_emu,update_period:100,sensitivity:0.01,tilt_clamp:90.0"' ${CONF_FILE}
  sed -i '/^profiles\\1\\motion_device\\default=/c\profiles\\1\\motion_device\\default=true' ${CONF_FILE}
fi

# Resolution Scale - default to Native 3DS
sed -i '/^resolution_factor\\default=/c\resolution_factor\\default=false' ${CONF_FILE}

case "${RES}" in
  0) sed -i '/^resolution_factor=/c\resolution_factor=0' ${CONF_FILE};;
  2) sed -i '/^resolution_factor=/c\resolution_factor=2' ${CONF_FILE};;
  3) sed -i '/^resolution_factor=/c\resolution_factor=3' ${CONF_FILE};;
  *) sed -i '/^resolution_factor=/c\resolution_factor=1' ${CONF_FILE};;
esac

# Integer scaling - default to false
sed -i '/^use_integer_scaling\\default=/c\use_integer_scaling\\default=false' ${CONF_FILE}

case "${INTEGER_SCALING}" in
  1) sed -i '/^use_integer_scaling=/c\use_integer_scaling=true' ${CONF_FILE};;
  *) sed -i '/^use_integer_scaling=/c\use_integer_scaling=false' ${CONF_FILE};;
esac

# Stretch each screen to fill its window (no black bars, not the 3DS's shape) - default to false
for s in top bottom; do
  sed -i "/^screen_${s}_stretch\\\\default=/c\\screen_${s}_stretch\\\\default=false" ${CONF_FILE}
done
[ "${STRETCH_TOP}" = "1" ] && v=true || v=false
sed -i "/^screen_top_stretch=/c\\screen_top_stretch=${v}" ${CONF_FILE}
[ "${STRETCH_BOTTOM}" = "1" ] && v=true || v=false
sed -i "/^screen_bottom_stretch=/c\\screen_bottom_stretch=${v}" ${CONF_FILE}

# Rotate Screen - default to false
sed -i '/^upright_screen\\default=/c\upright_screen\\default=false' ${CONF_FILE}

case "${ROTATE}" in
  1) sed -i '/^upright_screen=/c\upright_screen=true' ${CONF_FILE};;
  *) sed -i '/^upright_screen=/c\upright_screen=false' ${CONF_FILE};;
esac

# Cache Shaders - default to true
sed -i '/^use_disk_shader_cache\\default=/c\use_disk_shader_cache\\default=false' ${CONF_FILE}

case "${CSHADERS}" in
  0) sed -i '/^use_disk_shader_cache=/c\use_disk_shader_cache=false' ${CONF_FILE};;
  *) sed -i '/^use_disk_shader_cache=/c\use_disk_shader_cache=true' ${CONF_FILE};;
esac

# Hardware Shaders - default to true
sed -i '/^use_hw_shader\\default=/c\use_hw_shader\\default=false' ${CONF_FILE}

case "${HSHADERS}" in
  0) sed -i '/^use_hw_shader=/c\use_hw_shader=false' ${CONF_FILE};;
  *) sed -i '/^use_hw_shader=/c\use_hw_shader=true' ${CONF_FILE};;
esac

# Use accurate multiplication in hardware shaders - default to true
sed -i '/^shaders_accurate_mul\\default=/c\shaders_accurate_mul\\default=false' ${CONF_FILE}

case "${ACCURATE_HW_SHADERS}" in
  0) sed -i '/^shaders_accurate_mul=/c\shaders_accurate_mul=false' ${CONF_FILE};;
  *) sed -i '/^shaders_accurate_mul=/c\shaders_accurate_mul=true' ${CONF_FILE};;
esac

# Async shader compilation - default to true
sed -i '/^async_shader_compilation\\default=/c\async_shader_compilation\\default=false' ${CONF_FILE}

case "${ASYNC_SHADER_COMPILATION}" in
  0) sed -i '/^async_shader_compilation=/c\async_shader_compilation=false' ${CONF_FILE};;
  *) sed -i '/^async_shader_compilation=/c\async_shader_compilation=true' ${CONF_FILE};;
esac

# Screen Layout - default to Top / Bottom, swap = false
sed -i '/^layout_option\\default=/c\layout_option\\default=false' ${CONF_FILE}
sed -i '/^swap_screen\\default=/c\swap_screen\\default=false' ${CONF_FILE}

case "${SLAYOUT}" in
  0)
    # Top / Bottom, chosen: on dual-screen devices too, where unset means separate windows
    sed -i '/^layout_option=/c\layout_option=0' ${CONF_FILE}
    sed -i '/^swap_screen=/c\swap_screen=false' ${CONF_FILE}
    ;;
  1a)
    # Single Screen (TOP)
    sed -i '/^layout_option=/c\layout_option=1' ${CONF_FILE}
    sed -i '/^swap_screen=/c\swap_screen=false' ${CONF_FILE}
    ;;
  1b)
    # Single Screen (BOTTOM)
    sed -i '/^layout_option=/c\layout_option=1' ${CONF_FILE}
    sed -i '/^swap_screen=/c\swap_screen=true' ${CONF_FILE}
    ;;
  2)
    # Large Screen, Small Screen
    sed -i '/^layout_option=/c\layout_option=2' ${CONF_FILE}
    sed -i '/^swap_screen=/c\swap_screen=false' ${CONF_FILE}
    ;;
  3)
    # Side by Side
    sed -i '/^layout_option=/c\layout_option=3' ${CONF_FILE}
    sed -i '/^swap_screen=/c\swap_screen=false' ${CONF_FILE}
    ;;
  5)
    # Separate windows
    sed -i '/^layout_option=/c\layout_option=4' "${CONF_FILE}"
    sed -i '/^swap_screen=/c\swap_screen=false' "${CONF_FILE}"
    ;;
  *)
    if [ "${DEVICE_HAS_DUAL_SCREEN}" = "true" ]; then
      # Separate windows by default on dual-screen
      sed -i '/^layout_option=/c\layout_option=4' "${CONF_FILE}"
    else
      # Top / Bottom
      sed -i '/^layout_option=/c\layout_option=0' "${CONF_FILE}"
    fi
    sed -i '/^swap_screen=/c\swap_screen=false' "${CONF_FILE}"
    ;;
esac

# Swap screens: not with the single-screen layouts, which pick their screen themselves
case "${SLAYOUT}" in 1a|1b) ;; *) [ "${SWAP}" = "1" ] && sed -i '/^swap_screen=/c\swap_screen=true' ${CONF_FILE} ;; esac

# With separate windows the bottom screen goes on the second screen.
SCANOUT_LAYOUT=$(awk -F= '/^layout_option=/ {print $2; exit}' ${CONF_FILE})
case "${SCANOUT_LAYOUT}" in
  0) SCANOUT_W=400; SCANOUT_H=480 ;;  # top / bottom
  1) SCANOUT_W=400; SCANOUT_H=240; [ "${SLAYOUT}" = "1b" ] && SCANOUT_W=320 ;;
  2) SCANOUT_W=480; SCANOUT_H=240 ;;  # large screen beside a quarter-size one
  3) SCANOUT_W=720; SCANOUT_H=240 ;;  # side by side
  *) SCANOUT_W=400; SCANOUT_H=240 ;;  # separate windows: the top screen
esac
SCANOUT_W2=320; SCANOUT_H2=240
if [ "${SCANOUT_LAYOUT}" = "4" ] && grep -q '^swap_screen=true' ${CONF_FILE}; then   # the windows swap screens
  SCANOUT_W=320; SCANOUT_W2=400
fi
if [ "${ROTATE}" = "1" ]; then
  SCANOUT_T=${SCANOUT_W}; SCANOUT_W=${SCANOUT_H}; SCANOUT_H=${SCANOUT_T}
  SCANOUT_W2=240; SCANOUT_H2=320
fi
SCANOUT_SCALE=$(scanout_internal_scale "$(awk -F= '/^resolution_factor=/ {print $2; exit}' ${CONF_FILE})" "${SCANOUT_H}" 1 10)
sed -i "/^resolution_factor=/c\resolution_factor=${SCANOUT_SCALE}" ${CONF_FILE}
scanout_render_size "${SCANOUT_H}" "${SCANOUT_SCALE}" "${SCANOUT_W}:${SCANOUT_H}"
if [ "${SCANOUT_LAYOUT}" = "4" ] && [ "${DEVICE_HAS_DUAL_SCREEN}" = "true" ]; then
  scanout_render_size "${SCANOUT_H2}" "${SCANOUT_SCALE}" "${SCANOUT_W2}:${SCANOUT_H2}" second
fi

# Shader JIT (the CPU's vertex shaders, for draws that don't run on the GPU) - default to false, as ROCKNIX shipped it
sed -i '/^use_shader_jit\\default=/c\use_shader_jit\\default=false' ${CONF_FILE}

case "${SHADER_JIT}" in
  1) sed -i '/^use_shader_jit=/c\use_shader_jit=true' ${CONF_FILE};;
  *) sed -i '/^use_shader_jit=/c\use_shader_jit=false' ${CONF_FILE};;
esac

# Video Backend - default to Vulkan
sed -i '/^graphics_api\\default=/c\graphics_api\\default=false' ${CONF_FILE}

# Azahar RF is built without OpenGL (azahar-rf-sa): Vulkan, whatever the system's setting says
[ "${AZ}" = azahar-rf ] && RENDERER=2
case "${RENDERER}" in
  1) sed -i '/^graphics_api=/c\graphics_api=1' ${CONF_FILE};;
  *) sed -i '/^graphics_api=/c\graphics_api=2' ${CONF_FILE};;
esac

# Disable Right Eye Rendering - default to false
sed -i '/^disable_right_eye_render\\default=/c\disable_right_eye_render\\default=false' ${CONF_FILE}

case "${DISABLE_RIGHT_EYE_RENDER}" in
  1) sed -i '/^disable_right_eye_render=/c\disable_right_eye_render=true' ${CONF_FILE};;
  *) sed -i '/^disable_right_eye_render=/c\disable_right_eye_render=false' ${CONF_FILE};;
esac

# Simulate 3DS GPU Timings - default to false
sed -i '/^simulate_3ds_gpu_timings\\default=/c\simulate_3ds_gpu_timings\\default=false' ${CONF_FILE}

case "${SIMULATE_3DS_GPU_TIMINGS}" in
  1) sed -i '/^simulate_3ds_gpu_timings=/c\simulate_3ds_gpu_timings=true' ${CONF_FILE};;
  *) sed -i '/^simulate_3ds_gpu_timings=/c\simulate_3ds_gpu_timings=false' ${CONF_FILE};;
esac

# Simulate Headphones Plugged - default to false
sed -i '/^simulate_headphones_plugged\\default=/c\simulate_headphones_plugged\\default=false' ${CONF_FILE}

case "${SIMULATE_HEADPHONES_PLUGGED}" in
  1) sed -i '/^simulate_headphones_plugged=/c\simulate_headphones_plugged=true' ${CONF_FILE};;
  *) sed -i '/^simulate_headphones_plugged=/c\simulate_headphones_plugged=false' ${CONF_FILE};;
esac

# QT platform - some device / screen combinations need xcb
case ${HW_DEVICE} in
    SM8550|SM8250)
        [[ "${DEVICE_HAS_DUAL_SCREEN}" = "true" ]] && export QT_QPA_PLATFORM=xcb
    ;;
esac

rm -rf /storage/.local/share/${AZ}
ln -sf ${CONF_DIR} /storage/.local/share/${AZ}

# Run Azahar Emulator
if [ "${EMOUSE}" = "0" ]; then
  # Use base gptk file
  ${GPTOKEYB} ${AZ} -c ${CONF_DIR}/azahar.gptk &
else
  # Combine base gptk file with mouse control gptk file, inserting line break in between
  cat ${CONF_DIR}/azahar.gptk <(echo) ${CONF_DIR}/azahar_mouse_addon.gptk > /tmp/${AZ}.gptk
  ${GPTOKEYB} ${AZ} -c /tmp/${AZ}.gptk &
fi

# Force 60 Hz: the top screen at the bottom one's 60 Hz while the game runs. At 120 Hz Azahar's two vsynced windows
# (separate-windows layout) present out of step and the bottom screen redraws unevenly. Restored to Asgard's
# "Top screen refresh rate" afterwards.
FORCE60=$(get_setting force_60_hz "${PLATFORM}" "${GAME}")
[ "${FORCE60}" = "1" ] && swaymsg output DSI-2 mode 1080x1920@60Hz >/dev/null

${EMUPERF} /usr/bin/${AZ} "${1}"
[ "${FORCE60}" = "1" ] && swaymsg output DSI-2 mode "1080x1920@$(get_setting asgard.refresh | grep . || echo 120)Hz" >/dev/null
kill -9 $(pidof gptokeyb)
