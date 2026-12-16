# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="mgba-lr"
PKG_VERSION="0756cfb071bf1031b60777cfa02efa360a015c32"
PKG_SHA256="c4364e8f998c265d6af75362185ffb55cd2903aa2b951d86e2bee8b0d21034f8"
PKG_LICENSE="MPL-2.0"
PKG_SITE="https://github.com/libretro/mgba"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="mGBA Game Boy Advance Emulator"

PKG_CMAKE_OPTS_TARGET="-DLIBMGBA_ONLY=ON -DBUILD_LIBRETRO=ON"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a mgba_libretro.so ${INSTALL}/usr/lib/libretro
}
