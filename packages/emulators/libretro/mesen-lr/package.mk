# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="mesen-lr"
PKG_VERSION="db07fcfce64cb09e95b4c61bff39d94c457eeddb"
PKG_SHA256="3060a8dc05e27291a3c997a6f823c1969540e54eb7523489f5392a1b9f47a527"
PKG_LICENSE="GPL-3.0-or-later"
PKG_SITE="https://github.com/libretro/Mesen"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Mesen is a cross-platform NES/Famicom emulator for Windows & Linux built in C++ and C#."
PKG_TOOLCHAIN="make"

PKG_MAKE_OPTS_TARGET="-C Libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a Libretro/mesen_libretro.so ${INSTALL}/usr/lib/libretro
}
