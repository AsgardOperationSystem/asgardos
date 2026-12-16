# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="snes9x2010-lr"
PKG_VERSION="7ed573616f6d2048634d9408d73b201fe51c0cb7"
PKG_SHA256="fd0678dcb2de58881087fdeb2cc94cc132b8b0e276b265367f9115e987ff2ea7"
PKG_LICENSE="Non-commercial"
PKG_SITE="https://github.com/libretro/snes9x2010"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Snes9x 2010."

PKG_MAKE_OPTS_TARGET="-f Makefile.libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a snes9x2010_libretro.so ${INSTALL}/usr/lib/libretro
}
