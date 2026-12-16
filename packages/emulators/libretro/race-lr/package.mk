# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="race-lr"
PKG_VERSION="c660d9ab5aafb47aefff90182ca90d319ad9b077"
PKG_SHA256="3c4b95c6873cf1729ba6bbf0f6799e6241d9df84cdbfd2f8047b065c5aa1aa11"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/RACE"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="This is the RACE NGPC emulator modified by theelf to run on the PSP."

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a race_libretro.so ${INSTALL}/usr/lib/libretro
}
