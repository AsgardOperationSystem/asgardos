#!/usr/bin/env python3
# spec: INP-3
# requires: file:build/sources/SDL2/SDL2-2.32.10.tar.gz cmd:gcc cmd:patch
"""Run: python -I test_sdl2_wayland_seat.py  (no Thor). SDL2 keeps one Wayland seat, and sway on the Thor announces two
(seat0, then ROCKNIX's empty seat1): the second must not replace the first. The SDL2 release is unpacked, every package
patch applied with patch -p1 as the build does, and the real Wayland_display_add_input compiled against stubs that count
seat binds, then called for both of sway's seats in their order (globals 51 and 56 on a Thor). That an SDL2 game then
gets touch and the pad on a Thor is a device check."""
import glob
import os
import re
import subprocess
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PKG = f"{ROOT}/packages/graphics/SDL2"
VERSION = re.search(r'^PKG_VERSION="([^"]+)"', open(f"{PKG}/package.mk").read(), re.M).group(1)
TARBALL = f"{ROOT}/build/sources/SDL2/SDL2-{VERSION}.tar.gz"

HARNESS = r"""
#include <stdint.h>
#include <stdio.h>
#define SDL_min(a, b) ((a) < (b) ? (a) : (b))
#define SDL_WL_SEAT_VERSION 9
struct wl_seat; struct wl_registry; struct wl_display;
struct SDL_WaylandInput { struct wl_seat *seat; };
typedef struct {
    struct SDL_WaylandInput *input;
    struct wl_registry *registry;
    struct wl_display *display;
    void *data_device_manager, *primary_selection_device_manager, *text_input_manager, *tablet_manager;
} SDL_VideoData;
static const int wl_seat_interface = 0, seat_listener = 0;
static int binds, listeners, devices, tablets;
static uint32_t bound;
static void *wl_registry_bind(struct wl_registry *r, uint32_t id, const void *i, uint32_t v)
{ binds++; bound = id; return (void *)(uintptr_t)(0x1000 + id); }
static void wl_seat_add_listener(struct wl_seat *s, const void *l, void *d) { listeners++; }
static void wl_seat_set_user_data(struct wl_seat *s, void *d) {}
static void Wayland_create_data_device(SDL_VideoData *d) { devices++; }
static void Wayland_create_primary_selection_device(SDL_VideoData *d) { devices++; }
static void Wayland_create_text_input(SDL_VideoData *d) { devices++; }
static void Wayland_input_add_tablet(struct SDL_WaylandInput *i, void *m) { tablets++; }
static void WAYLAND_wl_display_flush(struct wl_display *d) {}
%s
int main(void)
{
    struct SDL_WaylandInput input = { 0 };
    int dummy;
    SDL_VideoData d = { &input, 0, 0, &dummy, &dummy, &dummy, &dummy };
    Wayland_display_add_input(&d, 51, 9); /* seat0 */
    Wayland_display_add_input(&d, 56, 9); /* seat1, no devices */
    printf("%%d %%u %%d %%d %%d %%lu\n", binds, bound, listeners, devices, tablets,
           (unsigned long)((uintptr_t)input.seat - 0x1000));
    return 0;
}
"""


def function(src, name):
    start = src.index(f"void {name}(")
    depth, i = 0, src.index("{", start)
    while True:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        i += 1
        if depth == 0:
            return src[start:i]


with tempfile.TemporaryDirectory() as tmp:
    with tarfile.open(TARBALL) as t:
        t.extractall(tmp, members=[m for m in t.getmembers() if m.name.startswith(f"SDL2-{VERSION}/src/")],
                     filter="data")
    tree = f"{tmp}/SDL2-{VERSION}"
    for p in sorted(glob.glob(f"{PKG}/patches/*.patch")):
        r = subprocess.run(["patch", "-p1", "-s", "-i", p], cwd=tree, capture_output=True, text=True)
        assert r.returncode == 0, f"{os.path.basename(p)} doesn't apply: {r.stdout}{r.stderr}"
    src = open(f"{tree}/src/video/wayland/SDL_waylandevents.c").read()
    with open(f"{tmp}/h.c", "w") as f:
        f.write(HARNESS % ("static " + function(src, "Wayland_display_add_input")))
    subprocess.run(["gcc", "-Wall", "-Wno-unused", "-o", f"{tmp}/h", f"{tmp}/h.c"], check=True)
    binds, bound, listeners, devices, tablets, seat = map(int, subprocess.check_output([f"{tmp}/h"], text=True).split())

assert binds == 1, f"SDL2 bound {binds} wl_seats: a second seat replaces the first and empties its input"
assert bound == 51 and seat == 51, f"SDL2's seat is global {seat}, not the first one announced (51)"
assert listeners == 1 and devices == 3 and tablets == 1, (listeners, devices, tablets)
print("ok: SDL2 keeps the first Wayland seat and ignores the second")
