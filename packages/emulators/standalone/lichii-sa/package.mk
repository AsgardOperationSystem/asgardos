# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026-present Asgard OS

PKG_NAME="lichii-sa"
PKG_VERSION="39bcd3604d6e1949244e12ce04cbbdb67a809b92" # nx2 of 2026-12-07 (after release build-457)
PKG_LICENSE="GPL-3.0-or-later"
PKG_SITE="https://github.com/AsgardOperationSystem/Lichii"   # our fork of github.com/zortos293/Lichii
PKG_URL="${PKG_SITE}.git"
PKG_DEPENDS_TARGET="toolchain glslang:host ffmpeg SDL3 boost zlib libusb zstd lz4 openssl opus libfmt nlohmann-json \
                    spirv-tools spirv-headers vulkan-headers enet libzip qt6 ${VULKAN}"
PKG_LONGDESC="Lichii - experimental Nintendo Switch and Switch 2 emulator (an Eden fork); NCE runs game code natively on arm64"

# Built like eden-sa (Lichii is an Eden fork: same CMake options, renamed YUZU_ -> LICHII_): the Qt frontend.
# Not eden-cli: it refuses to start until the Qt frontend has resolved its profile import (README).
# ENABLE_WERROR off: Lichii's own code isn't built with GCC upstream (Linux release builds also use GCC, but the
# toolchain here is newer); warnings stay warnings.
PKG_CMAKE_OPTS_TARGET="-DCMAKE_BUILD_TYPE=Release \
                       -DENABLE_WERROR=OFF \
                       -DVulkanHeaders_FORCE_BUNDLED=ON \
                       -DENABLE_QT=ON \
                       -DENABLE_QT_TRANSLATION=OFF \
                       -DENABLE_UPDATE_CHECKER=OFF \
                       -DENABLE_WEB_SERVICE=OFF \
                       -DUSE_DISCORD_PRESENCE=OFF \
                       -DLICHII_USE_QT_WEB_ENGINE=OFF \
                       -DLICHII_USE_QT_MULTIMEDIA=OFF \
                       -DLICHII_USE_BUNDLED_QT=OFF \
                       -DLICHII_USE_BUNDLED_SDL3=OFF \
                       -DLICHII_USE_BUNDLED_FFMPEG=OFF \
                       -DLICHII_CMD=OFF \
                       -DLICHII_ROOM=OFF \
                       -DLICHII_ROOM_STANDALONE=OFF \
                       -DLICHII_TESTS=OFF \
                       -DBUILD_TESTING=OFF \
                       -DLICHII_DISABLE_LLVM=ON"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/bin
    cp -a ${PKG_BUILD}/.${TARGET_NAME}/bin/lichii ${INSTALL}/usr/bin
    cp -a ${PKG_DIR}/scripts/start_lichii.sh ${INSTALL}/usr/bin

  mkdir -p ${INSTALL}/usr/config/lichii
    cp -a ${PKG_DIR}/config/* ${INSTALL}/usr/config/lichii
}
