# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="snes9x2002-lr"
PKG_VERSION="42779d0fae5da7cb66a5fef21f504a079078d91a"
PKG_SHA256="b108e7d1e1bf2424cf703b03c67c5f96a27e0e6bb9d8128329103b4a963796e4"
PKG_LICENSE="Non-commercial"
PKG_SITE="https://github.com/libretro/snes9x2002"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Snes9x 2002."

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a snes9x2002_libretro.so ${INSTALL}/usr/lib/libretro
}
