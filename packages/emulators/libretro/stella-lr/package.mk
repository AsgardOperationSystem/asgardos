# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="stella-lr"
PKG_VERSION="d3b63f664e7a9ea77f19bd7d568ac2fef88d0137"
PKG_SHA256="c8b0c8c715ea6ecf9b2743473e3528814199a0d5b8e0e4e5420188036a99ac31"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/stella-emu/stella"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Port of Stella to libretro."
PKG_TOOLCHAIN="make"

case ${TARGET_ARCH} in
  aarch64) PKG_MAKE_OPTS_TARGET=" -C ../src/os/libretro platform=aarch64" ;;
  *) PKG_MAKE_OPTS_TARGET=" -C ../src/os/libretro" ;;
esac

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a ../src/os/libretro/stella_libretro.so ${INSTALL}/usr/lib/libretro
}

