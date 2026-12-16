# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="freeintv-lr"
PKG_VERSION="73d7dc863e0cadc798c0cdf110901dd0a0ed8c36"
PKG_SHA256="3edccf9dd0892f76fa2caee4877d3dbea102b0f7f6e4a2c502c927b10d4ad796"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/FreeIntv"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="FreeIntv is a libretro emulation core for the Mattel Intellivision."

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a freeintv_libretro.so ${INSTALL}/usr/lib/libretro
}
