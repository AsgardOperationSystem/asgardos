# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="tyrquake-lr"
PKG_VERSION="956701d7ddddeb57f3ace660482c053c78c07418"
PKG_SHA256="606537cb9ded4b38da95062cd5ed0c6fb228c34c170346b958733f5ec0da01d2"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/tyrquake"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Libretro port of Tyrquake (Quake 1 engine)"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a tyrquake_libretro.so ${INSTALL}/usr/lib/libretro
}
