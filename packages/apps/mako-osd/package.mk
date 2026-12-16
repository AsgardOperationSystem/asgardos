# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="mako-osd"
PKG_VERSION="91c6b799855762ad1eb8b4498967c270a339be0c" # v1.11.0
PKG_SHA256="819c5ddc0d28d3d1253d9403afb37d1beadc5fd0e59f3ebca46014f8a118a5f3"
PKG_LICENSE="GPLv3"
PKG_SITE="https://github.com/emersion/mako"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain cairo wayland sway pango glib mako-notify"
PKG_LONGDESC="Meso - A lightweight notification daemon for Wayland. Works on Sway."
PKG_TOOLCHAIN="meson"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/bin
  cp -r  ${PKG_BUILD}/.${TARGET_NAME}/mako ${INSTALL}/usr/bin
  cp -r  ${PKG_BUILD}/.${TARGET_NAME}/makoctl ${INSTALL}/usr/bin
  chmod +x ${INSTALL}/usr/bin
}
