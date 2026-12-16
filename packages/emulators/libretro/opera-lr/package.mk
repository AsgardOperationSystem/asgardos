# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="opera-lr"
PKG_VERSION="973f5dd1b9a85b9631c837c3de91bfac976487c7"
PKG_SHA256="fc520360d3c28603250dba5a470384861842972c93c95d64d63cdb41914188dd"
PKG_LICENSE="LGPL with additional notes"
PKG_SITE="https://github.com/libretro/opera-libretro"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Port of 4DO/libfreedo to libretro."

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a opera_libretro.so ${INSTALL}/usr/lib/libretro
}
