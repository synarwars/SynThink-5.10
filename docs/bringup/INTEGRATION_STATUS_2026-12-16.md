# SynThink 5.10 integration status — 2026-12-16

## Scope and acceptance target

- Target: POCO F1 / Beryllium, ARM64, Linux 5.10.
- Runtime compatibility goal: boot on ROMs whose existing vendor/userspace baseline is Linux 4.9.
- Primary 4.9 boot-behavior reference: the owner's supplied `rebaseexp.zip`.
- Secondary implementation reference: `hydra5.4.zip` and Akedore NEO Linux 5.4.302. Neither is a drop-in kernel for the target.
- Final delivery target: one TWRP/OrangeFox recovery-flashable All-in-One ZIP. Do not publish a ZIP as flash-ready until its kernel, DTB selection, ramdisk/vendor integration, module payload, install/uninstall logic, and recovery-script checks pass.

## Verified completed work

1. Source intake workflow completed successfully (run ID `49878151322`): the exact Linux 5.10 target, Akedore donor, supplied archives, Qualcomm Linux 5.10 KGSL donor, and Beryllium Linux 4.9 hardware references were fetched and inventoried.
2. `hydra5.4.zip` and `rebaseexp.zip` checksums were verified; each archive has 1,131 entries, with 825 shared paths, 306 unique paths per archive, and 23 shared paths whose contents differ.
3. Source roles and pinned revisions are recorded in `SOURCE_MANIFEST.md` and `DONOR_SOURCE_INSPECTION_2026-12-16.md`.
4. Previous build #316 produced an AArch64 `Image` and one Beryllium DTB, but zero loadable kernel modules. It is a compile artifact only, not proof of ROM boot compatibility.
5. Known blocker: pinned Linux 5.10.3 target has DRM/MSM but no KGSL core at `drivers/gpu/msm`, and lacks the KGSL kernel/UAPI headers. The 5.4 KGSL subtree has unresolved missing-header dependencies and must not be copied wholesale.

## Not yet implemented or proven

- Full KGSL/Adreno 630 + GMU port, firmware/DT resources, IOMMU/SMMU and DMA-BUF/ION ABI reconciliation.
- Full display/SDE/DPU/panel bring-up against all five ROM DTB variants.
- FocalTech FT5452 and FT8719 driver integration, firmware/config handling, suspend/resume, and verified DT2W/DT2S.
- Novatek NT36xxx driver integration and verified DT2W/DT2S.
- Camera/ISP and video codec/VIDC.
- Thermal/TSENS, CPUFreq/CPUIdle, memory pressure/reclaim/ZRAM, scheduler/stutter testing.
- USB/DRD/DWC3, MTP/file transfer, Type-C, charging and fuel-gauge behavior.
- Magisk ramdisk compatibility and BakaSU/ReSukiSU kernel integration.
- Multi-DTB packaging/selection, recovery installer, backup/restore, uninstall, and flash validation.
- Physical POCO F1 testing across the intended Linux 4.9 ROMs.

## BakaSU / ReSukiSU integration notes

The requested BakaSU v4.2.0-rc3 is a pre-release of a KernelSU downstream. Its upstream project documents support for non-GKI and GKI, but kernel-side integration still requires the matching kernel patch/source lineage, configuration, hooks, and manager compatibility. It is not enabled merely by adding a manager APK or a ZIP payload. Pin the exact release/tag and reconcile its kernel-side changes against this 5.10.3 tree before enabling it. Keep Magisk (ramdisk-based) compatibility independent from built-in BakaSU integration; test coexistence rather than assuming it.

## LZ4 v1.11.1 decision

Upstream LZ4 v1.11.1 is a userspace/library project release. The Linux kernel has its own in-kernel LZ4 implementation and interfaces under `lib/lz4` and related compression/decompression users. Replacing those files with the standalone upstream project is not a safe version bump. First identify the exact in-kernel LZ4 code and call sites in this target; only backport a specific compatible fix if required. The upstream release's documented point fix concerns `LZ4_resetStreamHC()` behavior in the standalone library, so it does not by itself justify changing the kernel's decompressor.

## Build and flash release gates

A candidate is not marked complete until all are true:
- clean reproducible build with zero compiler/linker errors and an archived full log;
- expected kernel image, all required modules, firmware, and every required DTB are present and version-matched;
- ABI checks cover the ROM's 4.9 vendor interfaces and ramdisk/fstab/init expectations;
- static checks validate recovery ZIP structure, device assertions, slot/partition handling, backup and rollback behavior, and uninstall path;
- image/DTB/ramdisk combination is validated on the target device, including cold boot, reboot, suspend/resume, touch, display, GPU, camera, USB/MTP, charging, thermal load, and root manager operation;
- only then publish the single All-in-One recovery ZIP and checksums.

## Current release status

**NOT FLASH-READY.** Source intake and audit documentation are complete; full driver porting, integration, device validation, and the recovery ZIP are not complete. No claim of successful POCO F1 boot is made. `Image.gz` remains deferred as requested.
