# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="core-info"
PKG_VERSION="949b1ff9db5ff6790e78c874c6a16dbe5cf3bb21"
PKG_SHA256="8db23e6f4e05a506dd48972d6d1ef4fcaa69d6f5eded1f77797beac297fd24b1"
PKG_LICENSE="MIT"
PKG_SITE="https://github.com/libretro/libretro-core-info"
PKG_URL="https://github.com/libretro/libretro-core-info/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Mirror of libretro's core info files"
PKG_TOOLCHAIN="manual"

makeinstall_target() {
  ${TOOLCHAIN}/bin/rename mednafen beetle ${PKG_BUILD}/*.info

  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a ${PKG_BUILD}/*.info ${INSTALL}/usr/lib/libretro/
    cp -a ${PKG_BUILD}/pcsx_rearmed_libretro.info ${INSTALL}/usr/lib/libretro/pcsx_rearmed32_libretro.info
    cp -a ${PKG_BUILD}/flycast_libretro.info ${INSTALL}/usr/lib/libretro/flycast2021_libretro.info
}
