# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="81-lr"
PKG_VERSION="23d3c04f6b0ad608a70a6a958aa2164952a35444"
PKG_SHA256="3deda1bb619d98c56d3e96d92408467136694981a0798028287316c66d213205"
PKG_LICENSE="GPL-3.0-or-later"
PKG_SITE="https://github.com/libretro/81-libretro"
PKG_URL="https://github.com/libretro/81-libretro/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="A port of the EightyOne ZX81 Emulator to libretro"

PKG_MAKE_OPTS_TARGET="-f Makefile.libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a 81_libretro.so ${INSTALL}/usr/lib/libretro
}
