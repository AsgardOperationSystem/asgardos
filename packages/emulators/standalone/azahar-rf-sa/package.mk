# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026-present Asgard OS

PKG_NAME="azahar-rf-sa"
PKG_VERSION="b36570a5ad88ab60a60714a3f1634e0df85a6371" # branch experimental, tag b36570a5a-rc
PKG_LICENSE="GPL-3.0-or-later"
PKG_SITE="https://github.com/rfandango/azahar-rf"
PKG_URL="${PKG_SITE}.git"
PKG_DEPENDS_TARGET="toolchain ffmpeg mesa SDL2 boost zlib libusb zstd control-gen spirv-tools qt6"
PKG_LONGDESC="Azahar RF - an Azahar fork for Adreno GPUs: built-in 60/120 FPS and 16:9 mods, stand-in shaders, upscaling"
# Its start script hands over to Azahar's (start_azahar.sh, with AZAHAR_NAME=azahar-rf). azahar-sa isn't in the image
# (fac2007994), so this package installs that script from azahar-sa's directory, as it does azahar-sa's common config.

if [ "${VULKAN_SUPPORT}" = "yes" ]; then
  PKG_DEPENDS_TARGET+=" ${VULKAN}"
fi

# Vulkan only: the fork reworked the texture cache for Vulkan (Android's only renderer) and its OpenGL renderer no longer
# compiles (TextureRuntime lacks InvalidateStaging, RelayoutTextures...).
PKG_CMAKE_OPTS_TARGET+=" -DENABLE_OPENGL=OFF \
                         -DENABLE_QT=ON \
                         -DENABLE_QT_TRANSLATION=OFF \
                         -DENABLE_ROOM=OFF \
                         -DENABLE_SDL2=ON \
                         -DENABLE_TESTS=OFF \
                         -DENABLE_VULKAN=ON \
                         -DUSE_DISCORD_PRESENCE=OFF"

pre_configure_target() {
  export CXXFLAGS="${CXXFLAGS} -fpch-preprocess"   # with the space: glued on, it ate -DNDEBUG (-DNDEBUG-fpch-preprocess)
  export CFLAGS="${CFLAGS} -Wno-error=incompatible-pointer-types"
}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/bin
    # its own name, so it runs beside Azahar and Home tells them apart (kill data, pause)
    cp -a ${PKG_BUILD}/.${TARGET_NAME}/bin/Release/azahar ${INSTALL}/usr/bin/azahar-rf
    cp -a ${PKG_DIR}/scripts/start_azahar-rf.sh ${INSTALL}/usr/bin
    cp -a ${PKG_DIR}/../azahar-sa/scripts/start_azahar.sh ${INSTALL}/usr/bin

  mkdir -p ${INSTALL}/usr/config/azahar-rf
    cp -a ${PKG_DIR}/../azahar-sa/config/common/* ${INSTALL}/usr/config/azahar-rf
    cp -a ${PKG_DIR}/config/${DEVICE}/* ${INSTALL}/usr/config/azahar-rf

  # The built-in mods (Android ships them as assets): patch 0005 points the core here
  mkdir -p ${INSTALL}/usr/share/azahar-rf
    cp -a ${PKG_BUILD}/src/android/app/src/main/assets/bundled_mods ${INSTALL}/usr/share/azahar-rf/
}
