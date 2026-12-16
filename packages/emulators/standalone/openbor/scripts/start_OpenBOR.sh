#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2019-present Shanti Gilbert (https://github.com/shantigilbert)
# Copyright (C) 2021-present 351ELEC (https://github.com/351ELEC)
# Copyright (C) 2023 JELOS (https://github.com/JustEnoughLinuxOS)

. /etc/profile

set_kill set "-9 OpenBOR"

# OpenBOR only works with Pak files, if you have an extracted game you will need to create a pak first.

pakname=$(basename "$1")
pakname="${pakname%.*}"

CONFIGDIR="/storage/openbor"
PAKS="${CONFIGDIR}/Paks"
SAVES="${CONFIGDIR}/Saves"

# Make sure the folders exists
  mkdir -p "${CONFIGDIR}"
  mkdir -p "${PAKS}"
  mkdir -p "${SAVES}"

# Check if master.cfg exists
  if [ ! -f "${CONFIGDIR}/master.cfg" ]; then
    cp -f "/usr/config/openbor/master.cfg" "${CONFIGDIR}/"
  fi

# OpenBOR v7533 added an int (fpslimit) after vsync in its settings file, and reads a
# 320-byte file from older builds with every later field shifted (OpenGL scale becomes ~0).
# Insert it (on, the engine's default) into old files before the engine reads them.
  for cfg in "${CONFIGDIR}/master.cfg" "${SAVES}"/*.cfg; do
    [ -f "${cfg}" ] && [ ! -L "${cfg}" ] || continue
    [ "$(stat -c %s "${cfg}")" = 320 ] || continue
    [ "$(od -An -tx4 -N4 "${cfg}" | tr -d ' ')" = 00033748 ] || continue
    { head -c 308 "${cfg}"; printf '\001\000\000\000'; tail -c +309 "${cfg}"; } > "${cfg}.new" && mv -f "${cfg}.new" "${cfg}"
  done

# Clear PAKS folder to avoid getting the launcher on next run
  rm -rf ${PAKS}/*

# make a symlink to the pak
  ln -sf "$1" "${PAKS}"

# only create symlink to master.cfg if its the first time running the pak
  if [ ! -f "${SAVES}/${pakname}.cfg" ]; then
    ln -sf "${CONFIGDIR}/master.cfg" "${SAVES}/${pakname}.cfg"
  fi

# We start the fake keyboard
  gptokeyb openbor &

# Run OpenBOR in the config folder
  cd "${CONFIGDIR}"
  OpenBOR

# We stop the fake keyboard
  killall gptokeyb &
