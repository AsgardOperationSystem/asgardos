# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="virtualjaguar-lr"
PKG_VERSION="cf21e71681b244439e17762811c52b12cd534c64"
PKG_SHA256="11dd5c21fc7c959f6b0541824f606b22097d5b48376360b619d74394bd13041c"
PKG_LICENSE="GPL-3.0-or-later"
PKG_SITE="https://github.com/libretro/virtualjaguar-libretro"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Port of Virtual Jaguar to Libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a virtualjaguar_libretro.so ${INSTALL}/usr/lib/libretro
}
