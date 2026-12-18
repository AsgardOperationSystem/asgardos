#!/usr/bin/env python3
# spec: OVR-5
"""Run: python -I test_azahar_shader_jit.py  (no Thor). Azahar's shader JIT is a game and system setting: es_features.cfg
offers "shader jit" (off/on) for azahar-rf-sa (the 3DS default, run by start_azahar.sh), so it becomes a settings row with no code of its own, and start_azahar.sh
turns Azahar's use_shader_jit on only when the setting is on. Unset it stays off, as ROCKNIX shipped it. Whether games
draw right and run faster with it on is checked on a Thor."""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import thor_settings as ts  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
ts.FEATURES = f"{ROOT}/packages/ui/emulationstation/config/common/es_features.cfg"
ts.GPU_DRIVERS = ()
SCRIPT = f"{ROOT}/packages/emulators/standalone/azahar-sa/scripts/start_azahar.sh"

out = io.StringIO()
with contextlib.redirect_stdout(out):
    ts.dump_features("azahar-rf", "azahar-rf-sa")
row = next((f for f in json.loads(out.getvalue()) if f["key"] == "shader_jit"), None)
assert row, "no shader_jit row for azahar-rf-sa"
assert row["label"] == "Shader JIT (CPU vertex shaders)", row
assert sorted(tuple(c) for c in row["choices"]) == [("off", "0"), ("on", "1")], row

# The script's own lines for it, run against a config that has the key: unset/0 -> false, 1 -> true
src = open(SCRIPT).read()
assert re.search(r'^SHADER_JIT=\$\(get_setting shader_jit "\$\{PLATFORM\}" "\$\{GAME\}"\)$', src, re.M), \
    "start_azahar.sh doesn't read shader_jit"
block = re.search(r"^# Shader JIT.*?^esac$", src, re.M | re.S)
assert block, "no Shader JIT block in start_azahar.sh"
assert "Force Disable Shader JIT" not in src, "the old forced-off lines are still there"
for value, want in (("", "false"), ("0", "false"), ("1", "true"), ("default", "false")):
    with tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False) as f:
        f.write("use_shader_jit=true\nuse_shader_jit\\default=true\n")
    try:
        subprocess.run(["bash", "-c", f'CONF_FILE={f.name}; SHADER_JIT="{value}"\n{block.group(0)}'], check=True)
        ini = open(f.name).read()
        assert f"use_shader_jit={want}\n" in ini and "use_shader_jit\\default=false" in ini, (value, ini)
    finally:
        os.unlink(f.name)
print("OK")
