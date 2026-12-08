#!/bin/sh
# Thor: ROCKNIX regenerates the sway config every boot and leaves the bottom panel (DSI-1)
# unrotated (portrait 1080x1240); it's a landscape panel. A transform set while DSI-1 is
# powered off doesn't reliably stick, so also re-apply it whenever a dual-screen window
# powers the panel on (this rule lands after ROCKNIX's own "output DSI-1 power on" rule).
C=/storage/.config/sway/config
grep -q '^output DSI-1 transform' "$C" || echo 'output DSI-1 transform 90' >> "$C"
grep -q '^# thor-rotate' "$C" || printf '%s\n' '# thor-rotate' \
  'for_window [title=".*(Secondary|\[w2\]|Sub|Bottom|Screen 2|GamePad).*"] exec /usr/share/asgard/thor-bottom-rotate.sh' >> "$C"
# A frontend is a plain tiled window, so a game window opening next to it got half the screen (2026-10-09).
# Fullscreen every new top-screen window except lowerdeck / second-screen windows.
# ROCKNIX's lowerdeck (bottom-screen companion, e.g. for GB/GBA) isn't matched by the title rule above.
# Its rule leaves focus on DSI-1, so RetroArch's re-created window after Close Content opened down there.
# Rotate 1.5 s later: an immediate transform raced ROCKNIX's power-on/vertical-check modeset and the top
# panel's DPU kickoff timed out (frame done timeout, garbled colours until reboot), 2026-10-09.
# vertical-check later re-focuses DSI-1 asynchronously, so also pin RetroArch's bare menu window (title exactly
# "RetroArch", i.e. after Close Content) to the top screen. Running games have longer titles (DS layouts untouched).
grep -q '^# thor-lowerdeck' "$C" || printf '%s\n' '# thor-lowerdeck' \
  'for_window [app_id="lowerdeck"] exec /usr/share/asgard/thor-bottom-rotate.sh 1.5' \
  'for_window [app_id="lowerdeck"] focus output DSI-2' \
  'for_window [app_id="com.libretro.RetroArch" title="^RetroArch$"] move window to output DSI-2, focus' >> "$C"
# Second-screen windows (melonDS [w2], lowerdeck) request fullscreen while still on the top workspace and steal
# it from the game's main window (melonDS then shows its menu bar). `assign` places them on DSI-1 at creation.
grep -q '^# thor-assign' "$C" || printf '%s\n' '# thor-assign' \
  'assign [title="^\[w2\]"] output DSI-1' \
  'assign [app_id="lowerdeck"] output DSI-1' >> "$C"
# Touches on the bottom screen move sway's pointer; with the default focus_follows_mouse the controller focus then
# drifted to the (often empty, powered-off) bottom output and the frontend stopped seeing the d-pad (2026-10-09).
grep -q '^# thor-focus' "$C" || printf '%s\n' '# thor-focus' 'focus_follows_mouse no' 'mouse_warping none' >> "$C"
grep -q '^# thor-fullscreen' "$C" || printf '%s\n' '# thor-fullscreen' \
  'for_window [app_id="^(?!lowerdeck$).*" title="^(?!.*(Secondary|\[w2\]|Sub|Bottom|Screen 2|GamePad)).*"] fullscreen enable' >> "$C"
# Asgard Home's bottom window: ROCKNIX's "Bottom" rules move it to DSI-1 and power the panel on; fill it.
grep -q '^# asgard-bottom' "$C" || printf '%s\n' '# asgard-bottom' 'for_window [title="^Asgard Home \(Bottom\)$"] fullscreen enable' >> "$C"
# Each Asgard Home window on its own panel, every time it maps (start, and after every game/tool, when it is
# shown again). A new window otherwise opens on the focused output: with focus on the bottom screen the top
# window landed on DSI-1 behind the bottom one, and the top screen stayed dark (2026-10-10).
grep -q '^# asgard-assign' "$C" || printf '%s\n' '# asgard-assign' \
  'assign [title="^Asgard Home$"] output DSI-2' \
  'assign [title="^Asgard Home \(Bottom\)$"] output DSI-1' >> "$C"
# gen1recomp (LÖVE under XWayland) re-creates its window at every launcher<->game switch; with focus on the bottom
# screen (a tap there) the launcher, and its quit X, opened on DSI-1 (2026-10-15). Pin LÖVE windows to the top.
# Its dual-screen companion (0.3.58+, e.g. the Kanto Gear mod) is a second LÖVE process titled "gen1recomp Secondary
# Display": ROCKNIX's "Secondary" rules move it to DSI-1 and power that on; fill it and give focus back to the game.
grep -q '^# thor-love2' "$C" || printf '%s\n' '# thor-love2' \
  'assign [class="^love\.aarch64$" title="^(?!.*Secondary)"] output DSI-2' \
  'for_window [class="^love\.aarch64$" title="^(?!.*Secondary)"] focus' \
  'for_window [title="^gen1recomp Secondary Display$"] fullscreen enable, exec swaymsg '"'"'[class="^love\.aarch64$" title="^(?!.*Secondary)"] focus'"'"'' >> "$C"
# Thor Panel opens over Asgard Home's fullscreen bottom window; tiled, it sat half-width behind it, unseen (2026-10-10).
grep -q '^# thor-panel' "$C" || printf '%s\n' '# thor-panel' 'for_window [title="^Thor Panel"] fullscreen enable' >> "$C"
# Lumi-Dex (Luminescent Platinum companion, Firefox kiosk, app_id lumidex) on the bottom screen while Brilliant Diamond
# runs in Eden (2026-10-16). Its title is "Mozilla Firefox" (not matched by ROCKNIX's bottom rules), so assign it to
# DSI-1 before thor-fullscreen grabs the top screen, and do what those rules do by app_id. Focus goes back to Eden.
grep -q '^# thor-lumidex' "$C" || printf '%s\n' '# thor-lumidex' \
  'assign [app_id="^lumidex$"] output DSI-1' \
  'for_window [app_id="^lumidex$"] output DSI-1 power on, focus output DSI-2' \
  'for_window [app_id="^lumidex$"] exec swaymsg input "0:0:bottom_touchscreen" events enabled' \
  'for_window [app_id="^lumidex$"] exec /usr/share/asgard/thor-bottom-rotate.sh 1.5' \
  'for_window [title="Brilliant Diamond"] exec /storage/.config/thor/lumi-dex.sh' >> "$C"
# Azahar with homebrew (.3dsx, e.g. Emerald 3DS): no game title, so its bottom window is titled just "Azahar" (no
# "Secondary" for ROCKNIX's rules) and both windows stayed tiled on the top screen (2026-10-17). Do the Secondary
# rules' work for it, and fullscreen the top window ("Azahar <version>").
grep -q '^# thor-azahar-homebrew' "$C" || printf '%s\n' '# thor-azahar-homebrew' \
  'for_window [class="^Azahar$" title="^Azahar$"] move window to output DSI-1, fullscreen enable, output DSI-1 power on, focus output DSI-2' \
  'for_window [class="^Azahar$" title="^Azahar$"] exec swaymsg input "0:0:bottom_touchscreen" events enabled' \
  'for_window [class="^Azahar$" title="^Azahar$"] exec /usr/share/asgard/thor-bottom-rotate.sh' \
  'for_window [class="^Azahar$" title="^Azahar [0-9a-f]+$"] fullscreen enable' >> "$C"
# Eden Duo's companion window ("Eden - Screen 2 (DSMod aux)"): ROCKNIX's "Screen 2" rules put it on the bottom screen,
# power it on and enable touch; fill it and give focus back to the game (2026-10-17).
grep -q '^# thor-eden-duo' "$C" || printf '%s\n' '# thor-eden-duo' \
  'for_window [title="^Eden - Screen 2"] fullscreen enable, focus output DSI-2' >> "$C"
# A game's text prompt (thor_text_input.py): on the bottom screen, filling it, with focus left on the game; the
# keyboard has the pad by an evdev grab.
grep -q '^# thor-text-input' "$C" || printf '%s\n' '# thor-text-input' \
  'assign [title="^Asgard Text Input"] output DSI-1' \
  'for_window [title="^Asgard Text Input"] fullscreen enable, focus output DSI-2' >> "$C"
# Dusklight (Twilight Princess port, igawa6's dual-screen fork) puts its companion (map, HUD) in a second window,
# "Dusklight — Second Screen": on the bottom screen like Lumi-Dex, focus back to the game (2026-10-17).
grep -q '^# thor-dusklight' "$C" || printf '%s\n' '# thor-dusklight' \
  'assign [title="^Dusklight — Second Screen$"] output DSI-1' \
  'for_window [title="^Dusklight — Second Screen$"] fullscreen enable, output DSI-1 power on, focus output DSI-2' \
  'for_window [title="^Dusklight — Second Screen$"] exec swaymsg input "0:0:bottom_touchscreen" events enabled' \
  'for_window [title="^Dusklight — Second Screen$"] exec /usr/share/asgard/thor-bottom-rotate.sh 1.5' >> "$C"
# GBA DS (gba-ds-sa) draws the game's map or HUD in a second window, "GBA DS map": on the bottom screen like
# Dusklight's, focus back to the game window ("GBA DS"), touch on for its quick bar (2026-11-21).
grep -q '^# thor-gba-ds' "$C" || printf '%s\n' '# thor-gba-ds' \
  'assign [title="^GBA DS map$"] output DSI-1' \
  'for_window [title="^GBA DS map$"] fullscreen enable, output DSI-1 power on, focus output DSI-2' \
  'for_window [title="^GBA DS map$"] exec swaymsg input "0:0:bottom_touchscreen" events enabled' \
  'for_window [title="^GBA DS map$"] exec /usr/share/asgard/thor-bottom-rotate.sh 1.5' >> "$C"
# Pocket Native (3DS games recompiled, a user port in PC Games) draws the 3DS's bottom screen in its own Wayland window,
# "Pocket Native Bottom" (its launcher sets ZAKURO_WAYLAND_BOTTOM=1): on the bottom screen like GBA DS's map, touch on,
# focus back to the game window ("Pocket Native", full screen on top by thor-fullscreen) (2026-12-05).
grep -q '^# thor-pocket-native' "$C" || printf '%s\n' '# thor-pocket-native' \
  'assign [title="^Pocket Native Bottom$"] output DSI-1' \
  'for_window [title="^Pocket Native Bottom$"] fullscreen enable, output DSI-1 power on, focus output DSI-2' \
  'for_window [title="^Pocket Native Bottom$"] exec swaymsg input "0:0:bottom_touchscreen" events enabled' \
  'for_window [title="^Pocket Native Bottom$"] exec /usr/share/asgard/thor-bottom-rotate.sh 1.5' >> "$C"
# Wind Waker HD (ZeldaWWHDRecomp): ROCKNIX's "GamePad" rules put its "GamePad — Vulkan" window on the bottom screen; fill
# it and hand focus back to the TV window (2026-10-17).
grep -q '^# thor-wwhd' "$C" || printf '%s\n' '# thor-wwhd' \
  'for_window [title="^GamePad — "] fullscreen enable, focus output DSI-2' >> "$C"
# Baba Is You run without Steam (its x86 build under FEX, an XWayland window): XWayland windows have no app_id, so
# thor-fullscreen's rule never matches them; fill the top screen by its class (2026-12-05).
grep -q '^# thor-baba' "$C" || printf '%s\n' '# thor-baba' \
  'for_window [class="^Baba Is You$"] fullscreen enable' >> "$C"
# Top panel Ultra Black (asgard.ultra_black, Settings > Display, 9061): read at every panel init, so set it before
# sway's first modeset re-inits the panel.
[ "$(sed -n 's/^asgard\.ultra_black=//p' /storage/.config/system/configs/system.cfg | tail -1)" = 0 ] && UB=N || UB=Y
echo $UB > /sys/module/panel_chipone_icna35xx/parameters/ultra_black 2>/dev/null
# Top screen refresh rate (asgard.refresh, Settings > Display or the Thor Panel): 120 Hz unless set to 60.
# Bottom screen (asgard.refresh_bottom, Settings > Display): 120 Hz unless set to 60. The panel's preferred mode is 60,
# so 120 is asked for; the kernel corrects the panel's gamma at 120 Hz (SCR-2).
R=$(sed -n 's/^asgard\.refresh=//p' /storage/.config/system/configs/system.cfg | tail -1)
RB=$(sed -n 's/^asgard\.refresh_bottom=//p' /storage/.config/system/configs/system.cfg | tail -1)
sed -i '/^# asgard-refresh/,+1d' "$C"   # also drops # asgard-refresh-bottom
[ "$R" = 60 ] && printf '%s\n' '# asgard-refresh' 'output DSI-2 mode 1080x1920@60Hz' >> "$C"
[ "$RB" = 60 ] || printf '%s\n' '# asgard-refresh-bottom' 'output DSI-1 mode 1080x1240@120Hz' >> "$C"
# Bottom touchscreen: it already reports landscape coordinates (0-1239 x 0-1079), but sway turns touch input with
# the output it's mapped to, and DSI-1 is rotated 90: taps landed rotated (tapping DS opened Music Player). This
# matrix turns it back, the same one ROCKNIX gives the top touchscreen. Measured from raw vs delivered taps, 2026-10-10.
# Drop earlier blocks (an older one had a wrong matrix, 2026-10-10), line by line.
# Settings > Hardware > Calibration (thor_touchcal.py) stores a per-panel matrix that already includes this rotation.
sed -i '/^# thor-touch$/d;/^input "0:0:\(bottom\|top\)_touchscreen" calibration_matrix/d' "$C"
echo '# thor-touch' >> "$C"
for T in bottom top; do   # the top panel gets the same default (grid there)
  M=$(sed -n "s/^asgard\.touch\.$T=//p" /storage/.config/system/configs/system.cfg | tail -1)
  echo "input \"0:0:${T}_touchscreen\" calibration_matrix ${M:-0 -1 1 1 0 0}" >> "$C"
done
exit 0
