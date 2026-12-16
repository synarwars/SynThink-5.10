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
- Compatibility rule: selective Linux 5.10 porting only. It is built for 5.4 vendor interfaces; do not treat its kernel image or full tree as a drop-in for a 4.9-vendor ROM.

## Supplied source archives

Published in this repository's `sourceksl` release:

- `hydra5.4.zip` — SHA-256 `b8304d5120cc5b939c85463638234161bd9f0748a0a30fb7c996906f99dbdc0d`
- `rebaseexp.zip` — SHA-256 `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`

Both files were retrieved directly from the existing release and checksum-verified;
no re-upload is needed. Their ZIP inventories each contain 1,131 entries:
825 paths are shared, 306 paths are unique to each archive, and 23 shared paths
have different contents. The `gpu-msm/` subtree in `rebaseexp.zip` contains
106 entries, including KGSL core and Adreno A6xx/GMU sources. Do not overlay the
two archives: the differing files and distinct path sets must be reviewed.

**Compatibility roles supplied by the device owner:**
- `rebaseexp` is the known booting reference for the user's ROMs running Linux
  4.9. Use it as the primary reference for the 4.9 vendor/DTB/boot integration
  behavior. This report records the owner's validation; it is not a new
  physical boot test performed by CI.
- `hydra5.4` is an additional 5.4 implementation reference. Do not infer that
  its boot image or 5.4 interfaces are compatible with the 4.9 ROM.

## Build source intake

Workflow: `.github/workflows/source-archive-ingest.yml`

The workflow fetches the exact target commit and Akedore donor commit, verifies
the two published archive checksums, extracts the archives, and publishes a
single artifact containing the source snapshots and their inventories. The
artifact is an integration input, not a kernel build or boot-test result.

## Additional version-matched and device-matched donors

### Qualcomm KGSL on Linux 5.10

- Repository: https://github.com/facebookincubator/oculus-linux-kernel
- Immutable commit: `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`
- Kernel version: Linux 5.10.246
- Relevant source: `drivers/gpu/msm/` (137 files in the selected tree, including KGSL core and Adreno A6xx/GMU).
- Use: closest version-family donor for bringing the KGSL userspace ABI and Adreno 630 path into the 5.10 target. It still requires API, memory-management, ION/DMA-BUF, SMMU, GMU firmware and DT compatibility work; it is not a drop-in copy.

### Beryllium Linux 4.9.337 hardware reference

- Repository: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium
- Immutable commit: `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`
- Kernel version: Linux 4.9.337
- Use: device-specific reference for Beryllium board revisions, five ROM DTB variants, FT5452/FT8719, NT36672A/NT36xxx, camera, KGSL, charger, thermal and USB implementation. It is a hardware/ABI reference only; 4.9 code must not be copied wholesale into 5.10.

## Confirmed KGSL integration blocker

The pinned Linux 5.10.3 target currently has `drivers/gpu/drm/msm` (DRM/MSM)
but no `drivers/gpu/msm` KGSL core. It also lacks both
`include/linux/msm_kgsl.h` and `include/uapi/linux/msm_kgsl.h` at the
expected paths. Therefore, enabling `CONFIG_QCOM_KGSL` by copying only the
106-file 5.4 donor subtree would be an unsafe and incomplete port. The KGSL
userspace ABI, ION/DMA-BUF interfaces, SMMU/IOMMU integration, GMU firmware,
devfreq/governor dependencies, Kconfig/Makefile wiring and Beryllium DT
resources must be reconciled against the 5.10 target before it can be enabled.
The Linux 5.10.246 KGSL donor above is the preferred code-lineage source for
that port; `rebaseexp` remains the hardware/ROM behavior reference.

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
