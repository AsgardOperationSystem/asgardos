# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="bluemsx-lr"
PKG_VERSION="75de53a3c851e1e951f09add6b59314cdf06b46b"
PKG_SHA256="23ce53f09acdda4d0bdccb244ee098d1ba42ad0c021e67cce47d0968c8a4f9c5"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/blueMSX-libretro"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Port of blueMSX to the libretro API."

PKG_MAKE_OPTS_TARGET="-f Makefile.libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a bluemsx_libretro.so ${INSTALL}/usr/lib/libretro
}
