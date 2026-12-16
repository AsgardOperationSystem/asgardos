# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="mupen64plus-sa-audio-sdl"
PKG_VERSION="6c2c3f8ae10b7f0f6dfe06f45ca7ca598a6b659a" # tag 2.6.0
PKG_SHA256="c8b949944d63420dca2c20b353ac5894997f6b1413657a52c5d56bb6c04cf29d"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/mupen64plus/mupen64plus-audio-sdl"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain libpng SDL2 SDL2_net zlib freetype nasm:host mupen64plus-sa-core"
PKG_DEPENDS_UNPACK="mupen64plus-sa-core"
PKG_LONGDESC="Mupen64Plus Standalone Audio SDL"
PKG_TOOLCHAIN="manual"

PKG_DEPENDS_TARGET+=" mupen64plus-sa-simplecore"
PKG_DEPENDS_UNPACK+=" mupen64plus-sa-simplecore"

case ${OPENGL} in
  no)
    PKG_DEPENDS_TARGET+=" ${OPENGLES}"
    export USE_GLES=1
    ;;
  *)
    PKG_DEPENDS_TARGET+=" ${OPENGL} glu libglvnd"
    export USE_GLES=0
    ;;
esac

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
  make -C projects/unix all NO_SRC=1 ${PKG_MAKE_OPTS_TARGET}
  cp -a ${PKG_BUILD}/projects/unix/mupen64plus-audio-sdl.so ${PKG_BUILD}/projects/unix/mupen64plus-audio-sdl-base.so

}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/local/lib/mupen64plus
    install -m 0644 ${PKG_BUILD}/projects/unix/mupen64plus-audio-sdl-base.so ${INSTALL}/usr/local/lib/mupen64plus/mupen64plus-audio-sdl.so
    if [ -e "${PKG_BUILD}/projects/unix/mupen64plus-audio-sdl-simple.so" ]; then
      install -m 0644 ${PKG_BUILD}/projects/unix/mupen64plus-audio-sdl-simple.so ${INSTALL}/usr/local/lib/mupen64plus
    fi
}

