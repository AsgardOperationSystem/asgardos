#!/usr/bin/env python3
"""ARMSX2's settings in Asgard (OVR-5, MENU-2): every per-game setting of ARMSX2 3.0.3's own settings pages, as rows of a
game's or a system's Emulator options, written into ARMSX2's PCSX2.ini before each launch.

* TABLE: one row per setting. "armsx2 <name>" is the feature (es_features.cfg; system.cfg's `<system>.armsx2_<name>`),
  its value what ARMSX2 stores in PCSX2.ini. Generated from ARMSX2's FullscreenUI_Settings.cpp pages (Emulation,
  Graphics, OSD, Audio, Advanced, Game fixes); its sliders became lists of choices. Left out: Bilinear filtering
  (`linear_present_mode`, the Screen filter's, VID-1), the OSD font file (a path), Show advanced settings and the PINE
  slot.
* names, then apply: before a launch, start_armsx2.sh asks get_setting (CFG-9) for each of `names` and hands apply the
  answers as <key>=<value> lines. A setting set for the game, its system or globally is written; an unset one keeps
  what ARMSX2's own menu saved. What Asgard wrote is recorded, with the value it replaced, and put back at the next
  apply (or `restore`, when the game ends), so one game's setting doesn't stay for the next. A value the user changed
  in ARMSX2's own menu meanwhile is kept: it's ARMSX2's own value now.
* set <section> <key> <value>: one more write for this launch, recorded the same way (the launcher's scan-out scale).
* restore: puts back what the last apply wrote.
* hotkeys: the keyboard keys Asgard's in-game menu presses, bound to ARMSX2's hotkeys (HOTKEYS).
* migrate: post-update, at each update: the 13 rows ARMSX2 had before carry their values over (LEGACY), once.
* es-features: the <emulator name="armsx2"> block of es_features.cfg (test_armsx2_settings.py checks the file has it).

A game's own settings file in ARMSX2 (gamesettings/<serial>_<crc>.ini, set from ARMSX2's menu for that game) still
wins over these: ARMSX2 reads it after PCSX2.ini.
"""
import json
import os
import re
import sys
from collections import namedtuple

CFG = os.environ.get("ASGARD_SYSTEM_CFG", "/storage/.config/system/configs/system.cfg")   # migrate
INI = os.environ.get("ASGARD_ARMSX2_INI", "/storage/.config/ARMSX2/inis/PCSX2.ini")
APPLIED = os.environ.get("ASGARD_ARMSX2_APPLIED", "/storage/.config/asgard/armsx2-applied.json")

OWN = "ARMSX2's own"   # what an unset row reads as (thor_settings.default_label)
GROUP = "ARMSX2"        # the rows' submenu in Emulator options
ON_OFF = [("On", "true"), ("Off", "false")]

Row = namedtuple("Row", "name label group section key choices multi", defaults=(None,))
TABLE = [
    Row('armsx2 nominalscalar', 'Normal speed',
        'Emulation', 'Framerate', 'NominalScalar', [
            ('2% [1 FPS (NTSC) / 1 FPS (PAL)]', '0.02'), ('10% [6 FPS (NTSC) / 5 FPS (PAL)]', '0.1'),
            ('25% [15 FPS (NTSC) / 12 FPS (PAL)]', '0.25'), ('50% [30 FPS (NTSC) / 25 FPS (PAL)]', '0.5'),
            ('75% [45 FPS (NTSC) / 37 FPS (PAL)]', '0.75'), ('90% [54 FPS (NTSC) / 45 FPS (PAL)]', '0.9'),
            ('100% [60 FPS (NTSC) / 50 FPS (PAL)]', '1'), ('110% [66 FPS (NTSC) / 55 FPS (PAL)]', '1.1'),
            ('120% [72 FPS (NTSC) / 60 FPS (PAL)]', '1.2'), ('150% [90 FPS (NTSC) / 75 FPS (PAL)]', '1.5'),
            ('175% [105 FPS (NTSC) / 87 FPS (PAL)]', '1.75'), ('200% [120 FPS (NTSC) / 100 FPS (PAL)]', '2'),
            ('300% [180 FPS (NTSC) / 150 FPS (PAL)]', '3'), ('400% [240 FPS (NTSC) / 200 FPS (PAL)]', '4'),
            ('500% [300 FPS (NTSC) / 250 FPS (PAL)]', '5'), ('1000% [600 FPS (NTSC) / 500 FPS (PAL)]', '10')
        ]),
    Row('armsx2 turboscalar', 'Fast-forward speed',
        'Emulation', 'Framerate', 'TurboScalar', [
            ('2% [1 FPS (NTSC) / 1 FPS (PAL)]', '0.02'), ('10% [6 FPS (NTSC) / 5 FPS (PAL)]', '0.1'),
            ('25% [15 FPS (NTSC) / 12 FPS (PAL)]', '0.25'), ('50% [30 FPS (NTSC) / 25 FPS (PAL)]', '0.5'),
            ('75% [45 FPS (NTSC) / 37 FPS (PAL)]', '0.75'), ('90% [54 FPS (NTSC) / 45 FPS (PAL)]', '0.9'),
            ('100% [60 FPS (NTSC) / 50 FPS (PAL)]', '1'), ('110% [66 FPS (NTSC) / 55 FPS (PAL)]', '1.1'),
            ('120% [72 FPS (NTSC) / 60 FPS (PAL)]', '1.2'), ('150% [90 FPS (NTSC) / 75 FPS (PAL)]', '1.5'),
            ('175% [105 FPS (NTSC) / 87 FPS (PAL)]', '1.75'), ('200% [120 FPS (NTSC) / 100 FPS (PAL)]', '2'),
            ('300% [180 FPS (NTSC) / 150 FPS (PAL)]', '3'), ('400% [240 FPS (NTSC) / 200 FPS (PAL)]', '4'),
            ('500% [300 FPS (NTSC) / 250 FPS (PAL)]', '5'), ('1000% [600 FPS (NTSC) / 500 FPS (PAL)]', '10')
        ]),
    Row('armsx2 slomoscalar', 'Slow-motion speed',
        'Emulation', 'Framerate', 'SlomoScalar', [
            ('2% [1 FPS (NTSC) / 1 FPS (PAL)]', '0.02'), ('10% [6 FPS (NTSC) / 5 FPS (PAL)]', '0.1'),
            ('25% [15 FPS (NTSC) / 12 FPS (PAL)]', '0.25'), ('50% [30 FPS (NTSC) / 25 FPS (PAL)]', '0.5'),
            ('75% [45 FPS (NTSC) / 37 FPS (PAL)]', '0.75'), ('90% [54 FPS (NTSC) / 45 FPS (PAL)]', '0.9'),
            ('100% [60 FPS (NTSC) / 50 FPS (PAL)]', '1'), ('110% [66 FPS (NTSC) / 55 FPS (PAL)]', '1.1'),
            ('120% [72 FPS (NTSC) / 60 FPS (PAL)]', '1.2'), ('150% [90 FPS (NTSC) / 75 FPS (PAL)]', '1.5'),
            ('175% [105 FPS (NTSC) / 87 FPS (PAL)]', '1.75'), ('200% [120 FPS (NTSC) / 100 FPS (PAL)]', '2'),
            ('300% [180 FPS (NTSC) / 150 FPS (PAL)]', '3'), ('400% [240 FPS (NTSC) / 200 FPS (PAL)]', '4'),
            ('500% [300 FPS (NTSC) / 250 FPS (PAL)]', '5'), ('1000% [600 FPS (NTSC) / 500 FPS (PAL)]', '10')
        ]),
    Row('armsx2 eecyclerate', 'EE cycle rate',
        'Emulation', 'EmuCore/Speedhacks', 'EECycleRate', [
            ('50% Speed', '-3'), ('60% Speed', '-2'), ('75% Speed', '-1'), ('100% Speed (Default)', '0'),
            ('130% Speed', '1'), ('180% Speed', '2'), ('300% Speed', '3')
        ]),
    Row('armsx2 eecycleskip', 'EE cycle skipping',
        'Emulation', 'EmuCore/Speedhacks', 'EECycleSkip', [
            ('Normal (Default)', '0'), ('Mild Underclock', '1'), ('Moderate Underclock', '2'),
            ('Maximum Underclock', '3')
        ]),
    Row('armsx2 vu1threadchoice', 'VU1 thread',
        'Emulation', 'EmuCore/Speedhacks', 'VU1ThreadChoice', [
            ('Auto', '0'), ('On', '1'), ('Off', '2')
        ]),
    Row('armsx2 iopthreadchoice', 'IOP thread',
        'Emulation', 'EmuCore/Speedhacks', 'IOPThreadChoice', [
            ('Auto', '0'), ('On', '1'), ('Off', '2')
        ]),
    Row('armsx2 autotune', 'Automatic performance tuning',
        'Emulation', 'EmuCore', 'AutoTune', ON_OFF),
    Row('armsx2 enablevuaot', 'Enable VU1 ahead-of-time compiler',
        'Emulation', 'EmuCore/CPU/Recompiler', 'EnableVUAot', ON_OFF),
    Row('armsx2 enablecheats', 'Enable cheats',
        'Emulation', 'EmuCore', 'EnableCheats', ON_OFF),
    Row('armsx2 hostfs', 'Enable host filesystem',
        'Emulation', 'EmuCore', 'HostFs', ON_OFF),
    Row('armsx2 fastcdvd', 'Enable fast CDVD',
        'Emulation', 'EmuCore/Speedhacks', 'fastCDVD', ON_OFF),
    Row('armsx2 cdvdprecache', 'Enable CDVD precaching',
        'Emulation', 'EmuCore', 'CdvdPrecache', ON_OFF),
    Row('armsx2 manuallysetrealtimeclock', 'Manually set real-time clock',
        'Emulation/Real-time clock', 'EmuCore', 'ManuallySetRealTimeClock', ON_OFF),
    Row('armsx2 rtcyear', 'Year',
        'Emulation/Real-time clock', 'EmuCore', 'RtcYear', [
            ('2000', '0'), ('2001', '1'), ('2002', '2'), ('2003', '3'), ('2004', '4'), ('2005', '5'), ('2006', '6'),
            ('2007', '7'), ('2008', '8'), ('2009', '9'), ('2010', '10'), ('2011', '11'), ('2012', '12'),
            ('2013', '13'), ('2014', '14'), ('2015', '15'), ('2016', '16'), ('2017', '17'), ('2018', '18'),
            ('2019', '19'), ('2020', '20'), ('2021', '21'), ('2022', '22'), ('2023', '23'), ('2024', '24'),
            ('2025', '25'), ('2026', '26'), ('2027', '27'), ('2028', '28'), ('2029', '29'), ('2030', '30'),
            ('2031', '31'), ('2032', '32'), ('2033', '33'), ('2034', '34'), ('2035', '35'), ('2036', '36'),
            ('2037', '37'), ('2038', '38'), ('2039', '39'), ('2040', '40'), ('2041', '41'), ('2042', '42'),
            ('2043', '43'), ('2044', '44'), ('2045', '45'), ('2046', '46'), ('2047', '47'), ('2048', '48'),
            ('2049', '49'), ('2050', '50'), ('2051', '51'), ('2052', '52'), ('2053', '53'), ('2054', '54'),
            ('2055', '55'), ('2056', '56'), ('2057', '57'), ('2058', '58'), ('2059', '59'), ('2060', '60'),
            ('2061', '61'), ('2062', '62'), ('2063', '63'), ('2064', '64'), ('2065', '65'), ('2066', '66'),
            ('2067', '67'), ('2068', '68'), ('2069', '69'), ('2070', '70'), ('2071', '71'), ('2072', '72'),
            ('2073', '73'), ('2074', '74'), ('2075', '75'), ('2076', '76'), ('2077', '77'), ('2078', '78'),
            ('2079', '79'), ('2080', '80'), ('2081', '81'), ('2082', '82'), ('2083', '83'), ('2084', '84'),
            ('2085', '85'), ('2086', '86'), ('2087', '87'), ('2088', '88'), ('2089', '89'), ('2090', '90'),
            ('2091', '91'), ('2092', '92'), ('2093', '93'), ('2094', '94'), ('2095', '95'), ('2096', '96'),
            ('2097', '97'), ('2098', '98'), ('2099', '99')
        ]),
    Row('armsx2 rtcmonth', 'Month',
        'Emulation/Real-time clock', 'EmuCore', 'RtcMonth', [
            ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'), ('8', '8'),
            ('9', '9'), ('10', '10'), ('11', '11'), ('12', '12')
        ]),
    Row('armsx2 rtcday', 'Day',
        'Emulation/Real-time clock', 'EmuCore', 'RtcDay', [
            ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'), ('8', '8'),
            ('9', '9'), ('10', '10'), ('11', '11'), ('12', '12'), ('13', '13'), ('14', '14'), ('15', '15'),
            ('16', '16'), ('17', '17'), ('18', '18'), ('19', '19'), ('20', '20'), ('21', '21'), ('22', '22'),
            ('23', '23'), ('24', '24'), ('25', '25'), ('26', '26'), ('27', '27'), ('28', '28'), ('29', '29'),
            ('30', '30'), ('31', '31')
        ]),
    Row('armsx2 rtchour', 'Hour',
        'Emulation/Real-time clock', 'EmuCore', 'RtcHour', [
            ('0', '0'), ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'),
            ('8', '8'), ('9', '9'), ('10', '10'), ('11', '11'), ('12', '12'), ('13', '13'), ('14', '14'),
            ('15', '15'), ('16', '16'), ('17', '17'), ('18', '18'), ('19', '19'), ('20', '20'), ('21', '21'),
            ('22', '22'), ('23', '23')
        ]),
    Row('armsx2 rtcminute', 'Minute',
        'Emulation/Real-time clock', 'EmuCore', 'RtcMinute', [
            ('0', '0'), ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'),
            ('8', '8'), ('9', '9'), ('10', '10'), ('11', '11'), ('12', '12'), ('13', '13'), ('14', '14'),
            ('15', '15'), ('16', '16'), ('17', '17'), ('18', '18'), ('19', '19'), ('20', '20'), ('21', '21'),
            ('22', '22'), ('23', '23'), ('24', '24'), ('25', '25'), ('26', '26'), ('27', '27'), ('28', '28'),
            ('29', '29'), ('30', '30'), ('31', '31'), ('32', '32'), ('33', '33'), ('34', '34'), ('35', '35'),
            ('36', '36'), ('37', '37'), ('38', '38'), ('39', '39'), ('40', '40'), ('41', '41'), ('42', '42'),
            ('43', '43'), ('44', '44'), ('45', '45'), ('46', '46'), ('47', '47'), ('48', '48'), ('49', '49'),
            ('50', '50'), ('51', '51'), ('52', '52'), ('53', '53'), ('54', '54'), ('55', '55'), ('56', '56'),
            ('57', '57'), ('58', '58'), ('59', '59')
        ]),
    Row('armsx2 rtcsecond', 'Second',
        'Emulation/Real-time clock', 'EmuCore', 'RtcSecond', [
            ('0', '0'), ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'),
            ('8', '8'), ('9', '9'), ('10', '10'), ('11', '11'), ('12', '12'), ('13', '13'), ('14', '14'),
            ('15', '15'), ('16', '16'), ('17', '17'), ('18', '18'), ('19', '19'), ('20', '20'), ('21', '21'),
            ('22', '22'), ('23', '23'), ('24', '24'), ('25', '25'), ('26', '26'), ('27', '27'), ('28', '28'),
            ('29', '29'), ('30', '30'), ('31', '31'), ('32', '32'), ('33', '33'), ('34', '34'), ('35', '35'),
            ('36', '36'), ('37', '37'), ('38', '38'), ('39', '39'), ('40', '40'), ('41', '41'), ('42', '42'),
            ('43', '43'), ('44', '44'), ('45', '45'), ('46', '46'), ('47', '47'), ('48', '48'), ('49', '49'),
            ('50', '50'), ('51', '51'), ('52', '52'), ('53', '53'), ('54', '54'), ('55', '55'), ('56', '56'),
            ('57', '57'), ('58', '58'), ('59', '59')
        ]),
    Row('armsx2 vsyncqueuesize', 'Maximum frame latency',
        'Emulation/Frame pacing', 'EmuCore/GS', 'VsyncQueueSize', [
            ('0 Frames (Hard Sync) (optimal frame pacing)', '0'), ('1 Frame', '1'), ('2 Frames', '2'),
            ('3 Frames', '3')
        ]),
    Row('armsx2 advancedframedisplay', 'Advanced frame display',
        'Emulation/Frame pacing', 'EmuCore/GS', 'AdvancedFrameDisplay', ON_OFF),
    Row('armsx2 vsyncenable', 'Vertical sync (VSync)',
        'Emulation/Frame pacing', 'EmuCore/GS', 'VsyncEnable', ON_OFF),
    Row('armsx2 synctohostrefreshrate', 'Sync to host refresh rate',
        'Emulation/Frame pacing', 'EmuCore/GS', 'SyncToHostRefreshRate', ON_OFF),
    Row('armsx2 usevsyncfortiming', 'Use host VSync timing',
        'Emulation/Frame pacing', 'EmuCore/GS', 'UseVSyncForTiming', ON_OFF),
    Row('armsx2 renderer', 'Graphics API',
        'Graphics', 'EmuCore/GS', 'Renderer', [
            ('Automatic (Default)', '-1'), ('OpenGL', '12'), ('Vulkan', '14'), ('Software Renderer', '13'),
            ('Null', '11')
        ]),
    Row('armsx2 aspectratio', 'Aspect ratio',
        'Graphics/Display', 'EmuCore/GS', 'AspectRatio', [
            ('Stretch', 'Stretch'), ('Auto 4:3/3:2', 'Auto 4:3/3:2'), ('4:3', '4:3'), ('16:9', '16:9'),
            ('10:7', '10:7'), ('21:9', '21:9'), ('20:9', '20:9'), ('19.5:9', '19.5:9'), ('Custom', 'Custom')
        ]),
    Row('armsx2 fmvaspectratioswitch', 'FMV aspect ratio override',
        'Graphics/Display', 'EmuCore/GS', 'FMVAspectRatioSwitch', [
            ('Off', 'Off'), ('Auto 4:3/3:2', 'Auto 4:3/3:2'), ('4:3', '4:3'), ('16:9', '16:9'), ('10:7', '10:7'),
            ('21:9', '21:9'), ('20:9', '20:9'), ('19.5:9', '19.5:9'), ('Custom', 'Custom')
        ]),
    Row('armsx2 deinterlace mode', 'Deinterlacing',
        'Graphics/Display', 'EmuCore/GS', 'deinterlace_mode', [
            ('Automatic (Default)', '0'), ('No Deinterlacing', '1'), ('Weave (Top Field First, Sawtooth)', '2'),
            ('Weave (Bottom Field First, Sawtooth)', '3'), ('Bob (Top Field First)', '4'),
            ('Bob (Bottom Field First)', '5'), ('Blend (Top Field First, Half FPS)', '6'),
            ('Blend (Bottom Field First, Half FPS)', '7'), ('Adaptive (Top Field First)', '8'),
            ('Adaptive (Bottom Field First)', '9')
        ]),
    Row('armsx2 disable interlace offset', 'Disable interlace offset',
        'Graphics/Display', 'EmuCore/GS', 'disable_interlace_offset', ON_OFF),
    Row('armsx2 screenshotsize', 'Screenshot resolution',
        'Graphics/Display', 'EmuCore/GS', 'ScreenshotSize', [
            ('Display Resolution (Aspect Corrected)', '0'), ('Internal Resolution (Aspect Corrected)', '1'),
            ('Internal Resolution (No Aspect Correction)', '2')
        ]),
    Row('armsx2 screenshotformat', 'Screenshot format',
        'Graphics/Display', 'EmuCore/GS', 'ScreenshotFormat', [
            ('PNG', '0'), ('JPEG', '1'), ('WebP', '2')
        ]),
    Row('armsx2 screenshotquality', 'Screenshot quality',
        'Graphics/Display', 'EmuCore/GS', 'ScreenshotQuality', [
            ('50%', '50'), ('60%', '60'), ('70%', '70'), ('80%', '80'), ('85%', '85'), ('90%', '90'), ('95%', '95'),
            ('100%', '100')
        ]),
    Row('armsx2 stretchy', 'Vertical stretch',
        'Graphics/Display', 'EmuCore/GS', 'StretchY', [
            ('50%', '50'), ('75%', '75'), ('90%', '90'), ('95%', '95'), ('100%', '100'), ('105%', '105'),
            ('110%', '110'), ('125%', '125'), ('150%', '150'), ('200%', '200'), ('300%', '300')
        ]),
    Row('armsx2 cropleft', 'Crop left',
        'Graphics/Display', 'EmuCore/GS', 'CropLeft', [
            ('0 px', '0'), ('2 px', '2'), ('4 px', '4'), ('6 px', '6'), ('8 px', '8'), ('10 px', '10'),
            ('12 px', '12'), ('16 px', '16'), ('20 px', '20'), ('24 px', '24'), ('32 px', '32'), ('40 px', '40'),
            ('48 px', '48'), ('64 px', '64')
        ]),
    Row('armsx2 croptop', 'Crop top',
        'Graphics/Display', 'EmuCore/GS', 'CropTop', [
            ('0 px', '0'), ('2 px', '2'), ('4 px', '4'), ('6 px', '6'), ('8 px', '8'), ('10 px', '10'),
            ('12 px', '12'), ('16 px', '16'), ('20 px', '20'), ('24 px', '24'), ('32 px', '32'), ('40 px', '40'),
            ('48 px', '48'), ('64 px', '64')
        ]),
    Row('armsx2 cropright', 'Crop right',
        'Graphics/Display', 'EmuCore/GS', 'CropRight', [
            ('0 px', '0'), ('2 px', '2'), ('4 px', '4'), ('6 px', '6'), ('8 px', '8'), ('10 px', '10'),
            ('12 px', '12'), ('16 px', '16'), ('20 px', '20'), ('24 px', '24'), ('32 px', '32'), ('40 px', '40'),
            ('48 px', '48'), ('64 px', '64')
        ]),
    Row('armsx2 cropbottom', 'Crop bottom',
        'Graphics/Display', 'EmuCore/GS', 'CropBottom', [
            ('0 px', '0'), ('2 px', '2'), ('4 px', '4'), ('6 px', '6'), ('8 px', '8'), ('10 px', '10'),
            ('12 px', '12'), ('16 px', '16'), ('20 px', '20'), ('24 px', '24'), ('32 px', '32'), ('40 px', '40'),
            ('48 px', '48'), ('64 px', '64')
        ]),
    Row('armsx2 enablewidescreenpatches', 'Apply widescreen patches',
        'Graphics/Display', 'EmuCore', 'EnableWideScreenPatches', ON_OFF),
    Row('armsx2 enablenointerlacingpatches', 'Apply no-interlacing patches',
        'Graphics/Display', 'EmuCore', 'EnableNoInterlacingPatches', ON_OFF),
    Row('armsx2 integerscaling', 'Integer scaling',
        'Graphics/Display', 'EmuCore/GS', 'IntegerScaling', ON_OFF),
    Row('armsx2 pcrtc offsets', 'Screen offsets',
        'Graphics/Display', 'EmuCore/GS', 'pcrtc_offsets', ON_OFF),
    Row('armsx2 pcrtc overscan', 'Show overscan',
        'Graphics/Display', 'EmuCore/GS', 'pcrtc_overscan', ON_OFF),
    Row('armsx2 trimupscalededges', 'Trim upscaled edges',
        'Graphics/Display', 'EmuCore/GS', 'TrimUpscaledEdges', ON_OFF),
    Row('armsx2 pcrtc antiblur', 'Anti-blur',
        'Graphics/Display', 'EmuCore/GS', 'pcrtc_antiblur', ON_OFF),
    Row('armsx2 upscale multiplier', 'Internal resolution',
        'Graphics/Rendering', 'EmuCore/GS', 'upscale_multiplier', [
            ('0.25x Native', '0.25'), ('0.5x Native', '0.5'), ('0.75x Native', '0.75'), ('Native (PS2)', '1'),
            ('1.25x Native', '1.25'), ('1.5x Native', '1.5'), ('1.75x Native', '1.75'),
            ('2x Native (~720px/HD)', '2'), ('2.25x Native', '2.25'), ('2.5x Native', '2.5'),
            ('2.75x Native', '2.75'), ('3x Native (~1080px/FHD)', '3'), ('3.5x Native', '3.5'),
            ('4x Native (~1440px/QHD)', '4')
        ]),
    Row('armsx2 filter', 'Texture filtering',
        'Graphics/Rendering', 'EmuCore/GS', 'filter', [
            ('Nearest', '0'), ('Bilinear (Forced)', '1'), ('Bilinear (PS2)', '2'),
            ('Bilinear (Forced excluding sprite)', '3')
        ]),
    Row('armsx2 trifilter', 'Trilinear filtering',
        'Graphics/Rendering', 'EmuCore/GS', 'TriFilter', [
            ('Automatic (Default)', '-1'), ('Off (None)', '0'), ('Trilinear (PS2)', '1'), ('Trilinear (Forced)', '2')
        ]),
    Row('armsx2 maxanisotropy', 'Anisotropic filtering',
        'Graphics/Rendering', 'EmuCore/GS', 'MaxAnisotropy', [
            ('Off (Default)', '0'), ('2x', '2'), ('4x', '4'), ('8x', '8'), ('16x', '16')
        ]),
    Row('armsx2 dithering ps2', 'Dithering',
        'Graphics/Rendering', 'EmuCore/GS', 'dithering_ps2', [
            ('Off', '0'), ('Scaled', '1'), ('Unscaled (Default)', '2'), ('Force 32bit', '3')
        ]),
    Row('armsx2 accurate blending unit', 'Blending accuracy',
        'Graphics/Rendering', 'EmuCore/GS', 'accurate_blending_unit', [
            ('Minimum', '0'), ('Basic (Recommended)', '1'), ('Medium', '2'), ('High', '3'), ('Full (Slow)', '4'),
            ('Maximum (Very Slow)', '5')
        ]),
    Row('armsx2 hwaa1', 'AA1',
        'Graphics/Rendering', 'EmuCore/GS', 'HWAA1', ON_OFF),
    Row('armsx2 hwaccuratealphatest', 'Accurate alpha test',
        'Graphics/Rendering', 'EmuCore/GS', 'HWAccurateAlphaTest', ON_OFF),
    Row('armsx2 hw mipmap', 'Mipmapping',
        'Graphics/Rendering', 'EmuCore/GS', 'hw_mipmap', ON_OFF),
    Row('armsx2 hwrov', 'Rasterizer ordered view',
        'Graphics/Rendering', 'EmuCore/GS', 'HWROV', ON_OFF),
    Row('armsx2 extrathreads', 'Software rendering threads',
        'Graphics/Rendering', 'EmuCore/GS', 'extrathreads', [
            ('0', '0'), ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'),
            ('8', '8'), ('9', '9'), ('10', '10')
        ]),
    Row('armsx2 autoflush sw', 'Auto flush (software renderer)',
        'Graphics/Rendering', 'EmuCore/GS', 'autoflush_sw', ON_OFF),
    Row('armsx2 mipmap', 'Mipmapping (software renderer)',
        'Graphics/Rendering', 'EmuCore/GS', 'mipmap', ON_OFF),
    Row('armsx2 userhacks', 'Manual hardware renderer fixes',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks', ON_OFF),
    Row('armsx2 userhacks cpuspriterenderbw', 'CPU sprite render size',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_CPUSpriteRenderBW', [
            ('0 (Disabled)', '0'), ('1 (64 Max Width)', '1'), ('2 (128 Max Width)', '2'), ('3 (192 Max Width)', '3'),
            ('4 (256 Max Width)', '4'), ('5 (320 Max Width)', '5'), ('6 (384 Max Width)', '6'),
            ('7 (448 Max Width)', '7'), ('8 (512 Max Width)', '8'), ('9 (576 Max Width)', '9'),
            ('10 (640 Max Width)', '10')
        ]),
    Row('armsx2 userhacks cpuspriterenderlevel', 'CPU sprite render level',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_CPUSpriteRenderLevel', [
            ('Sprites Only', '0'), ('Sprites/Triangles', '1'), ('Blended Sprites/Triangles', '2')
        ]),
    Row('armsx2 userhacks cpuclutrender', 'Software CLUT render',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_CPUCLUTRender', [
            ('0 (Disabled)', '0'), ('1 (Normal)', '1'), ('2 (Aggressive)', '2')
        ]),
    Row('armsx2 userhacks gputargetclutmode', 'GPU target CLUT',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_GPUTargetCLUTMode', [
            ('Disabled (Default)', '0'), ('Enabled (Exact Match)', '1'), ('Enabled (Check Inside Target)', '2')
        ]),
    Row('armsx2 userhacks skipdraw start', 'Skip draw range start',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_SkipDraw_Start', [
            ('0', '0'), ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('8', '8'),
            ('10', '10'), ('15', '15'), ('20', '20'), ('30', '30'), ('50', '50'), ('100', '100'), ('200', '200'),
            ('500', '500'), ('1000', '1000'), ('5000', '5000')
        ]),
    Row('armsx2 userhacks skipdraw end', 'Skip draw range end',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_SkipDraw_End', [
            ('0', '0'), ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('8', '8'),
            ('10', '10'), ('15', '15'), ('20', '20'), ('30', '30'), ('50', '50'), ('100', '100'), ('200', '200'),
            ('500', '500'), ('1000', '1000'), ('5000', '5000')
        ]),
    Row('armsx2 userhacks autoflushlevel', 'Auto flush',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_AutoFlushLevel', [
            ('Disabled (Default)', '0'), ('Enabled (Sprites Only)', '1'), ('Enabled (All Primitives)', '2')
        ]),
    Row('armsx2 userhacks cpu fb conversion', 'Framebuffer conversion',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_CPU_FB_Conversion', ON_OFF),
    Row('armsx2 userhacks disabledepthsupport', 'Disable depth conversion',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_DisableDepthSupport', ON_OFF),
    Row('armsx2 userhacks disable safe features', 'Disable safe features',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_Disable_Safe_Features', ON_OFF),
    Row('armsx2 userhacks disablerenderfixes', 'Disable render fixes',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_DisableRenderFixes', ON_OFF),
    Row('armsx2 preload frame with gs data', 'Preload frame data',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'preload_frame_with_gs_data', ON_OFF),
    Row('armsx2 userhacks disablepartialinvalidation', 'Disable partial source invalidation',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_DisablePartialInvalidation', ON_OFF),
    Row('armsx2 userhacks textureinsidert', 'Texture inside RT',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_TextureInsideRt', [
            ('Disabled', '0'), ('Inside Target', '1'), ('Merge Targets', '2')
        ]),
    Row('armsx2 userhacks readtconclose', 'Read targets when closing',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_ReadTCOnClose', ON_OFF),
    Row('armsx2 userhacks estimatetextureregion', 'Estimate texture region',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_EstimateTextureRegion', ON_OFF),
    Row('armsx2 userhacks rewritelargest', 'Rewrite large ST',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_RewriteLargeST', ON_OFF),
    Row('armsx2 paltex', 'GPU palette conversion',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'paltex', ON_OFF),
    Row('armsx2 userhacks drawbuffering', 'Draw buffering',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_DrawBuffering', ON_OFF),
    Row('armsx2 userhacks limit24bitdepth', 'Limit depth to 24 bits',
        'Graphics/Hardware fixes', 'EmuCore/GS', 'UserHacks_Limit24BitDepth', [
            ('Disabled (Default)', '0'), ('Prioritize Upper Bits', '1'), ('Prioritize Lower Bits', '2')
        ]),
    Row('armsx2 userhacks halfpixeloffset', 'Half pixel offset',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_HalfPixelOffset', [
            ('Off (Default)', '0'), ('Normal (Vertex)', '1'), ('Special (Texture)', '2'),
            ('Special (Texture - Aggressive)', '3'), ('Align to Native', '4'),
            ('Align to Native - with Texture Offset', '5')
        ]),
    Row('armsx2 userhacks native scaling', 'Native scaling',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_native_scaling', [
            ('Off (Default)', '0'), ('Normal', '1'), ('Aggressive', '2'), ('Normal (Maintain Upscale)', '3'),
            ('Aggressive (Maintain Upscale)', '4')
        ]),
    Row('armsx2 userhacks round sprite offset', 'Round sprite',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_round_sprite_offset', [
            ('Off (Default)', '0'), ('Half', '1'), ('Full', '2')
        ]),
    Row('armsx2 userhacks bilinearhack', 'Bilinear dirty upscale',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_BilinearHack', [
            ('Automatic (Default)', '0'), ('Force Bilinear', '1'), ('Force Nearest', '2')
        ]),
    Row('armsx2 userhacks tcoffsetx', 'Texture offset X',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_TCOffsetX', [
            ('-4096', '-4096'), ('-2048', '-2048'), ('-1024', '-1024'), ('-512', '-512'), ('-256', '-256'),
            ('-128', '-128'), ('-64', '-64'), ('-32', '-32'), ('-16', '-16'), ('-8', '-8'), ('0', '0'), ('8', '8'),
            ('16', '16'), ('32', '32'), ('64', '64'), ('128', '128'), ('256', '256'), ('500', '500'), ('512', '512'),
            ('1000', '1000'), ('1024', '1024'), ('2048', '2048'), ('4096', '4096')
        ]),
    Row('armsx2 userhacks tcoffsety', 'Texture offset Y',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_TCOffsetY', [
            ('-4096', '-4096'), ('-2048', '-2048'), ('-1024', '-1024'), ('-512', '-512'), ('-256', '-256'),
            ('-128', '-128'), ('-64', '-64'), ('-32', '-32'), ('-16', '-16'), ('-8', '-8'), ('0', '0'), ('8', '8'),
            ('16', '16'), ('32', '32'), ('64', '64'), ('128', '128'), ('256', '256'), ('500', '500'), ('512', '512'),
            ('1000', '1000'), ('1024', '1024'), ('2048', '2048'), ('4096', '4096')
        ]),
    Row('armsx2 userhacks align sprite x', 'Align sprite',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_align_sprite_X', ON_OFF),
    Row('armsx2 userhacks merge pp sprite', 'Merge sprite',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_merge_pp_sprite', ON_OFF),
    Row('armsx2 userhacks forceevenspriteposition', 'Force even sprite position',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_ForceEvenSpritePosition', ON_OFF),
    Row('armsx2 userhacks nativepalettedraw', 'Unscaled palette texture draws',
        'Graphics/Upscaling fixes', 'EmuCore/GS', 'UserHacks_NativePaletteDraw', ON_OFF),
    Row('armsx2 loadtexturereplacements', 'Load textures',
        'Graphics/Textures', 'EmuCore/GS', 'LoadTextureReplacements', ON_OFF),
    Row('armsx2 loadtexturereplacementsasync', 'Asynchronous texture loading',
        'Graphics/Textures', 'EmuCore/GS', 'LoadTextureReplacementsAsync', ON_OFF),
    Row('armsx2 precachetexturereplacements', 'Precache textures',
        'Graphics/Textures', 'EmuCore/GS', 'PrecacheTextureReplacements', ON_OFF),
    Row('armsx2 textureupscale', 'Upscale textures',
        'Graphics/Textures', 'EmuCore/GS', 'TextureUpscale', [
            ('Off (Default)', '0'), ('RAISR 2x', '1'), ('RAISR 4x', '2')
        ]),
    Row('armsx2 dumpreplaceabletextures', 'Dump textures',
        'Graphics/Textures', 'EmuCore/GS', 'DumpReplaceableTextures', ON_OFF),
    Row('armsx2 dumpreplaceablemipmaps', 'Dump mipmaps',
        'Graphics/Textures', 'EmuCore/GS', 'DumpReplaceableMipmaps', ON_OFF),
    Row('armsx2 dumptextureswithfmvactive', 'Dump FMV textures',
        'Graphics/Textures', 'EmuCore/GS', 'DumpTexturesWithFMVActive', ON_OFF),
    Row('armsx2 fxaa', 'FXAA',
        'Graphics/Post-processing', 'EmuCore/GS', 'fxaa', ON_OFF),
    Row('armsx2 casmode', 'Contrast adaptive sharpening',
        'Graphics/Post-processing', 'EmuCore/GS', 'CASMode', [
            ('None (Default)', '0'), ('Sharpen Only (Internal Resolution)', '1'),
            ('Sharpen and Resize (Display Resolution)', '2')
        ]),
    Row('armsx2 cassharpness', 'Sharpness',
        'Graphics/Post-processing', 'EmuCore/GS', 'CASSharpness', [
            ('0%', '0'), ('10%', '10'), ('20%', '20'), ('30%', '30'), ('40%', '40'), ('50%', '50'), ('60%', '60'),
            ('70%', '70'), ('80%', '80'), ('90%', '90'), ('100%', '100')
        ]),
    Row('armsx2 shadeboost', 'Shade boost',
        'Graphics/Post-processing', 'EmuCore/GS', 'ShadeBoost', ON_OFF),
    Row('armsx2 shadeboost brightness', 'Brightness',
        'Graphics/Post-processing', 'EmuCore/GS', 'ShadeBoost_Brightness', [
            ('1', '1'), ('10', '10'), ('20', '20'), ('30', '30'), ('40', '40'), ('50', '50'), ('60', '60'),
            ('70', '70'), ('80', '80'), ('90', '90'), ('100', '100')
        ]),
    Row('armsx2 shadeboost contrast', 'Contrast',
        'Graphics/Post-processing', 'EmuCore/GS', 'ShadeBoost_Contrast', [
            ('1', '1'), ('10', '10'), ('20', '20'), ('30', '30'), ('40', '40'), ('50', '50'), ('60', '60'),
            ('70', '70'), ('80', '80'), ('90', '90'), ('100', '100')
        ]),
    Row('armsx2 shadeboost gamma', 'Gamma',
        'Graphics/Post-processing', 'EmuCore/GS', 'ShadeBoost_Gamma', [
            ('1', '1'), ('10', '10'), ('20', '20'), ('30', '30'), ('40', '40'), ('50', '50'), ('60', '60'),
            ('70', '70'), ('80', '80'), ('90', '90'), ('100', '100')
        ]),
    Row('armsx2 shadeboost saturation', 'Saturation',
        'Graphics/Post-processing', 'EmuCore/GS', 'ShadeBoost_Saturation', [
            ('1', '1'), ('10', '10'), ('20', '20'), ('30', '30'), ('40', '40'), ('50', '50'), ('60', '60'),
            ('70', '70'), ('80', '80'), ('90', '90'), ('100', '100')
        ]),
    Row('armsx2 tvshader', 'TV shader',
        'Graphics/Post-processing', 'EmuCore/GS', 'TVShader', [
            ('None (Default)', '0'), ('Scanline Filter', '1'), ('Diagonal Filter', '2'), ('Triangular Filter', '3'),
            ('Wave Filter', '4'), ('Lottes CRT', '5'), ('4xRGSS', '6'), ('NxAGSS', '7')
        ]),
    Row('armsx2 skipduplicateframes', 'Skip presenting duplicate frames',
        'Graphics/Advanced', 'EmuCore/GS', 'SkipDuplicateFrames', ON_OFF),
    Row('armsx2 disablemailboxpresentation', 'Disable mailbox presentation',
        'Graphics/Advanced', 'EmuCore/GS', 'DisableMailboxPresentation', ON_OFF),
    Row('armsx2 useblitswapchain', 'Use blit swap chain',
        'Graphics/Advanced', 'EmuCore/GS', 'UseBlitSwapChain', ON_OFF),
    Row('armsx2 extendedupscalingmultipliers', 'Extended upscaling multipliers',
        'Graphics/Advanced', 'EmuCore/GS', 'ExtendedUpscalingMultipliers', ON_OFF),
    Row('armsx2 hwdownloadmode', 'Hardware download mode',
        'Graphics/Advanced', 'EmuCore/GS', 'HWDownloadMode', [
            ('Accurate (Recommended)', '0'), ('Accurate Force Full (Can Reduce Readbacks)', '1'),
            ('Disable Readbacks (Synchronize GS Thread)', '2'), ('Unsynchronized (Non-Deterministic)', '3'),
            ('Disabled (Ignore Transfers)', '4'), ('Asynchronous (Experimental, Readback Lags A Frame)', '5')
        ]),
    Row('armsx2 gssplitchoice', 'GS multi-threading',
        'Graphics/Advanced', 'EmuCore/GS', 'GSSplitChoice', [
            ('Auto', '0'), ('On', '1'), ('Off', '2')
        ]),
    Row('armsx2 exclusivefullscreencontrol', 'Allow exclusive fullscreen',
        'Graphics/Advanced', 'EmuCore/GS', 'ExclusiveFullscreenControl', [
            ('Automatic (Default)', '-1'), ('Force Disabled', '0'), ('Force Enabled', '1')
        ]),
    Row('armsx2 overridetexturebarriers', 'Override texture barriers',
        'Graphics/Advanced', 'EmuCore/GS', 'OverrideTextureBarriers', [
            ('Automatic (Default)', '-1'), ('Force Disabled', '0'), ('Force Enabled', '1')
        ]),
    Row('armsx2 gsdumpcompression', 'GS dump compression',
        'Graphics/Advanced', 'EmuCore/GS', 'GSDumpCompression', [
            ('Uncompressed', '0'), ('LZMA (xz)', '1'), ('Zstandard (zst)', '2')
        ]),
    Row('armsx2 disableframebufferfetch', 'Disable framebuffer fetch',
        'Graphics/Advanced', 'EmuCore/GS', 'DisableFramebufferFetch', ON_OFF),
    Row('armsx2 disableswapchainprerotation', 'Disable swap chain pre-rotation',
        'Graphics/Advanced', 'EmuCore/GS', 'DisableSwapChainPreRotation', ON_OFF),
    Row('armsx2 coalescerenderpasses', 'Coalesce render passes',
        'Graphics/Advanced', 'EmuCore/GS', 'CoalesceRenderPasses', ON_OFF),
    Row('armsx2 disableshadercache', 'Disable shader cache',
        'Graphics/Advanced', 'EmuCore/GS', 'DisableShaderCache', ON_OFF),
    Row('armsx2 disablevertexshaderexpand', 'Disable vertex shader expand',
        'Graphics/Advanced', 'EmuCore/GS', 'DisableVertexShaderExpand', ON_OFF),
    Row('armsx2 hwrovbarriersvk', 'ROV barriers (Vulkan)',
        'Graphics/Advanced', 'EmuCore/GS', 'HWROVBarriersVK', ON_OFF),
    Row('armsx2 hwspincpuforreadbacks', 'Spin CPU during readbacks',
        'Graphics/Advanced', 'EmuCore/GS', 'HWSpinCPUForReadbacks', ON_OFF),
    Row('armsx2 hwspingpuforreadbacks', 'Spin GPU during readbacks',
        'Graphics/Advanced', 'EmuCore/GS', 'HWSpinGPUForReadbacks', ON_OFF),
    Row('armsx2 texture preloading', 'Texture preloading',
        'Graphics/Advanced', 'EmuCore/GS', 'texture_preloading', [
            ('None', '0'), ('Partial', '1'), ('Full (Hash Cache)', '2')
        ]),
    Row('armsx2 frameratentsc', 'NTSC frame rate',
        'Graphics/Advanced', 'EmuCore/GS', 'FrameRateNTSC', [
            ('29.97 Hz', '29.97'), ('50 Hz', '50'), ('59.94 Hz', '59.94'), ('60 Hz', '60')
        ]),
    Row('armsx2 frameratepal', 'PAL frame rate',
        'Graphics/Advanced', 'EmuCore/GS', 'FrameRatePAL', [
            ('25 Hz', '25'), ('50 Hz', '50'), ('59.94 Hz', '59.94'), ('60 Hz', '60')
        ]),
    Row('armsx2 osdscale', 'OSD scale',
        'On-screen display', 'EmuCore/GS', 'OsdScale', [
            ('50%', '50'), ('75%', '75'), ('100%', '100'), ('125%', '125'), ('150%', '150'), ('175%', '175'),
            ('200%', '200'), ('250%', '250'), ('300%', '300')
        ]),
    Row('armsx2 osdmargin', 'OSD margin',
        'On-screen display', 'EmuCore/GS', 'OsdMargin', [
            ('0 px', '0'), ('5 px', '5'), ('10 px', '10'), ('15 px', '15'), ('20 px', '20'), ('30 px', '30'),
            ('50 px', '50')
        ]),
    Row('armsx2 osdmessagespos', 'OSD messages position',
        'On-screen display', 'EmuCore/GS', 'OsdMessagesPos', [
            ('None', '0'), ('Top Left', '1'), ('Top Center', '2'), ('Top Right', '3'), ('Center Left', '4'),
            ('Center', '5'), ('Center Right', '6'), ('Bottom Left', '7'), ('Bottom Center', '8'),
            ('Bottom Right', '9')
        ]),
    Row('armsx2 osdperformancepos', 'OSD performance position',
        'On-screen display', 'EmuCore/GS', 'OsdPerformancePos', [
            ('None', '0'), ('Top Left', '1'), ('Top Center', '2'), ('Top Right', '3'), ('Center Left', '4'),
            ('Center', '5'), ('Center Right', '6'), ('Bottom Left', '7'), ('Bottom Center', '8'),
            ('Bottom Right', '9')
        ]),
    Row('armsx2 osdboldtext', 'Bold OSD text',
        'On-screen display', 'EmuCore/GS', 'OsdBoldText', ON_OFF),
    Row('armsx2 osdshowversion', 'Show ARMSX2 version',
        'On-screen display', 'EmuCore/GS', 'OsdShowVersion', ON_OFF),
    Row('armsx2 osdshowspeed', 'Show speed percentages',
        'On-screen display', 'EmuCore/GS', 'OsdShowSpeed', ON_OFF),
    Row('armsx2 osdshowfps', 'Show FPS',
        'On-screen display', 'EmuCore/GS', 'OsdShowFPS', ON_OFF),
    Row('armsx2 osdshowvps', 'Show VPS',
        'On-screen display', 'EmuCore/GS', 'OsdShowVPS', ON_OFF),
    Row('armsx2 osdshowresolution', 'Show resolution',
        'On-screen display', 'EmuCore/GS', 'OsdShowResolution', ON_OFF),
    Row('armsx2 osdshowhardwareinfo', 'Show hardware info',
        'On-screen display', 'EmuCore/GS', 'OsdShowHardwareInfo', ON_OFF),
    Row('armsx2 osdshowgsstats', 'Show GS statistics',
        'On-screen display', 'EmuCore/GS', 'OsdShowGSStats', ON_OFF),
    Row('armsx2 osdshowcpu', 'Show CPU usage',
        'On-screen display', 'EmuCore/GS', 'OsdShowCPU', ON_OFF),
    Row('armsx2 osdshowgpu', 'Show GPU usage',
        'On-screen display', 'EmuCore/GS', 'OsdShowGPU', ON_OFF),
    Row('armsx2 osdshowindicators', 'Show status indicators',
        'On-screen display', 'EmuCore/GS', 'OsdShowIndicators', ON_OFF),
    Row('armsx2 osdshowgpudebug', 'Show GPU debug info',
        'On-screen display', 'EmuCore/GS', 'OsdShowGPUDebug', ON_OFF),
    Row('armsx2 osdshowgpustats', 'Show GPU pipeline statistics',
        'On-screen display', 'EmuCore/GS', 'OsdShowGPUStats', ON_OFF),
    Row('armsx2 osdshowframetimes', 'Show frame times',
        'On-screen display', 'EmuCore/GS', 'OsdShowFrameTimes', ON_OFF),
    Row('armsx2 osdshowsettings', 'Show settings',
        'On-screen display', 'EmuCore/GS', 'OsdShowSettings', ON_OFF),
    Row('armsx2 osdshowpatches', 'Show patches',
        'On-screen display', 'EmuCore/GS', 'OsdshowPatches', ON_OFF),
    Row('armsx2 osdshowinputs', 'Show inputs',
        'On-screen display', 'EmuCore/GS', 'OsdShowInputs', ON_OFF),
    Row('armsx2 osdshowinputrec', 'Show input recording status',
        'On-screen display', 'EmuCore/GS', 'OsdShowInputRec', ON_OFF),
    Row('armsx2 osdshowtexturereplacements', 'Show texture replacement status',
        'On-screen display', 'EmuCore/GS', 'OsdShowTextureReplacements', ON_OFF),
    Row('armsx2 warnaboutunsafesettings', 'Warn about unsafe settings',
        'On-screen display', 'EmuCore', 'WarnAboutUnsafeSettings', ON_OFF),
    Row('armsx2 standardvolume', 'Standard volume',
        'Audio', 'SPU2/Output', 'StandardVolume', [
            ('0%', '0'), ('10%', '10'), ('20%', '20'), ('30%', '30'), ('40%', '40'), ('50%', '50'), ('60%', '60'),
            ('70%', '70'), ('80%', '80'), ('90%', '90'), ('100%', '100'), ('110%', '110'), ('120%', '120'),
            ('130%', '130'), ('140%', '140'), ('150%', '150'), ('160%', '160'), ('170%', '170'), ('180%', '180'),
            ('190%', '190'), ('200%', '200')
        ]),
    Row('armsx2 fastforwardvolume', 'Fast forward volume',
        'Audio', 'SPU2/Output', 'FastForwardVolume', [
            ('0%', '0'), ('10%', '10'), ('20%', '20'), ('30%', '30'), ('40%', '40'), ('50%', '50'), ('60%', '60'),
            ('70%', '70'), ('80%', '80'), ('90%', '90'), ('100%', '100'), ('110%', '110'), ('120%', '120'),
            ('130%', '130'), ('140%', '140'), ('150%', '150'), ('160%', '160'), ('170%', '170'), ('180%', '180'),
            ('190%', '190'), ('200%', '200')
        ]),
    Row('armsx2 outputmuted', 'Mute all sound',
        'Audio', 'SPU2/Output', 'OutputMuted', ON_OFF),
    Row('armsx2 backend', 'Backend',
        'Audio', 'SPU2/Output', 'Backend', [
            ('Null (No Output)', 'Null'), ('Cubeb', 'Cubeb'), ('SDL', 'SDL'), ('Oboe', 'Oboe')
        ]),
    Row('armsx2 expansionmode', 'Expansion mode',
        'Audio', 'SPU2/Output', 'ExpansionMode', [
            ('Disabled (Stereo)', 'Disabled'), ('Stereo with LFE', 'StereoLFE'), ('Quadraphonic', 'Quadraphonic'),
            ('Quadraphonic with LFE', 'QuadraphonicLFE'), ('5.1 Surround', 'Surround51'),
            ('7.1 Surround', 'Surround71')
        ]),
    Row('armsx2 syncmode', 'Synchronization',
        'Audio', 'SPU2/Output', 'SyncMode', [
            ('Disabled (Noisy)', 'Disabled'), ('TimeStretch (Recommended)', 'TimeStretch')
        ]),
    Row('armsx2 bufferms', 'Buffer size',
        'Audio', 'SPU2/Output', 'BufferMS', [
            ('10 ms', '10'), ('20 ms', '20'), ('30 ms', '30'), ('40 ms', '40'), ('50 ms', '50'), ('60 ms', '60'),
            ('80 ms', '80'), ('100 ms', '100'), ('150 ms', '150'), ('200 ms', '200'), ('300 ms', '300'),
            ('500 ms', '500')
        ]),
    Row('armsx2 outputlatencyms', 'Output latency',
        'Audio', 'SPU2/Output', 'OutputLatencyMS', [
            ('1 ms', '1'), ('5 ms', '5'), ('10 ms', '10'), ('15 ms', '15'), ('20 ms', '20'), ('30 ms', '30'),
            ('40 ms', '40'), ('50 ms', '50'), ('60 ms', '60'), ('80 ms', '80'), ('100 ms', '100'), ('150 ms', '150'),
            ('200 ms', '200')
        ]),
    Row('armsx2 outputlatencyminimal', 'Minimal output latency',
        'Audio', 'SPU2/Output', 'OutputLatencyMinimal', ON_OFF),
    Row('armsx2 enablesystemconsole', 'System console',
        'Advanced/Logging', 'Logging', 'EnableSystemConsole', ON_OFF),
    Row('armsx2 enablefilelogging', 'File logging',
        'Advanced/Logging', 'Logging', 'EnableFileLogging', ON_OFF),
    Row('armsx2 enableverbose', 'Verbose logging',
        'Advanced/Logging', 'Logging', 'EnableVerbose', ON_OFF),
    Row('armsx2 enabletimestamps', 'Log timestamps',
        'Advanced/Logging', 'Logging', 'EnableTimestamps', ON_OFF),
    Row('armsx2 enableeeconsole', 'EE console',
        'Advanced/Logging', 'Logging', 'EnableEEConsole', ON_OFF),
    Row('armsx2 enableiopconsole', 'IOP console',
        'Advanced/Logging', 'Logging', 'EnableIOPConsole', ON_OFF),
    Row('armsx2 cdvdverbosereads', 'CDVD verbose reads',
        'Advanced/Logging', 'EmuCore', 'CdvdVerboseReads', ON_OFF),
    Row('armsx2 fpu roundmode', 'Rounding mode',
        'Advanced/Emotion Engine', 'EmuCore/CPU', 'FPU.Roundmode', [
            ('Nearest', '0'), ('Negative', '1'), ('Positive', '2'), ('Chop/Zero (Default)', '3')
        ]),
    Row('armsx2 fpudiv roundmode', 'Division rounding mode',
        'Advanced/Emotion Engine', 'EmuCore/CPU', 'FPUDiv.Roundmode', [
            ('Nearest (Default)', '0'), ('Negative', '1'), ('Positive', '2'), ('Chop/Zero', '3')
        ]),
    Row('armsx2 fpuoverflow', 'Clamping mode',
        'Advanced/Emotion Engine', 'EmuCore/CPU/Recompiler', ('fpuOverflow', 'fpuExtraOverflow', 'fpuFullMode', 'fpuExactMode'), [
            ('None', '0'), ('Normal (Default)', '1'), ('Extra + Preserve Sign', '2'), ('Full', '3'), ('Exact', '4')
        ], multi=[
            (False, False, False, False), (True, False, False, False), (True, True, False, False),
            (True, True, True, False), (True, True, True, True)
        ]),
    Row('armsx2 enableee', 'EE recompiler',
        'Advanced/Emotion Engine', 'EmuCore/CPU/Recompiler', 'EnableEE', ON_OFF),
    Row('armsx2 enableeecache', 'Enable cache (slow)',
        'Advanced/Emotion Engine', 'EmuCore/CPU/Recompiler', 'EnableEECache', ON_OFF),
    Row('armsx2 intcstat', 'INTC spin detection',
        'Advanced/Emotion Engine', 'EmuCore/Speedhacks', 'IntcStat', ON_OFF),
    Row('armsx2 waitloop', 'Wait loop detection',
        'Advanced/Emotion Engine', 'EmuCore/Speedhacks', 'WaitLoop', ON_OFF),
    Row('armsx2 enablefastmem', 'Enable fast memory access',
        'Advanced/Emotion Engine', 'EmuCore/CPU/Recompiler', 'EnableFastmem', ON_OFF),
    Row('armsx2 pauseontlbmiss', 'Pause on TLB miss',
        'Advanced/Emotion Engine', 'EmuCore/CPU/Recompiler', 'PauseOnTLBMiss', ON_OFF),
    Row('armsx2 extramemory', 'Enable extended RAM (dev console)',
        'Advanced/Emotion Engine', 'EmuCore/CPU', 'ExtraMemory', ON_OFF),
    Row('armsx2 fpuguardedaddsub', 'FPU add/sub guard bits',
        'Advanced/Emotion Engine', 'EmuCore/CPU/Recompiler', 'fpuGuardedAddSub', ON_OFF),
    Row('armsx2 vu0 roundmode', 'VU0 rounding mode',
        'Advanced/Vector units', 'EmuCore/CPU', 'VU0.Roundmode', [
            ('Nearest', '0'), ('Negative', '1'), ('Positive', '2'), ('Chop/Zero (Default)', '3')
        ]),
    Row('armsx2 vu0overflow', 'VU0 clamping mode',
        'Advanced/Vector units', 'EmuCore/CPU/Recompiler', ('vu0Overflow', 'vu0ExtraOverflow', 'vu0SignOverflow', 'vu0ExactMode'), [
            ('None', '0'), ('Normal (Default)', '1'), ('Extra', '2'), ('Extra + Preserve Sign', '3'), ('Exact', '4')
        ], multi=[
            (False, False, False, False), (True, False, False, False), (True, True, False, False),
            (True, True, True, False), (True, True, True, True)
        ]),
    Row('armsx2 vu1 roundmode', 'VU1 rounding mode',
        'Advanced/Vector units', 'EmuCore/CPU', 'VU1.Roundmode', [
            ('Nearest', '0'), ('Negative', '1'), ('Positive', '2'), ('Chop/Zero (Default)', '3')
        ]),
    Row('armsx2 vu1overflow', 'VU1 clamping mode',
        'Advanced/Vector units', 'EmuCore/CPU/Recompiler', ('vu1Overflow', 'vu1ExtraOverflow', 'vu1SignOverflow', 'vu1ExactMode'), [
            ('None', '0'), ('Normal (Default)', '1'), ('Extra', '2'), ('Extra + Preserve Sign', '3'), ('Exact', '4')
        ], multi=[
            (False, False, False, False), (True, False, False, False), (True, True, False, False),
            (True, True, True, False), (True, True, True, True)
        ]),
    Row('armsx2 enablevu0', 'Enable VU0 recompiler (micro mode)',
        'Advanced/Vector units', 'EmuCore/CPU/Recompiler', 'EnableVU0', ON_OFF),
    Row('armsx2 enablevu1', 'Enable VU1 recompiler',
        'Advanced/Vector units', 'EmuCore/CPU/Recompiler', 'EnableVU1', ON_OFF),
    Row('armsx2 vuflaghack', 'mVU flag hack',
        'Advanced/Vector units', 'EmuCore/Speedhacks', 'vuFlagHack', ON_OFF),
    Row('armsx2 vu1instant', 'Enable instant VU1',
        'Advanced/Vector units', 'EmuCore/Speedhacks', 'vu1Instant', ON_OFF),
    Row('armsx2 enableiop', 'IOP recompiler',
        'Advanced/I-O processor', 'EmuCore/CPU/Recompiler', 'EnableIOP', ON_OFF),
    Row('armsx2 enablegamefixes', 'Enable game fixes',
        'Advanced', 'EmuCore', 'EnableGameFixes', ON_OFF),
    Row('armsx2 enablepatches', 'Enable compatibility patches',
        'Advanced', 'EmuCore', 'EnablePatches', ON_OFF),
    Row('armsx2 savestatecompressiontype', 'Compression method',
        'Advanced/Save states', 'EmuCore', 'SavestateCompressionType', [
            ('Uncompressed', '0'), ('Deflate', '1'), ('Zstandard', '2')
        ]),
    Row('armsx2 savestatecompressionratio', 'Compression level',
        'Advanced/Save states', 'EmuCore', 'SavestateCompressionRatio', [
            ('Low (Fast)', '0'), ('Medium (Recommended)', '1'), ('High', '2'),
            ('Very High (Slow, Not Recommended)', '3')
        ]),
    Row('armsx2 usedebugdevice', 'Use debug device',
        'Advanced/Graphics debugging', 'EmuCore/GS', 'UseDebugDevice', ON_OFF),
    Row('armsx2 usedebugblend', 'Use debug blend',
        'Advanced/Graphics debugging', 'EmuCore/GS', 'UseDebugBlend', ON_OFF),
    Row('armsx2 enablepine', 'Enable PINE',
        'Advanced', 'EmuCore', 'EnablePINE', ON_OFF),
    Row('armsx2 softwarerendererfmvhack', 'Use software renderer for FMVs',
        'Game fixes', 'EmuCore/Gamefixes', 'SoftwareRendererFMVHack', ON_OFF),
    Row('armsx2 skipmpeghack', 'Skip MPEG hack',
        'Game fixes', 'EmuCore/Gamefixes', 'SkipMPEGHack', ON_OFF),
    Row('armsx2 goemontlbhack', 'Preload TLB hack',
        'Game fixes', 'EmuCore/Gamefixes', 'GoemonTlbHack', ON_OFF),
    Row('armsx2 eetiminghack', 'EE timing hack',
        'Game fixes', 'EmuCore/Gamefixes', 'EETimingHack', ON_OFF),
    Row('armsx2 instantdmahack', 'Instant DMA hack',
        'Game fixes', 'EmuCore/Gamefixes', 'InstantDMAHack', ON_OFF),
    Row('armsx2 ophflaghack', 'OPH flag hack',
        'Game fixes', 'EmuCore/Gamefixes', 'OPHFlagHack', ON_OFF),
    Row('armsx2 giffifohack', 'Emulate GIF FIFO',
        'Game fixes', 'EmuCore/Gamefixes', 'GIFFIFOHack', ON_OFF),
    Row('armsx2 dmabusyhack', 'DMA busy hack',
        'Game fixes', 'EmuCore/Gamefixes', 'DMABusyHack', ON_OFF),
    Row('armsx2 vif1stallhack', 'Delay VIF1 stalls',
        'Game fixes', 'EmuCore/Gamefixes', 'VIF1StallHack', ON_OFF),
    Row('armsx2 viffifohack', 'Emulate VIF FIFO',
        'Game fixes', 'EmuCore/Gamefixes', 'VIFFIFOHack', ON_OFF),
    Row('armsx2 fullvu0synchack', 'Full VU0 synchronization',
        'Game fixes', 'EmuCore/Gamefixes', 'FullVU0SyncHack', ON_OFF),
    Row('armsx2 ibithack', 'VU I bit hack',
        'Game fixes', 'EmuCore/Gamefixes', 'IbitHack', ON_OFF),
    Row('armsx2 vuaddsubhack', 'VU add hack',
        'Game fixes', 'EmuCore/Gamefixes', 'VuAddSubHack', ON_OFF),
    Row('armsx2 vuoverflowhack', 'VU overflow hack',
        'Game fixes', 'EmuCore/Gamefixes', 'VUOverflowHack', ON_OFF),
    Row('armsx2 vusynchack', 'VU sync',
        'Game fixes', 'EmuCore/Gamefixes', 'VUSyncHack', ON_OFF),
    Row('armsx2 xgkickhack', 'VU XGKick sync',
        'Game fixes', 'EmuCore/Gamefixes', 'XgKickHack', ON_OFF),
    Row('armsx2 blitinternalfpshack', 'Force blit internal FPS detection',
        'Game fixes', 'EmuCore/Gamefixes', 'BlitInternalFPSHack', ON_OFF),
]


BY_NAME = {r.name: r for r in TABLE}

# Setting one of these by hand turns ARMSX2's Auto-tune off for the game, as ARMSX2's own menu does (its settings page
# writes AutoTune=false beside them), so Auto-tune doesn't step it back. Unless the Auto-tune row is set itself.
AUTOTUNED = {"upscale_multiplier", "HWDownloadMode", "accurate_blending_unit"}
# The Hardware fixes and Upscaling fixes rows apply only with Manual hardware renderer fixes on: one set turns it on.
USERHACKS = {r.key for r in TABLE if r.group.startswith("Graphics/") and r.group.endswith("fixes")} - {"UserHacks"}

# The 13 rows ARMSX2 had before (start_armsx2.sh read them under these names and wrote PCSX2.ini itself), and how each
# old value is said now: post-update copies a <system>.<old> or <system>["<rom>"].<old> to the new name, once.
LEGACY = {
    "aspect_ratio": ("armsx2 aspectratio", {"0": "4:3", "1": "16:9", "2": "Stretch"}),
    "bilinear_filtering": ("armsx2 filter", {"0": "0", "1": "1", "2": "2", "3": "3"}),
    "ee_cycle_rate": ("armsx2 eecyclerate", {str(i): str(i - 3) for i in range(7)}),
    "ee_cycle_skip": ("armsx2 eecycleskip", {"0": "0", "1": "1", "2": "2", "3": "3"}),
    # 3.0.3 added "Accurate force full" as 1: the old 1, 2 and 3 moved up one
    "hw_download_mode": ("armsx2 hwdownloadmode", {"0": "0", "1": "2", "2": "3", "3": "4"}),
    "graphics_backend": ("armsx2 renderer", {"0": "-1", "1": "12", "2": "14", "3": "13"}),
    "internal_resolution": ("armsx2 upscale multiplier", {"0": "1"}),   # 0 was "unset": 1x; the rest below
    "show_fps": ("armsx2 osdshowfps", {"true": "true", "false": "false"}),
    "enable_widescreen_patches": ("armsx2 enablewidescreenpatches", {"true": "true", "false": "false"}),
    "vsync": ("armsx2 vsyncenable", {"1": "true", "0": "false"}),
    "integer_scaling": ("armsx2 integerscaling", {"1": "true", "0": "false"}),
    "blending_accuracy": ("armsx2 accurate blending unit", {str(i): str(i) for i in range(6)}),
}
LEGACY["internal_resolution"][1].update({v: v for _, v in BY_NAME["armsx2 upscale multiplier"].choices})


def cfg_key(name):
    return name.replace(" ", "_")


# --- PCSX2.ini ------------------------------------------------------------------------------------------------------
def ini_read(path=INI):
    try:
        return open(path, encoding="utf-8", errors="replace").read().splitlines()
    except FileNotFoundError:
        return []


def _span(lines, section):
    head = "[" + section + "]"
    start = next((i for i, line in enumerate(lines) if line.strip() == head), None)
    if start is None:
        return None, None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
    return start, end


def ini_get(lines, section, key):
    start, end = _span(lines, section)
    if start is None:
        return None
    for i in range(start + 1, end):
        k, sep, v = lines[i].partition("=")
        if sep and k.strip() == key:
            return v.strip()
    return None


def ini_set(lines, section, key, value):
    """Replace the key in its section, add it, or (value None) delete it. ARMSX2 writes `Key = value`."""
    start, end = _span(lines, section)
    if start is None:
        if value is None:
            return
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", "", "[" + section + "]", f"{key} = {value}"]
        return
    hit = next((i for i in range(start + 1, end) if lines[i].partition("=")[1] and lines[i].partition("=")[0].strip() == key),
               None)
    if value is None:
        if hit is not None:
            del lines[hit]
    elif hit is not None:
        lines[hit] = f"{key} = {value}"
    else:
        last = end
        while last > start + 1 and not lines[last - 1].strip():
            last -= 1
        lines.insert(last, f"{key} = {value}")


def ini_write(lines, path=INI):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".asgard-tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, path)


# --- the record of what Asgard wrote --------------------------------------------------------------------------------
def load_applied():
    try:
        return json.load(open(APPLIED))
    except (OSError, ValueError):
        return []


def save_applied(entries):
    os.makedirs(os.path.dirname(APPLIED), exist_ok=True)
    tmp = APPLIED + ".tmp"
    with open(tmp, "w") as f:
        json.dump(entries, f)
    os.replace(tmp, APPLIED)


def put_back(lines):
    """Undo the last launch's writes: each key Asgard wrote that still holds what it wrote gets the value it replaced
    back (or goes, if there was none). A key that holds something else was changed in ARMSX2's own menu: it stays."""
    for e in reversed(load_applied()):
        if ini_get(lines, e["section"], e["key"]) == e["wrote"]:
            ini_set(lines, e["section"], e["key"], e["own"])


def write(lines, entries, section, key, value):
    """Write one value for this launch, recording what it replaced (the first time this launch touches the key)."""
    if not any(e["section"] == section and e["key"] == key for e in entries):
        entries.append({"section": section, "key": key, "own": ini_get(lines, section, key), "wrote": value})
    else:
        next(e for e in entries if e["section"] == section and e["key"] == key)["wrote"] = value
    ini_set(lines, section, key, value)


def chosen(values):
    """[(row, value)] of every row given a value (start_armsx2.sh: get_setting's answer for each, CFG-9), in TABLE's
    order. A value that isn't one of the row's choices is left out, as unset."""
    out = []
    for row in TABLE:
        value = values.get(cfg_key(row.name))
        if value and value in {v for _, v in row.choices}:
            out.append((row, value))
    return out


def apply(values):
    lines = ini_read()
    put_back(lines)
    entries = []
    picked = chosen(values)
    keys = set()
    for row, value in picked:
        if row.multi:
            for k, on in zip(row.key, row.multi[[v for _, v in row.choices].index(value)]):
                write(lines, entries, row.section, k, "true" if on else "false")
                keys.add(k)
        else:
            write(lines, entries, row.section, row.key, value)
            keys.add(row.key)
    if keys & AUTOTUNED and "AutoTune" not in keys:
        write(lines, entries, "EmuCore", "AutoTune", "false")
    if keys & USERHACKS and "UserHacks" not in keys:
        write(lines, entries, "EmuCore/GS", "UserHacks", "true")
    ini_write(lines)
    save_applied(entries)
    return picked


# Asgard's in-game menu presses these (GameMenu.qml, backend.gameKeys): a binding each of ARMSX2's hotkeys takes beside
# its pad ones. ARMSX2 reads every line of a hotkey, so a line is added where it's missing and none is replaced.
HOTKEYS = [("OpenPauseMenu", "Keyboard/Escape"), ("SaveStateToSlot", "Keyboard/F1"), ("LoadStateFromSlot", "Keyboard/F7"),
           ("Screenshot", "Keyboard/F9"), ("ResetVM", "Keyboard/F6")]


def hotkeys(path=INI):
    lines = ini_read(path)
    start, end = _span(lines, "Hotkeys")
    if start is None:
        lines += ["", "[Hotkeys]"]
        start, end = len(lines) - 1, len(lines)
    have = {(k.strip(), v.strip()) for k, _, v in (lines[i].partition("=") for i in range(start + 1, end))}
    missing = [f"{k} = {v}" for k, v in HOTKEYS if (k, v) not in have]
    if missing:
        lines[start + 1:start + 1] = missing
        ini_write(lines, path)
    return missing


def set_one(section, key, value):
    lines = ini_read()
    entries = load_applied()
    write(lines, entries, section, key, value)
    ini_write(lines)
    save_applied(entries)


def restore():
    lines = ini_read()
    put_back(lines)
    ini_write(lines)
    save_applied([])


# --- es_features.cfg ------------------------------------------------------------------------------------------------
# Rows of ARMSX2's es_features block that aren't ARMSX2's own settings: the Vulkan driver it loads (start_armsx2.sh).
EXTRA_FEATURES = """      <feature name="vulkan driver">
        <choice name="armsx2 turnip (default)" value="armsx2"/>
        <choice name="system mesa" value="system"/>
      </feature>"""


def _xml(s):
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def es_features():
    out = ['  <emulator name="armsx2">', "   <cores>", '    <core name="armsx2-sa">', "     <features>"]
    for row in TABLE:
        out.append(f'      <feature name="{row.name}">')
        out += [f'        <choice name="{_xml(label)}" value="{_xml(value)}"/>' for label, value in row.choices]
        out.append("      </feature>")
    out += [EXTRA_FEATURES, "    </features>", "    </core>", "   </cores>", "  </emulator>"]
    return "\n".join(out)


def labels():
    return {r.name: r.label for r in TABLE}


def groups():
    return {r.name: GROUP + "/" + r.group for r in TABLE}


def migrate(path=CFG, systems=("ps2",)):
    """post-update: each old row set for a system ARMSX2 runs, or for one of its games, gets the new row's key with the
    value said the new way, unless that's set already. The old key stays: AetherSX2's launcher reads it too."""
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return 0
    have = {line.partition("=")[0] for line in lines if line.partition("=")[1]}
    pattern = re.compile(r'^(%s)((?:\["[^"]*"\])?)\.(%s)=(.*)$' % ("|".join(map(re.escape, systems)),
                                                                 "|".join(map(re.escape, LEGACY))))
    added = []
    for line in lines:
        m = pattern.match(line)
        if not m or not m.group(4):
            continue
        name, values = LEGACY[m.group(3)]
        new_key = f"{m.group(1)}{m.group(2)}.{cfg_key(name)}"
        value = values.get(m.group(4))
        if value is not None and new_key not in have:
            have.add(new_key)
            added.append(f"{new_key}={value}")
    if added:
        tmp = path + ".asgard-tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines + added) + "\n")
        os.replace(tmp, path)
    return len(added)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "names":   # the system.cfg key of every row, for start_armsx2.sh's get_setting
        print("\n".join(cfg_key(r.name) for r in TABLE))
    elif cmd == "apply":   # stdin: <key>=<value> lines, get_setting's answers (an unset one: <key>=, or no line)
        values = dict(line.rstrip("\n").partition("=")[::2] for line in sys.stdin if "=" in line)
        for row, value in apply(values):
            print(f"ARMSX2: {row.label} = {value}")
    elif cmd == "set" and len(argv) == 5:
        set_one(*argv[2:5])
    elif cmd == "hotkeys":
        hotkeys()
    elif cmd == "restore":
        restore()
    elif cmd == "get" and len(argv) == 4:   # the launcher reads the value ARMSX2 will start with
        print(ini_get(ini_read(), argv[2], argv[3]) or "")
    elif cmd == "migrate":
        n = migrate()
        if n:
            print(f"ARMSX2: {n} setting(s) carried over to the new rows")
    elif cmd == "es-features":
        print(es_features())
    else:
        sys.stderr.write(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
