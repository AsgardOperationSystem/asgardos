# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="duckstation-sa"
PKG_VERSION="0.1-13173"
PKG_LICENSE="CC-BY-NC-ND-4.0"
PKG_SITE="https://github.com/stenzek/duckstation"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Fast PlayStation 1 emulator for x86-64/AArch32/AArch64 "
PKG_TOOLCHAIN="manual"
# Upstream ships the Linux AppImages only on the rolling "latest" release (the numbered tags have none):
# PKG_VERSION is the build that release held (0.1-13173, commit ada6260514), PKG_SHA256 pins that file.

case ${TARGET_ARCH} in
  x86_64)
    PKG_URL="${PKG_SITE}/releases/download/latest/DuckStation-x64.AppImage"
    PKG_SHA256="eacdc8677bf22897645f2969c97f1411da577d7117fd634fc2824b13926f8026"
    ;;
  aarch64)
    PKG_URL="${PKG_SITE}/releases/download/latest/DuckStation-arm64.AppImage"
    PKG_SHA256="a2aeaf3ee14d2318e381d91fd2e5a191e49de56ae96350a89c8345d827267151"
    ;;
esac

makeinstall_target() {
  # Redefine strip or the AppImage will be stripped rendering it unusable.
  export STRIP=true

  mkdir -p ${INSTALL}/usr/bin
    cp -a ${PKG_BUILD}/${PKG_NAME}-${PKG_VERSION}.AppImage ${INSTALL}/usr/bin/duckstation-sa
    chmod 0755 ${INSTALL}/usr/bin/duckstation-sa
    cp -a ${PKG_DIR}/scripts/* ${INSTALL}/usr/bin

  mkdir -p ${INSTALL}/usr/config/duckstation
    cp -a ${PKG_DIR}/config/${DEVICE}/* ${INSTALL}/usr/config/duckstation

  mkdir -p ${INSTALL}/usr/config/modules
    cp -a ${PKG_DIR}/sources/"Start Duckstation.sh" ${INSTALL}/usr/config/modules
}
