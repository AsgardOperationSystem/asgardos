# SPDX-License-Identifier: GPL-2.0
# Firefox ESR: Mozilla's official linux-aarch64 build (every library it needs is already in the image: GTK3, NSS, EGL).

PKG_NAME="firefox"
PKG_VERSION="153.9.0esr"
PKG_SHA256="87a3d06b0737258f1722ec0453897a5a375ecd69f76aa0cee119e49b400dfdc4"
PKG_LICENSE="MPL-2.0"
PKG_SITE="https://www.mozilla.org/firefox/enterprise/"
PKG_URL="https://ftp.mozilla.org/pub/firefox/releases/${PKG_VERSION}/linux-aarch64/en-US/firefox-${PKG_VERSION}.tar.xz"
PKG_SOURCE_DIR="firefox"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Firefox ESR web browser"
PKG_TOOLCHAIN="manual"
PKG_BUILD_FLAGS="-strip"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/lib ${INSTALL}/usr/bin
  cp -a ${PKG_BUILD}/. ${INSTALL}/usr/lib/firefox/
  cp ${PKG_DIR}/sources/asgard-prefs.js ${INSTALL}/usr/lib/firefox/defaults/pref/
  cp ${PKG_DIR}/sources/start_firefox.sh ${INSTALL}/usr/bin/
  chmod 0755 ${INSTALL}/usr/bin/start_firefox.sh
}
