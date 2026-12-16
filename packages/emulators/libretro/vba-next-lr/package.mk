# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="vba-next-lr"
PKG_VERSION="3368846492beb2632d8d6b013582abb3b720689e"
PKG_SHA256="036b3275cbe27af4f6f34972190dfa11729c4695155f38158cd6da6b29a121d6"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/vba-next"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Optimized port of VBA-M to Libretro."

PKG_MAKE_OPTS_TARGET="-f Makefile.libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a vba_next_libretro.so ${INSTALL}/usr/lib/libretro
}
