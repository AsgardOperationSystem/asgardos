# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="es-theme-art-book-next"
PKG_VERSION="9a50ef366e750aabfab29e6915a2867607212971"
PKG_SHA256="7ee1e93f2c4e4f7385b78680ecfa3828acf12bc616e2111d23cc66a524231125"
PKG_LICENSE="CUSTOM"
PKG_SITE="https://github.com/anthonycaccese/art-book-next-es"
PKG_URL="https://github.com/anthonycaccese/art-book-next-es/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain noto-sans-cjk"
PKG_LONGDESC="Art Book Next"
PKG_TOOLCHAIN="manual"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/share/themes/${PKG_NAME}
    cp -rf * ${INSTALL}/usr/share/themes/${PKG_NAME}
    rm -rf ${INSTALL}/usr/share/themes/${PKG_NAME}/_inc/systems/{artwork-circuit,artwork-classic,artwork-nintendont,artwork-noir,artwork-outline}
    sed -i '/<include name="\(noir\|nintendont\|circuit\|outline\)"/d' ${INSTALL}/usr/share/themes/${PKG_NAME}/theme.xml
    # Asgard's Switch 2 system has no art in the theme: made from the Switch's
    ${PKG_DIR}/scripts/switch2-art.sh ${INSTALL}/usr/share/themes/${PKG_NAME}/_inc/systems
    # Asgard's own art where the theme's doesn't fit the system (HOME-2): Ports, PC, Tools and Switch 2, and PC's logo
    # (scripts/asgard-art.py draws them)
    cp ${PKG_DIR}/art/artwork-default/*.png ${INSTALL}/usr/share/themes/${PKG_NAME}/_inc/systems/artwork-default/
    cp ${PKG_DIR}/art/logos/*.svg ${INSTALL}/usr/share/themes/${PKG_NAME}/_inc/systems/logos/
    sed -i '/<\/theme>/i\
   <variables lang="zh" ifSubset="fonts:default|custom">\
      <fontBold>/usr/share/fonts/truetype/noto-cjk/NotoSansCJKsc-Regular.otf</fontBold>\
      <fontRegular>/usr/share/fonts/truetype/noto-cjk/NotoSansCJKsc-Regular.otf</fontRegular>\
      <fontLight>/usr/share/fonts/truetype/noto-cjk/NotoSansCJKsc-Regular.otf</fontLight>\
      <fontLogo>/usr/share/fonts/truetype/noto-cjk/NotoSansCJKsc-Regular.otf</fontLogo>\
   </variables>' ${INSTALL}/usr/share/themes/${PKG_NAME}/fonts.xml
}
