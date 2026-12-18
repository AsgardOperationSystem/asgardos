# spec: SCR-2
# requires: file:packages/linux/src/drivers/gpu/drm/panel/panel-chipone-icna35xx.c cmd:python3
"""Run: python -I test_icna3520_60hz_porch.py  (no Thor): the top panel's 60 Hz timing command (B3) ends in the vertical
porch AYN's Android V1.0.0.492 sends (0x07D4, its quec-refresh-60hz), not the older 0x07D6; 120 Hz keeps 0x004C.
Its own file, because the kernel submodule may not be checked out."""
import os
import re

DRIVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../linux/src/drivers/gpu/drm/panel/panel-chipone-icna35xx.c")
text = open(DRIVER).read()
init = re.search(r"^static int icna3520_init_sequence\(.*?^}", text, re.M | re.S).group(0)


def b3_writes(block):
    return [[int(b, 16) for b in re.findall(r"0x([0-9A-Fa-f]{2})", m)]
            for m in re.findall(r"write_seq_multi\(&dsi_ctx, 0xB3,(.*?)\);", block, re.S)]


# Two B3 writes: the 120 Hz branch, then the 60 Hz one.
hz120, hz60 = b3_writes(init)
assert hz120 == [0x00, 0xD8, 0x00, 0x1C, 0x00, 0x4C], [hex(b) for b in hz120]
assert len(hz60) == 14 and hz60[-3:] == [0x07, 0xD4, 0x00], [hex(b) for b in hz60]
print("ok")
