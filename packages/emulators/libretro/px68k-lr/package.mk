# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="px68k-lr"
PKG_VERSION="d61c37ba7d744137642d0f871fd2296ac3337527"
PKG_SHA256="42f669e8c4f459e6fc18bce1657ccaa0018dcabef04d89cc45a8f26f2b6f50ea"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/px68k-libretro"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Portable SHARP X68000 Emulator for PSP, Android and other platforms"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a px68k_libretro.so ${INSTALL}/usr/lib/libretro
}
