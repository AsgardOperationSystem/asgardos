# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="same_cdi-lr"
PKG_VERSION="5c1e80d85b26d0ef91ab279a290a5dd07a2dc0ef"
PKG_SHA256="713da528d7ed99a0bef0ed66889c979549303d33ffe35aabc48f47186d22cb4f"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/same_cdi"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="SAME_CDI is a Single Arcade/Machine Emulator for libretro"
PKG_TOOLCHAIN="make"

# Upstream replaced the GENie/MAME build with a plain Makefile.libretro that
# uses libretro-common's own FLAC, LZMA and zstd decoders: no genie.lua to patch,
# no system libraries, no cross-compile overrides.
make_target() {
  make -f Makefile.libretro platform=unix CC="${CC}" CXX="${CXX}" AR="${AR}"
}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a same_cdi_libretro.so ${INSTALL}/usr/lib/libretro
}
