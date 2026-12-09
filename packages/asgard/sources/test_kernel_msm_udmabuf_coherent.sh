#!/bin/bash
# spec: GPU-5
# requires: cmd:cc file:packages/linux/src/drivers/gpu/drm/msm/msm_gem_import_coherent.h
# Which dma-bufs the GPU maps cached-coherent (msm_gem_import_coherent.h), compiled on the host. Hookshot's guest memory
# reaches the GPU as udmabufs; mapped write-combined, the A740 did not snoop the CPU's cache, and OoT's exposure meter
# (written by the GPU, read and reset by the CPU every frame) came back stale: the picture flashed brighter every few
# seconds (2026-12-09). A udmabuf must be coherent where the GPU can be; every other exporter keeps write-combined.
set -eu
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
DIR=$(mktemp -d)
trap 'rm -rf "$DIR"' EXIT
cat > "$DIR/t.c" <<'C'
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include "msm_gem_import_coherent.h"

static int fails;
#define CHECK(c, what) do { if (!(c)) { fails++; printf("FAIL: %s\n", what); } } while (0)

int main(void)
{
	CHECK(msm_gem_import_coherent(true, "udmabuf"), "a udmabuf on a coherent GPU is cached-coherent");
	CHECK(!msm_gem_import_coherent(false, "udmabuf"), "a udmabuf on a GPU without coherency stays write-combined");
	CHECK(!msm_gem_import_coherent(true, "msm"), "another exporter's buffer stays write-combined");
	CHECK(!msm_gem_import_coherent(true, "udmabuf2"), "only udmabuf itself, not a name it starts");
	CHECK(!msm_gem_import_coherent(true, NULL), "an exporter with no name stays write-combined");
	if (!fails) printf("ok: msm_gem_import_coherent\n");
	return fails != 0;
}
C
cc -Wall -Werror -I"$ROOT/packages/linux/src/drivers/gpu/drm/msm" -o "$DIR/t" "$DIR/t.c"
"$DIR/t"
# and msm_gem_import uses it
grep -q 'msm_gem_import_coherent(priv->has_cached_coherent, dmabuf->exp_name)' \
	"$ROOT/packages/linux/src/drivers/gpu/drm/msm/msm_gem.c" || { echo "FAIL: msm_gem_import does not use it"; exit 1; }
