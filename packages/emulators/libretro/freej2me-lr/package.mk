# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="freej2me-lr"
PKG_VERSION="1.53"
PKG_SHA256="e161d361c10cef79129cad8aa7e49a01129a6fb2aa04af96d03945983cac301e"
PKG_SITE="https://github.com/TASEmulators/freej2me-plus"
PKG_URL="${PKG_SITE}/archive/refs/tags/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain apache-ant:host libXtst"
PKG_LONGDESC="J2ME emulator with libretro and AWT frontends, it aims to run on basically anything that can run a Java VM."
PKG_TOOLCHAIN="make"

PKG_MAKE_OPTS_TARGET="-C src/libretro"

pre_configure_target() {
  # build.xml asks for Java 1.5, which the build's JDK no longer compiles: Java 8, the oldest it does
  ${TOOLCHAIN}/bin/ant -Dsource.version=1.8 -Dtarget.version=1.8
}

makeinstall_target() {
  # 1.53 names the core freej2me_plus; installed under the old name, which the j2me system's core (freej2me) loads
  mkdir -p ${INSTALL}/usr/lib/libretro
    cp -a ${PKG_BUILD}/src/libretro/freej2me_plus_libretro.so ${INSTALL}/usr/lib/libretro/freej2me_libretro.so

  mkdir -p ${INSTALL}/usr/config/game/freej2me
    cp -a ${PKG_BUILD}/build/freej2me_plus-lr.jar ${INSTALL}/usr/config/game/freej2me

  mkdir -p ${INSTALL}/usr/bin
    cp -a ${PKG_DIR}/scripts/freej2me.sh ${INSTALL}/usr/bin
}
