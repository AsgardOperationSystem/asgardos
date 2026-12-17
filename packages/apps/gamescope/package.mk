# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="gamescope"
# Gamescope 3.17.1
PKG_VERSION="1058731efb46f634d3cec0b354aa2d40ad85b5df"
PKG_GIT_CLONE_BRANCH="master"
PKG_LICENSE="BSD-2-Clause"
PKG_SITE="https://github.com/ValveSoftware/gamescope"
PKG_URL="${PKG_SITE}.git"
PKG_DEPENDS_TARGET="toolchain wayland wayland-protocols libdrm libinput libxkbcommon pixman systemd \
                    libcap luajit libdecor libX11 libXext libXfixes libXdamage libXcomposite \
                    libXrender libXxf86vm libXtst libXi libXcursor libXmu libXres libxcb \
                    xcb-util-wm seatd hwdata:host SDL2 pipewire"
PKG_LONGDESC="SteamOS session compositing window manager (micro-compositor for games / nested Wayland)."
PKG_TOOLCHAIN="meson"

if [ "${VULKAN_SUPPORT}" = "yes" ]; then
  PKG_DEPENDS_TARGET+=" ${VULKAN}"
fi

PKG_MESON_OPTS_TARGET="-Ddrm_backend=enabled \
                       -Dpipewire=enabled \
                       -Denable_openvr_support=false \
                       -Davif_screenshots=disabled \
                       -Dbenchmark=disabled \
                       -Dinput_emulation=disabled \
                       -Drt_cap=enabled \
                       -Denable_tests=false \
                       -Dsdl2_backend=enabled \
                       --force-fallback-for=libliftoff,vkroots,wlroots"

pre_configure_target() {
  # Subprojects (libliftoff tests, wlroots) use -Werror; distro GCC is stricter than upstream CI.
  # - libdrm_mock.c: unused-but-set-variable
  # - wlroots xwm.c: return-type (control reaches end of non-void function)
  # - wlroots backend/libinput/switch.c: switch (libinput 1.33's new LIBINPUT_SWITCH_CAMERA_LENS_COVER)
  export TARGET_CFLAGS="${TARGET_CFLAGS} -Wno-error=unused-variable -Wno-error=unused-but-set-variable -Wno-error=return-type -Wno-error=switch"
  export TARGET_CXXFLAGS="${TARGET_CXXFLAGS} -Wno-error=unused-variable -Wno-error=unused-but-set-variable -Wno-error=return-type -Wno-error=switch"
}
