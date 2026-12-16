# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="atari800-lr"
PKG_VERSION="05debffb99f6c6dd51ba5206c08614bcda280762"
PKG_SHA256="d3e51c7489a45244527a2bcc77494fef5e32c9ee728956c2c423799c3a2c47a1"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/libretro-atari800"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="atari800 3.1.0 for libretro/libco WIP"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a atari800_libretro.so ${INSTALL}/usr/lib/libretro
}
