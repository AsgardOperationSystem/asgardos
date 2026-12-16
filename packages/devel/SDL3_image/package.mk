# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Asgard OS

PKG_NAME="SDL3_image"
PKG_VERSION="3.4.10"
PKG_SHA256="081f583c499b34e0b573d84b7e13cdb6f74328eb35510e1a38504f22a20f7ebb"
PKG_LICENSE="Zlib"
PKG_SITE="http://www.libsdl.org/"
PKG_URL="https://github.com/libsdl-org/SDL_image/releases/download/release-${PKG_VERSION}/${PKG_NAME}-${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain SDL3 zlib libpng libjpeg-turbo libwebp"
PKG_LONGDESC="SDL_image is an image file loading library for SDL3"
PKG_TOOLCHAIN="cmake"

# System libpng/libjpeg-turbo/libwebp, linked (not dlopen'd), nothing vendored.
# AVIF, TIFF and JXL off: libavif, libtiff and libjxl aren't in the tree.
PKG_CMAKE_OPTS_TARGET="-DBUILD_SHARED_LIBS=ON \
                       -DSDLIMAGE_VENDORED=OFF \
                       -DSDLIMAGE_DEPS_SHARED=OFF \
                       -DSDLIMAGE_STRICT=ON \
                       -DSDLIMAGE_SAMPLES=OFF \
                       -DSDLIMAGE_TESTS=OFF \
                       -DSDLIMAGE_BACKEND_STB=OFF \
                       -DSDLIMAGE_AVIF=OFF \
                       -DSDLIMAGE_TIF=OFF \
                       -DSDLIMAGE_JXL=OFF \
                       -DSDLIMAGE_JPG=ON \
                       -DSDLIMAGE_PNG=ON \
                       -DSDLIMAGE_WEBP=ON"
