# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="fceumm-lr"
PKG_VERSION="fb919fb6fa881aaa6279b765d480220579e5c606"
PKG_SHA256="2e4c1dd61f20d5686d1dc6f7484ff7bad1e8140c5b17254b59c846e908f689a2"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/libretro-fceumm"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Port of FCEUmm / FCEUX to Libretro."

PKG_MAKE_OPTS_TARGET="-f Makefile.libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a fceumm_libretro.so ${INSTALL}/usr/lib/libretro
}
