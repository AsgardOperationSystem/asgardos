# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="b2-lr"
PKG_VERSION="13a9eb9d3c1edf84c0af79f009050a3a9a3a0a09"
PKG_SHA256="ad3c7cbf2d292a989a976ab001b0c7c23784e58d57a97c2296b18d0f3a277670"
PKG_LICENSE="GPL-3.0-only"
PKG_SITE="https://github.com/zoltanvb/b2-libretro"
PKG_URL="https://github.com/zoltanvb/b2-libretro/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Adaptation of Tom Seddon's b2 emulator for BBC Micro"
PKG_TOOLCHAIN="make"

make_target() {
  cd ${PKG_BUILD}/src/libretro
  make -j$(getconf _NPROCESSORS_ONLN) clean
  make -j$(getconf _NPROCESSORS_ONLN)
}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a b2_libretro.so ${INSTALL}/usr/lib/libretro
}
