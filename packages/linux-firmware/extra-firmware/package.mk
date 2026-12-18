# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2024-present ROCKNIX (https://github.com/ROCKNIX)

PKG_NAME="extra-firmware"
PKG_VERSION="fa7d1de529de7041c090f087ab9c9f2f7f59dca2" # asgard: ROCKNIX 925dfb5 + the Thor ADSP from AYN V1.0.0.492
PKG_SHA256="f64868e87931321d8f698076dff6b09b4a8dd0317eded453a61ae52a670d40d9"
PKG_LICENSE="proprietary"
PKG_SITE="https://github.com/AsgardOperationSystem/extra-firmware"   # our fork of github.com/ROCKNIX/extra-firmware
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_LONGDESC="extra-firmware: Extra kernel firmware needed for AsgardOS devices"
PKG_TOOLCHAIN="manual"

makeinstall_target() {
  mkdir -p ${INSTALL}/$(get_full_firmware_dir)

  cp -a SM8550/* ${INSTALL}/$(get_full_firmware_dir)
}
