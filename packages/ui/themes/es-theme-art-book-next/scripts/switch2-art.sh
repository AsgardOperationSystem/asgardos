#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Asgard OS

# Art for Asgard's Switch 2 system (switch2): Art Book Next has none. Its artwork is the Switch's, its logo the Switch's
# with a "2" after the name, drawn as one stroke in the logo's own coordinates (the letters stand 207-321 high), so no
# font is needed.
#   switch2-art.sh <the theme's _inc/systems folder>
set -e
S=$1
cp "${S}/artwork-default/switch.png" "${S}/artwork-default/switch2.png"
TWO='    <path d="M 1326 246 C 1326 228 1342 219 1364 219 C 1386 219 1402 230 1402 248 C 1402 268 1382 280 1332 309 L 1412 309" style="fill: none; stroke: rgb(255, 255, 255); stroke-width: 24; stroke-linejoin: round;"/>'
sed -e 's/viewBox="0 0 264 74"/viewBox="0 0 304 74"/' -e "s|^  </g>|${TWO}\n  </g>|" \
    "${S}/logos/switch.svg" > "${S}/logos/switch2.svg"
# The theme's Switch logo changed shape if either edit missed: fail the build rather than ship a logo without the 2
grep -q 'viewBox="0 0 304 74"' "${S}/logos/switch2.svg" && grep -q 'M 1326 246' "${S}/logos/switch2.svg"
