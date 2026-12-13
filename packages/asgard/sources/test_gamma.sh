#!/bin/sh
# spec: SCR-1
# requires: cmd:wayland-scanner cmd:cc lib:libwayland-client.so
# asgard-gamma's warmth/tint -> channel gains and contrast -> exponent (built for the host from ../gamma).
set -e
G=$(dirname "$0")/../gamma; T=$(mktemp -d); trap 'rm -rf $T' EXIT
wayland-scanner client-header $G/wlr-gamma-control-unstable-v1.xml $T/wlr-gamma-control-unstable-v1-client-protocol.h
wayland-scanner private-code $G/wlr-gamma-control-unstable-v1.xml $T/proto.c
cc -I$T -o $T/g $G/asgard-gamma.c $T/proto.c -lwayland-client -lm
[ "$($T/g --gains 0 0)" = "1.000 1.000 1.000" ] || { echo "FAIL: neutral"; exit 1; }
[ "$($T/g --gains 2 0)" = "1.000 0.980 0.940" ] || { echo "FAIL: warm"; exit 1; }
[ "$($T/g --gains -2 0)" = "0.940 0.980 1.000" ] || { echo "FAIL: cool"; exit 1; }
[ "$($T/g --gains 0 3)" = "1.000 0.940 1.000" ] || { echo "FAIL: magenta"; exit 1; }
[ "$($T/g --gains 0 -3)" = "0.940 1.000 0.940" ] || { echo "FAIL: green"; exit 1; }
[ "$($T/g --exponent 0)" = "1.0" ] && [ "$($T/g --exponent 10)" = "2.0" ] && [ "$($T/g --exponent -5)" = "0.5" ] ||
  { echo "FAIL: exponent"; exit 1; }
# A game's override wins over system.cfg; the setting itself stays as it is.
echo 'asgard.warmth.top=2' > $T/cfg
[ "$(CFG=$T/cfg CFG_OVERRIDE=$T/none $T/g --cfg asgard.warmth.top 0)" = 2 ] || { echo "FAIL: system.cfg"; exit 1; }
echo 'asgard.warmth.top=-4' > $T/over
[ "$(CFG=$T/cfg CFG_OVERRIDE=$T/over $T/g --cfg asgard.warmth.top 0)" = -4 ] || { echo "FAIL: override"; exit 1; }
[ "$(CFG=$T/cfg CFG_OVERRIDE=$T/over $T/g --cfg asgard.tint.top 3)" = 3 ] || { echo "FAIL: unset default"; exit 1; }
# The bottom's unset contrast is 0 (the panel's own gamma 2.2, colorimeter 2026-12-13), and every copy of that
# default agrees: asgard-gamma, Settings, the in-game menu and the game-override table (a stale +3 showed one value
# and applied another).
S=$(dirname "$0")
grep -q 'exponent(cfg_int(kc, 0))' $G/asgard-gamma.c || { echo "FAIL: asgard-gamma's bottom contrast default isn't 0"; exit 1; }
grep -q 'wbRow("bottom", "contrast", "Contrast", "softer", "punchier")]' $S/../../asgard-home/src/qml/Settings.qml ||
  { echo "FAIL: Settings' bottom contrast default isn't 0"; exit 1; }
grep -q '"bottom contrast": ("asgard.contrast.bottom", "0")' $S/thor_settings.py || { echo "FAIL: in-game menu's bottom contrast"; exit 1; }
grep -q '^bottom_contrast asgard.contrast.bottom 0"' $S/asgard-perf-profile.sh || { echo "FAIL: override table's bottom contrast"; exit 1; }
echo ok
