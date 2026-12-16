# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="openbor"
PKG_VERSION="5c8261444de6b61f8e2ce6e79e3d86a2949e55bd" # tag v7533
PKG_SITE="https://github.com/DCurrent/openbor"
PKG_URL="${PKG_SITE}.git"
PKG_DEPENDS_TARGET="toolchain SDL2 SDL2_gfx libogg libvorbisidec libvpx libpng"
PKG_LONGDESC="OpenBOR is the ultimate 2D side scrolling engine for beat em' ups, shooters, and more!"
PKG_TOOLCHAIN="make"

post_unpack() {
  sed -i "s|-Werror||g" ${PKG_BUILD}/engine/Makefile
}

pre_make_target() {
  PKG_MAKE_OPTS_TARGET="BUILD_LINUX_${ARCH}=1 -C ${PKG_BUILD}/engine SDKPATH=${SYSROOT_PREFIX} PREFIX=${TARGET_NAME}"

  cd ${PKG_BUILD}/engine
    bash ./version.sh  # v7533 ships it without the executable bit
}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/bin
    cp -a OpenBOR ${INSTALL}/usr/bin/OpenBOR
    cp -a ${PKG_DIR}/scripts/start_OpenBOR.sh ${INSTALL}/usr/bin

  mkdir -p ${INSTALL}/usr/config/openbor
    cp -a ${PKG_DIR}/config/* ${INSTALL}/usr/config/openbor
}
