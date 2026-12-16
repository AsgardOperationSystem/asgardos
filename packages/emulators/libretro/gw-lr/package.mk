# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="gw-lr"
PKG_VERSION="864cffd1a73acfecc79c9e9daec9f45d71b44efd"
PKG_SHA256="b86982c045d75c613d495898a2b23410531aeedb7d498cb88d69590ee7aae8d0"
PKG_LICENSE="Zlib"
PKG_SITE="https://github.com/libretro/gw-libretro"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="A libretro core for Game & Watch simulators "

PKG_MAKE_OPTS_TARGET="-f Makefile.libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a gw_libretro.so ${INSTALL}/usr/lib/libretro
}
