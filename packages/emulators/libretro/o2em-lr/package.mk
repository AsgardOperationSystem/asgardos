# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="o2em-lr"
PKG_VERSION="14629e951febf3ff15d3ecb47cc8b4d010e8f535"
PKG_SHA256="8c2616ec3c6dd8778f6b7f1b17365db1568c5a5836c2c9ada288e2a1a0c2c09f"
PKG_LICENSE="Artistic-2.0"
PKG_SITE="https://github.com/libretro/libretro-o2em"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Port of O2EM to the libretro API, an Odyssey 2 / VideoPac emulator."

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a o2em_libretro.so ${INSTALL}/usr/lib/libretro
}
