# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="mupen64plus-sa-input-sdl"
PKG_VERSION="f2ca3839415d45a547f79d21177dfe15a0ce6d8c" # tag 2.6.0
PKG_SHA256="9423d5036b4bdda1f9effba073e5d630985618cb335167e89166a4ebc574e204"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/mupen64plus/mupen64plus-input-sdl"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain libpng SDL2 SDL2_net zlib freetype nasm:host mupen64plus-sa-core"
PKG_DEPENDS_UNPACK="mupen64plus-sa-core"
PKG_LONGDESC="Mupen64Plus Standalone Input SDL"
PKG_TOOLCHAIN="manual"

PKG_DEPENDS_TARGET+=" mupen64plus-sa-simplecore"
PKG_DEPENDS_UNPACK+=" mupen64plus-sa-simplecore"

PKG_DEPENDS_TARGET+=" ${OPENGLES}"
export USE_GLES=1

post_unpack() {
  sed -i 's/\-O[23]/-Ofast/' ${PKG_BUILD}/projects/unix/Makefile
}

configure_target() {
  export HOST_CPU=${TARGET_ARCH} \
         NEW_DYNAREC=1 \
         VFP_HARD=1 \
         V=1 \
         VC=0 \
         OSD=0

  export BINUTILS="$(get_build_dir binutils)/.${TARGET_NAME}"
  export SDL_CFLAGS="-I${SYSROOT_PREFIX}/usr/include/SDL2 -pthread -D_REENTRANT"
  export SDL_LDLIBS="-lSDL2_net -lSDL2"
  export CROSS_COMPILE="${TARGET_PREFIX}"
  export APIDIR=$(get_build_dir mupen64plus-sa-core)/src/api
}

make_target() {
  make -C projects/unix clean
  make -C projects/unix all ${PKG_MAKE_OPTS_TARGET}
  cp -a ${PKG_BUILD}/projects/unix/mupen64plus-input-sdl.so ${PKG_BUILD}/projects/unix/mupen64plus-input-sdl-base.so

  export APIDIR=$(get_build_dir mupen64plus-sa-simplecore)/src/api
  make -C projects/unix all ${PKG_MAKE_OPTS_TARGET}
  cp -a ${PKG_BUILD}/projects/unix/mupen64plus-input-sdl.so ${PKG_BUILD}/projects/unix/mupen64plus-input-sdl-simple.so
}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/local/lib/mupen64plus
    install -m 0644 ${PKG_BUILD}/projects/unix/mupen64plus-input-sdl-base.so ${INSTALL}/usr/local/lib/mupen64plus/mupen64plus-input-sdl.so
    if [ -e "${PKG_BUILD}/projects/unix/mupen64plus-input-sdl-simple.so" ]; then
      install -m 0644 ${PKG_BUILD}/projects/unix/mupen64plus-input-sdl-simple.so ${INSTALL}/usr/local/lib/mupen64plus
    fi

  mkdir -p ${INSTALL}/usr/local/share/mupen64plus
    cp -a ${PKG_DIR}/config/${DEVICE}/* ${INSTALL}/usr/local/share/mupen64plus
}
