# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="dosbox-pure-lr"
PKG_VERSION="34362414999c5cf55e1481d93c3332d460df539d"
PKG_SHA256="50dc19b2e2362b5dde39456105a405bc5b33093344c6329f738dc17ddc1df8ae"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://codeberg.org/schelling/dosbox-pure"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="A port of DOSBox to libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a dosbox_pure_libretro.so ${INSTALL}/usr/lib/libretro
}
