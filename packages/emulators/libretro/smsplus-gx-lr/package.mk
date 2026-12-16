# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="smsplus-gx-lr"
PKG_VERSION="ebb3fe198834b655162aed6a58cba270ff3de508"
PKG_SHA256="b8dc181c989a6455da1ab9bb0f884e3fb2f4508e685f4dd36e9228170c75c157"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/smsplus-gx"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="SMS Plus GX is an enhanced version"

PKG_MAKE_OPTS_TARGET="-f Makefile.libretro"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a smsplus_libretro.so ${INSTALL}/usr/lib/libretro
}
