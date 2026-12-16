# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="amiberry"
PKG_VERSION="8.5.0"
PKG_SHA256="eb965f393a380a070791129f088de9d97f19a398ad177f77cf75d3a767d91b29"
PKG_LICENSE="GPL-3.0-or-later"
PKG_SITE="https://github.com/BlitterStudio/amiberry"
PKG_URL="${PKG_SITE}/archive/v${PKG_VERSION}.tar.gz"
# 8.x is SDL3 + a bundled ImGui GUI, and builds its own CAPSImage (IPF) and FloppyBridge plugins
# (installed to /usr/lib/amiberry), so SDL2*, freetype, libxml2, libogg and capsimg aren't needed any more.
PKG_DEPENDS_TARGET="toolchain linux glibc zlib SDL3 SDL3_image flac mpg123 libpng curl nlohmann-json zstd libmpeg2 libserialport"
PKG_LONGDESC="Amiberry is an optimized Amiga emulator for ARM-based boards."
PKG_TOOLCHAIN="cmake"

# Off: features whose libraries aren't in the tree (libpcap capture would stop the configure, PortMIDI),
# or that a handheld doesn't use (enet netplay, FFmpeg/WebP genlock media, camera, GPIO LEDs).
# AMIBERRY_ARM_TUNE empty: keep the toolchain's own -mcpu tuning instead of upstream's -mtune=cortex-a72.
PKG_CMAKE_OPTS_TARGET="-DUSE_UAENET_PCAP=OFF \
                       -DUSE_PORTMIDI=OFF \
                       -DUSE_LIBENET=OFF \
                       -DUSE_FFMPEG=OFF \
                       -DUSE_WEBP=OFF \
                       -DUSE_VIDEOGRAB=OFF \
                       -DUSE_GPIOD=OFF \
                       -DUSE_VULKAN=OFF \
                       -DAMIBERRY_ARM_TUNE="

if [ ! "${OPENGLES}" = "no" ]; then
  # An OpenGL ES 3.0 context, as the old patches/opengl/001-fix-sdl.patch forced; now an upstream switch.
  PKG_DEPENDS_TARGET+=" ${OPENGLES}"
  PKG_CMAKE_OPTS_TARGET+=" -DUSE_OPENGL=ON -DUSE_GLES=ON"
else
  PKG_CMAKE_OPTS_TARGET+=" -DUSE_OPENGL=OFF"
fi

pre_make_target() {
  # cmake/SourceOffer.cmake asks git for "its" revision at build time; from a tarball inside this repo's
  # build/ it would find Asgard's commit instead. Stop git at the build dir so it reports none.
  export GIT_CEILING_DIRECTORIES="$(dirname ${PKG_BUILD})"
}

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/bin
    cp -a ${PKG_BUILD}/.${TARGET_NAME}/amiberry ${INSTALL}/usr/bin/amiberry
    cp -a ${PKG_DIR}/scripts/* ${INSTALL}/usr/bin

  # Plugins, where AMIBERRY_LIBDIR (/usr/lib/amiberry) looks. Not cmake's install: it would also put
  # CAPSImage's libcapsimage.so and headers in /usr/lib, over the capsimg package's.
  mkdir -p ${INSTALL}/usr/lib/amiberry
    cp -a ${PKG_BUILD}/.${TARGET_NAME}/external/capsimage/libcapsimage.so ${INSTALL}/usr/lib/amiberry/
    cp -a ${PKG_BUILD}/.${TARGET_NAME}/external/floppybridge/libfloppybridge.so ${INSTALL}/usr/lib/amiberry/

  # Read-only data, where AMIBERRY_DATADIR (/usr/share/amiberry) looks; whdboot/ is seeded from here.
  mkdir -p ${INSTALL}/usr/share/amiberry
    cp -a ${PKG_BUILD}/{controllers,data,roms,whdboot} ${INSTALL}/usr/share/amiberry/

  mkdir -p ${INSTALL}/usr/config/amiberry
    cp -a ${PKG_DIR}/config/* ${INSTALL}/usr/config/amiberry
    # rom_path, and controllers_path: 8.x still maps a pad from a RetroArch autoconfig <name>.cfg found there.
    ln -s /storage/roms/bios ${INSTALL}/usr/config/amiberry/kickstarts
    ln -s /usr/share/libretro/autoconfig ${INSTALL}/usr/config/amiberry/controller
}
