# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="cap32-lr"
PKG_VERSION="53ad3c3757fb8a7db1e77188248414be21ae20a0"
PKG_SHA256="a7e59fc052020909e0048d29008093d7bdf66f3ae69fe3dedce3abf94fba6959"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/libretro-cap32"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="caprice32 4.2.0 libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a cap32_libretro.so ${INSTALL}/usr/lib/libretro
}
