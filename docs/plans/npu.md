# Qualcomm NPU (2026-12-07)

Goal: use the SM8550's NPU (the Hexagon tensor processor in the CDSP) under Asgard, so neural rendering and frame
generation (upscaling, interpolated frames) can run there instead of on the GPU, which the games already load.

Status: not started. Nothing below has been tried on a Thor.

## What's known

- The Thor's Android ships the CDSP firmware `CDSP.HT.2.8-00906-KAILUA-1` (`thor/ayn_thor_pro.md`, firmware manifest).
- Asgard already talks to one Hexagon DSP: the gyro runs in the ADSP's sensors PD, from a HexagonFS root built at
  boot out of the Thor's Android partitions (INP-1, `asgard-sensors-root.py`). That root leaves out the "350 MB of
  camera/NPU models" (`docs/changes.md`); the NPU's own libraries live in the same partitions.

## Tasks

1. **Bring up the CDSP and FastRPC.** Check the kernel's `fastrpc` and the CDSP remoteproc on the Thor, and that the
   CDSP stays out of the way of sleep (stopping the ADSP and CDSP was ruled out as a sleep test in
   `thor/ayn_thor_pro.md`; don't re-test that).
2. **Pick a userspace.** Qualcomm's QNN / HTP runtime (closed, needs the Android `libQnnHtp*` skel libraries from the
   Thor's own partitions, like the gyro), or an open path if one exists by then. Licences decide whether anything
   ships in the image or is copied from the Thor at boot.
3. **Measure.** A small model (an upscaler) on the NPU against the same model on the GPU (Vulkan) and the CPU: latency
   per frame at the Thor's resolutions, power, and what it costs the game running beside it.
4. **Frame generation / neural rendering.** Only if 3 shows the NPU can hold a frame budget: decide where it hooks in
   (a gamescope/sway-level pass, or per emulator), and how a frame gets from the GPU to the NPU and back without
   a copy that costs more than it saves.
