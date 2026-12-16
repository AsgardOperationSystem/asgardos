# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="scummvm-lr"
PKG_VERSION="9ca99835452ed8a1c2ef22d6e30a4795e5417877"
PKG_SHA256="8c465cf6cfbb41fd8ec1b882ee8b45a5e7ac7bc2d45db6beec983391ea3861e4"
PKG_LICENSE="GPL-3.0-or-later"
PKG_SITE="https://github.com/libretro/scummvm"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="ScummVM with libretro backend."
PKG_TOOLCHAIN="make"
PKG_BUILD_FLAGS="-lto"

PKG_MAKE_OPTS_TARGET="-C ../backends/platform/libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a ../backends/platform/libretro/scummvm_libretro.so ${INSTALL}/usr/lib/libretro
}
