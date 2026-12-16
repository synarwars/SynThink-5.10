# SynThink 5.10 source manifest

This manifest pins the target and donor sources used by the integration pipeline.
Donor sources are references for porting; they are not assumed to be drop-in
compatible with the target kernel.

## Target kernel

- Repository: https://github.com/pundiramit/linux
- Branch at selection: `beryllium-android-5.10`
- Immutable commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Kernel version: Linux 5.10.3
- Defconfig: `arch/arm64/configs/beryllium_defconfig`
- Device: Xiaomi POCO F1 (Beryllium, SDM845)

## Beryllium Qualcomm donor

- Repository: https://github.com/umrsrn1318/akedore-neo
- Branch: `akedore-neo`
- Immutable commit: `435c610eeec8938f69134a63e7723fdb9c8fe6ed`
- Kernel version: Linux 5.4.302
- License: GPL-2.0
- Relevant source groups: `drivers/gpu/msm` (KGSL/Adreno A3xx/A5xx/A6xx), Qualcomm camera techpack, SDE/DPU display, Xiaomi FocalTech FT5452/FT8719 and Novatek NT36xxx touchscreen drivers, SDM845 DTS/configuration, Qualcomm power/thermal/USB/audio.
- Compatibility rule: this is a donor for selective Linux 5.10 porting only. It is built for 5.4 vendor interfaces and its README explicitly targets ROMs with a 5.4 vendor kernel; do not treat its kernel image or full tree as a drop-in for a 4.9-vendor ROM.

## Supplied source archives

Published in this repository's `sourceksl` release:

- `hydra5.4.zip` — SHA-256 `b8304d5120cc5b939c85463638234161bd9f0748a0a30fb7c996906f99dbdc0d`
- `rebaseexp.zip` — SHA-256 `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`

Both archives are downloaded and checksum-verified by
`.github/workflows/source-archive-ingest.yml`. Their extracted source snapshots
include Qualcomm GPU/DRM, KGSL, touchscreen, display, DTS and configuration
material. Treat each archive as a distinct donor snapshot; compare before
merging rather than overlaying one on the other.

## Build source intake

Workflow: `.github/workflows/source-archive-ingest.yml`

The workflow fetches the exact target commit and Akedore donor commit, verifies
the two published archive checksums, extracts the archives, and publishes a
single artifact containing the source snapshots and their inventories. The
artifact is an integration input, not a kernel build or boot-test result.

## Porting constraints

- Preserve Linux 5.10 as the target version.
- Preserve the POCO F1 board identity and the five ROM DTB variants already
  recorded in the bring-up material.
- Do not replace the target with Akedore Linux 5.4.302.
- Do not assume KGSL, SDE, camera/ISP, VIDC, touchscreen, charger, TSENS,
  USB/DRD or audio compatibility from filenames or config symbols alone.
- Validate every imported driver against the 5.10 API, Kconfig/Makefile
  dependencies, DT bindings, firmware expectations and the ROM's 4.9 vendor
  userspace ABI.
- Keep Magisk ramdisk compatibility separate from built-in KernelSU/ReSukiSU
  integration.
- `Image.gz` remains deferred until source integration and validation are
  complete.
- A successful compile is not proof of boot compatibility; physical POCO F1
  validation remains required.
