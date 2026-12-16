# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="geolith-lr"
PKG_VERSION="b165a0dfbfcb3b048f6da3f61cbeab2cc57f9a43"
PKG_SHA256="1abc89ed277bd4b6307edf9987b9dcce5c6cea407859ff549ac21863d881c743"
PKG_LICENSE="BSD-3-Clause"
PKG_SITE="https://github.com/libretro/geolith-libretro"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Geolith is a highly accurate emulator for the Neo Geo AES, MVS, CD, and CDZ."
PKG_TOOLCHAIN="make"

PKG_MAKE_OPTS_TARGET="-C libretro platform=${DEVICE}"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a libretro/geolith_libretro.so ${INSTALL}/usr/lib/libretro
}
