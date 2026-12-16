# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="prboom-lr"
PKG_VERSION="ab781e69a8bdb1e8b086df960b09a786f69850f1"
PKG_SHA256="e22ff0daac2a70989b762a6b7e34f8cccaf6ee3c38e3605fddf5ddb786b1f66c"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/libretro-prboom"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="libretro implementation of Doom"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a prboom_libretro.so ${INSTALL}/usr/lib/libretro/prboom_libretro.so
}
