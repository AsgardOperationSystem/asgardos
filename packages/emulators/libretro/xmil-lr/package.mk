# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="xmil-lr"
PKG_VERSION="b04001664e6f2620e04bc5408b3decda4a185f54"
PKG_SHA256="1c85534afc4406ef8afa41738ba6d323479ea01165ab9e5f3da4bb8ae8df1768"
PKG_LICENSE="BSD-3-Clause"
PKG_SITE="https://github.com/libretro/xmil-libretro"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Libretro port of X Millennium Sharp X1 emulator"
PKG_TOOLCHAIN="make"

PKG_MAKE_OPTS_TARGET="-C libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a ${PKG_BUILD}/libretro/x1_libretro.so ${INSTALL}/usr/lib/libretro
}
