# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2025-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="asgardos-touchscreen-keyboard"
PKG_VERSION="v0.17"
PKG_SHA256="e3f82302367cdacf7a0c59d6d1bb4f5140083da1b3083da7c835dab0c250034c"
PKG_LICENSE="GPLv3"
PKG_SITE="https://github.com/jjsullivan5196/wvkbd"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_LONGDESC="wvkbd - On-screen keyboard for wlroots that sucks less"
PKG_DEPENDS_TARGET="toolchain wayland sway pango libxkbcommon cairo"
PKG_TOOLCHAIN="make"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/bin
  cp -rf ${PKG_BUILD}/wvkbd-mobintl ${INSTALL}/usr/bin
  chmod 0755 ${INSTALL}/usr/bin/*
}
# Only the binary, which Heroic's sign-in and qterminal.sh start themselves: no always-running keyboard
# service. Asgard's text input is Asgard Home's keyboard (asgard-osk); wvkbd's surface takes no touch on the Thor.
