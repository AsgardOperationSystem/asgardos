# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="gpsp-lr"
PKG_VERSION="6d362f608b1ea758062c8a0720f921946229ecf6"
PKG_SHA256="d2490f62f170bc2e5bf6861fd2a93ae8a335a6adc34766a626736caabfc6bf74"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/libretro/gpsp"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="gameplaySP is a Gameboy Advance emulator for Playstation Portable"

make_target() {
  if [ "${ARCH}" = "arm" ]; then
    make platform=${DEVICE}
  else
    :
  fi
}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib/libretro
    if [ "${ARCH}" = "aarch64" ]; then
      cp -a ${BUILD_ROOT}/${BUILD_BASE}-${DEVICE}.arm/install_pkg/gpsp-*/usr/lib/libretro/gpsp_libretro.so ${INSTALL}/usr/lib/libretro
    else
      cp -a ${PKG_BUILD}/gpsp_libretro.so ${INSTALL}/usr/lib/libretro
    fi
}
