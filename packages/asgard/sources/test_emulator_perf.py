#!/usr/bin/env python3
# spec: EMU-3
# requires: cmd:git
"""Run: python -I test_emulator_perf.py  (no Thor): build flags and source patches that make Azahar and Eden faster on
the Thor stay in place. Whether a game runs faster or draws less is measured on a Thor, not here.
- No recipe appends a compiler flag with no space: Azahar's `CXXFLAGS+=-fpch-preprocess` turned the toolchain's last
  flag into `-DNDEBUG-fpch-preprocess`, so dynarmic and the other bundled libraries were built with asserts on.
- Azahar uses no geometry shaders on Turnip, as on Android (each lit draw had one; they're slow on a tiler).
- Eden's thread priorities are nice values on Linux (SCHED_OTHER's only priority is 0, so they did nothing): upstream
  since #4254/#4548, so the pin must be past v0.2.1.
- Eden and Eden Duo count a lone handheld pad as one player when a game's controller applet closes (it got 0, and
  Echoes of Wisdom asked again until Eden ran out of kernel events and crashed), and Eden's dialog for it accepts at
  once when the handheld P1 alone meets the game's parameters (it disconnected P1 and left OK greyed out).
- The image's Mesa has two upstream Turnip fixes: the A740 SP_DBG_ECO_CNTL value (random GPU hangs; the Thor's chip
  43050a01 uses that device entry; in Mesa itself in 26.3.2, a patch below that) and the flushes lost across a
  split suspend/resume render pass (still a patch)."""
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STANDALONE = os.path.join(ROOT, "packages", "emulators", "standalone")


def read(*p):
    with open(os.path.join(*p)) as f:
        return f.read()


def added(patch):
    return "\n".join(line[1:] for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++"))


recipes = subprocess.run(["git", "-C", ROOT, "ls-files", "*.mk"], capture_output=True, text=True, check=True).stdout
glued = []
for name in recipes.split():
    for n, line in enumerate(read(ROOT, name).splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        # FLAGS+=-x or FLAGS+="-x": joined onto the previous flag. FLAGS+=" -x" and FLAGS+=${X} are fine.
        if re.search(r"FLAGS\+=(\"?)(?![ \"$])\S", line):
            glued.append(f"{name}:{n}: {line.strip()}")
assert not glued, "a flag appended with no space joins the one before it:\n  " + "\n  ".join(glued)

azahar = read(STANDALONE, "azahar-sa", "patches", "0004-vulkan-no-geometry-shaders-on-turnip.patch")
assert "vk_instance.h" in azahar and "UseGeometryShaders" not in added(azahar), "the patch should change the body only"
assert re.search(r"return features\.geometryShader && driver_id != vk::DriverIdKHR::eMesaTurnip;", added(azahar)), \
    "Azahar still uses geometry shaders on Turnip"

# Eden's thread priorities: upstream since #4254/#4548 (Asgard's 0004 backported them onto v0.2.1). With the patch gone the
# pin must be past them: not v0.2.1, and where the unpacked source is at hand, its thread.cpp sets nice values.
V021 = "58c1e20ee58efa3900ba616207d460886214480b"
eden_patch = os.path.join(STANDALONE, "eden-sa", "patches", "0004-common-thread-priorities-as-nice-values.patch")
eden_ver = re.search(r'^PKG_VERSION="([^"]*)"', read(STANDALONE, "eden-sa", "package.mk"), re.M).group(1)
assert not os.path.exists(eden_patch), "0004 is upstream now: it would apply off target"
assert eden_ver != V021, "Eden v0.2.1 without 0004: its thread priorities do nothing on Linux"
thread_cpp = os.path.join(ROOT, "build", "AsgardOS-SM8550.aarch64", "build", f"eden-sa-{eden_ver}", "src", "common",
                          "thread.cpp")
if os.path.exists(thread_cpp):
    src = read(thread_cpp)
    assert re.search(r"setpriority\(PRIO_PROCESS, 0, nice_value\)", src) and "RLIMIT_NICE" in src, \
        "the pinned Eden doesn't set thread priorities as nice values"

for pkg, patch in (("eden-sa", "0005"), ("eden-duo-sa", "0006")):
    applet = read(STANDALONE, pkg, "patches", f"{patch}-am-controller-applet-counts-handheld.patch")
    assert "applet_controller.cpp" in applet, pkg
    assert re.search(r"result_info\.player_count == 0 &&\s+system\.HIDCore\(\)\.GetEmulatedController\("
                     r"Core::HID::NpadIdType::Handheld\)->IsConnected\(\)\) \{\s+result_info\.player_count = 1;",
                     added(applet)), f"{pkg}: a lone handheld pad still counts as 0 players"

dialog = added(read(STANDALONE, "eden-sa", "patches", "0006-qt-controller-applet-accepts-a-lone-handheld-p1.patch"))
assert "Core::HID::NpadStyleIndex::Handheld" in dialog and "handheld_only = true;" in dialog, \
    "Eden's controller dialog doesn't accept a lone handheld P1"
assert "if (parameters_met && (parameters.enable_single_mode || handheld_only)) {" in dialog, \
    "exec() would still show the dialog"

mesa = os.path.join(ROOT, "packages", "graphics", "mesa", "patches")
names = os.listdir(mesa)
# c534b8df8 is in Mesa 26.3.2: the patch is needed only below that.
mesa_version = re.search(r'^PKG_VERSION="([0-9.]+)"', read(ROOT, "packages", "graphics", "mesa", "package.mk"), re.M)
assert mesa_version, "mesa's PKG_VERSION"
if tuple(int(x) for x in mesa_version.group(1).split(".")) < (26, 3, 2):
    eco = [n for n in names if "SP_DBG_ECO_CNTL" in n]
    assert eco and "[A6XXRegs.REG_A6XX_SP_DBG_ECO_CNTL, 0x10200000]," in added(read(mesa, eco[0])), \
        "Mesa lacks the A740 SP_DBG_ECO_CNTL fix (c534b8df8)"
flush = [n for n in names if "pending-flushes" in n]
assert flush and "tu_EndCommandBuffer" in read(mesa, flush[0]), "Mesa lacks the s/r chain flush fix (8a494f248)"
print("OK")
