# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="puae2021-lr"
PKG_VERSION="cf9ae8b26fdb9a8c81f49cb4cc2345df9e758c53"
PKG_SHA256="876ff0b2041b2fee6ba4ad3d3e56a2cfc11e349a2e4b4d2a54ed7f43d3f683c3"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/libretro-uae"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="PUAE 2021 libretro port of UAE"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a puae_libretro.so ${INSTALL}/usr/lib/libretro/puae2021_libretro.so
}
