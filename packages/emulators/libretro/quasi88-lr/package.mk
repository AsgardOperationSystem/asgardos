# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="quasi88-lr"
PKG_VERSION="f1a4c794db12206c8b399e95b3a4285ca3a05443"
PKG_SHA256="8ff232d82dd12d44d4e39cd6e334c721f252bdd0011bce65484037aa8ceecde0"
PKG_LICENSE="BSD-3-Clause"
PKG_SITE="https://github.com/libretro/quasi88-libretro"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="A port of QUASI88, a PC-8800 series emulator by Showzoh Fukunaga, to the libretro API"

pre_configure_target() {
  CFLAGS="${CFLAGS} -std=gnu17"
}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a quasi88_libretro.so ${INSTALL}/usr/lib/libretro
}
