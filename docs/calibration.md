# Screen calibration (colorimeter)

Measurements of the Thor's two OLED panels with a colorimeter, and the work on the bottom panel's 120 Hz gamma
(SPEC SCR-1, SCR-2). Started 2026-12-13. **Status: in progress.** The bottom panel's 120 Hz curve is not
fitted yet; see [Next steps](#next-steps).

## Setup

- Meter: X-Rite i1Display Pro (USB `0765:5020`) plugged into the Thor's USB-C. The kernel binds it as plain HID
  (`hidraw`); ArgyllCMS talks to it through libusb.
- Software: ArgyllCMS 3.4.1, only `spotread`, `dispwin` and `dispread`, cross-built for aarch64 with the
  Asgard toolchain inside the pinned build container. Not in the image; copied to `/storage/argyll/bin/` on
  the Thor. Build notes:
  - the toolchain's `gcc` is a ccache wrapper that only works inside the container, so call `gcc-16.2.0`;
  - set `HOSTTYPE=aarch64` (Argyll's Jambase adds `-m64` otherwise);
  - link the sysroot's libtiff/libjpeg/libpng/zlib, because the bundled copies run code generators on the build host;
  - libXss isn't in the sysroot: a small header plus the Thor's own `libXss.so`;
  - the full build stops at `imdi`, a host-run generator that the measuring tools don't need.
- Method: for each patch, `dispwin -d <n>` shows a large colour window on one screen through XWayland
  (display 1 = DSI-2 = top, 2 = DSI-1 = bottom). After 3 s, `spotread -e -y r -O` takes one reading. During a
  run the other screen is powered off (burn-in care) and `thor-idle-blank` is stopped; both come back after.
  For panel-only readings, `asgard-gamma` is stopped too, which drops its LUT.

### Lessons

- `dispread` (Argyll's own patch loop) mis-times through XWayland/sway: readings lag one patch, even with
  `ARGYLL_MIN_DISPLAY_UPDATE_DELAY_MS`. Show-wait-read with `dispwin` + `spotread` instead.
- Don't pause `thor-idle-blank.py` with SIGSTOP. Its idle clock keeps running, so on SIGCONT it blanks both
  screens at once (dpms off, `/run/asgard-idle-blanked`). Stop and start the service; starting it resets the clock.
- An all-zero reading means the panel is off. Check `swaymsg -t get_outputs` (power, dpms).
- A remote run outlives a dropped ssh session; kill the script and its children by hand.
- Home shows through for a moment between two patch windows. A black full-screen `dispwin` kept behind the
  patches hides it (not yet confirmed on the device).
- About 13 s per patch: a 64-level ramp takes ~15 min.

## Results

All at 2026-12-13, brightness: bottom sysfs 114/255, top 1842/4095, Ultra Black off. "Panel only" means
asgard-gamma stopped.

### Bottom panel (DSI-1, CH13726A)

| | 60 Hz, panel only | 120 Hz, panel only (stock 120 Hz curve) |
|---|---|---|
| White | 247 cd/m², xy (0.308, 0.329), ≈ D65 | 212 cd/m² (−14 %), xy (0.314, 0.327) |
| Black | 0.000 cd/m² | 0.040 cd/m² |
| Gamma | 2.2-2.25, flat; greys neutral | uneven: shadows 10-25 % at 0.62-0.68 of 60 Hz; 5 % grey red-tinted (red ×1.87) |

- **The factory 60 Hz calibration is good.** The 120 Hz curve the kernel writes (DarkLucario's ratio table,
  tuned by eye on another Thor) has the wrong shape for this panel.
- Primaries (both rates): R (0.672, 0.328), G (0.231, 0.718), B (0.140, 0.043). R+G+B luminance is 14-17 %
  more than white: the OLED limits full-screen brightness, or the meter lacks an OLED correction file.
- With the old defaults on top (tint +3, contrast +3) the bottom measured gamma ~2.9 and a pink white
  (y 0.309). Contrast +3 raises the curve to the power 1.3. **Since `da3c6654cc` the default bottom contrast is 0**;
  tint stays +3.

### Top panel (DSI-2, ICNA35XX)

- **Well calibrated, the same at 120 and 60 Hz** (within ~1 % per level): gamma 2.15-2.20 from 5 % to 90 %.
- White 139 cd/m², xy (0.304, 0.319): slightly blue against D65 (0.313, 0.329); greys hold that tint.
  Warmth +1-2 might bring it to D65 (not measured).
- Primaries: R (0.681, 0.319), G (0.259, 0.700), B (0.135, 0.047); R+G+B = white +5 %.

### Bottom 120 Hz: the three-anchor fit (gamma120)

`gamma120` scales the 120 Hz curve at taps 1, 17 and 33 per colour, blended between. Three fit passes:

| gamma120 (R1,R17,R33, G…, B…) | white | 5 % | 15 % | 50 % | 80 % |
|---|---|---|---|---|---|
| all 1000 | 0.86 | 0.99 | 0.63 | 0.90 | 0.98 |
| 838,1035,1074, 1185,1007,1073, 1195,1010,1040 (best) | 0.92 | 1.28 | 0.77 | 1.01 | 1.05 |

(Luminance as a ratio to 60 Hz panel only.)

- **Three anchors can't fit the shadows.** One anchor covers everything below mid grey: 5 % went too bright
  while 10-25 % stayed 20-25 % too dark, and red ran 12-20 % high at 70-80 %.
- The response is steep and channel-coupled. A few % on a factor moves luminance 10-50 %, and raising
  green/blue pulls red down (likely the OLED's power limit).
- Hence `gamma120_taps` (kernel `652cb4d76175`, superproject `10c20b40b3`): a permille factor per tap and colour
  (34 R, 34 G, 34 B), applied at the panel's next power-up. A refresh switch counts: `swaymsg output DSI-1 mode
  1080x1240@60Hz`, then `@120Hz`.

### Bottom 120 Hz: which grey each tap controls

Bumping taps by 20 % is useless above tap ~14: the driver's never-fall clamp lifts every later tap too. With
4 % bumps on odd taps (all three colours), at bottom brightness 114/255:

| tap | 3 | 5 | 7 | 9 | 11 | 13 | 15 | 17 | 19 |
|---|---|---|---|---|---|---|---|---|---|
| peak grey code (0-255) | 8 | 20 | 32 | 56 | 84 | 132 | 184 | 208 | 255 |

- Tap 1 is below code 4; tap 2 ≈ 4. Even taps sit between their neighbours.
- **Taps 20-33 have no visible effect at this brightness**, not even on white. They probably serve higher
  brightness levels: check at full brightness before fitting them.
- A 4 % bump moves luminance at its peak by +4 % (tap 3) to +18 % (taps 13, 17): the per-tap sensitivity for
  the fit.

## Next steps

1. Meter centred on the bottom screen, top off, asgard-gamma stopped for the runs.
2. Fit taps 1-19 per colour against the 64-level 60 Hz panel-only reference: per tap, the ratio
   (60 Hz / 120 Hz) at its grey code, divided by its sensitivity, damped (×0.6). Then measure again; expect
   2-3 passes. Taps 20-33 take tap 19's factor, so the curve stays continuous at higher brightness.
3. Check the fit at a second brightness (e.g. full).
4. Bake it in: a per-tap default in `panel-ch13726a-gamma.h`, as a ratio to the panel's own curve (the panel's
   readback is logged at boot: `gamma: panel curve R … G … B …`). Update `test_kernel_ch13726a_gamma.sh`, which
   pins DarkLucario's curve. Then build, stage, reboot, and re-measure.
5. Only then: the 120 Hz row in [features.md](features.md) and the entry in [changes.md](changes.md).
6. Later: the top's white (warmth), and whether the bottom's tint +3 default still matches the top.
