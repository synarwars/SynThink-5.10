- [Build #383 warning cleanup result and remaining deliverables (2026-12-17)](docs/bringup/BUILD_383_WARNING_CLEANUP_RESULT_2026-12-17.md)
- [Linux 5.10.246 KGSL donor comparison and dependency gaps (2026-12-17)](docs/bringup/KGSL_510_246_DONOR_COMPARISON_2026-12-17.md)
- [Build #380 verified outputs and remaining release gates (2026-12-17)](docs/bringup/BUILD_380_RESULT_2026-12-17.md)
- [ArrowOS 13 boot, DTB matrix and touchscreen compatibility audit (2026-12-17)](docs/bringup/ARROWOS13_BOOT_AND_TOUCH_AUDIT_2026-12-17.md)
- [Build #380 source-patch checkpoint and validation #148 (2026-12-17)](docs/bringup/BUILD_380_SOURCE_PATCH_CHECKPOINT_2026-12-17.md)
- [Clang typecheck warning fix and Build #379 validation (2026-12-17)](docs/bringup/CLANG_TYPECHECK_FIX_2026-12-17.md)
- [Build #367 compiler warning triage (2026-12-17)](docs/bringup/BUILD_367_WARNING_TRIAGE_2026-12-17.md)
- [Build #367 CI checkpoint and remaining release gates (2026-12-17)](docs/bringup/CI_BUILD_367_CHECKPOINT_2026-12-17.md)
- [Build #367 verification and next-stage release gates (2026-12-17)](docs/bringup/BUILD_367_VERIFICATION_2026-12-17.md)
- [Latest continuation — Build #367 passed; remaining release gates (2026-12-17 01:45 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-17_0145.md)
- [Latest continuation — FT5452 DT2W port staged (2026-12-17 01:12 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-17_0112.md)
- [FocalTech FT5452/FT8719 donor audit (2026-12-17)](docs/bringup/FTS_FT5452_FT8719_DONOR_AUDIT_2026-12-17.md)
- [BakaSU/ReSukiSU Manual Hook map and reference audit](docs/bringup/BAKASU_5_10_HOOK_MAP.md)
- [Latest continuation — LZ4 v1.10.0 and FTS wake guard (2026-12-17 00:58 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-17_0058.md)
- [Latest continuation — Build #343 and LZ4 API guard verified (2026-12-17 00:34 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-17_0034.md)
- [FocalTech FT5452/FT8719 donor audit (2026-12-17)](docs/bringup/FTS_FT5452_FT8719_DONOR_AUDIT_2026-12-17.md)
- [Latest continuation — Build #340 and LZ4 kernel API CI guard (2026-12-17 00:10 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-17_0010.md)
- [LZ4 v1.10.0 kernel backport review](docs/bringup/LZ4_V1.10.0_KERNEL_BACKPORT_REVIEW_2026-12-17.md)
- [LZ4 v1.11.1 kernel backport review](docs/bringup/LZ4_V1.11.1_KERNEL_BACKPORT_REVIEW_2026-12-16.md)
- [FT5452 gesture RFC review and Linux 5.10 adaptation plan](docs/bringup/FT5452_GESTURE_RFC_REVIEW_2026-12-16.md)
- [Latest continuation — Build #339 and touch wake CI verified (2026-12-16 23:40 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-16_2340.md)
- [Latest continuation — touchscreen wake lifecycle CI gate (2026-12-16 23:25 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-16_2325.md)
- [Latest continuation — Build #338 artifact review and next release gates (2026-12-16 22:50 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-16_2250.md)
- [Latest continuation — KGSL DMA-BUF port research (2026-12-16 22:42 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-16_2242.md)
- [Build #338 success and KGSL 12-header dependency inventory (2026-12-16 22:35 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-16_2235.md)
- [Previous CI continuation — rebaseexp KGSL header audit and serialized builds (2026-12-16 22:27 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-16_2227.md)
- [Latest continuation checkpoint — Build #334 success; rebaseexp KGSL dependency audit (2026-12-16 22:20 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-16_2220.md)
- [Latest continuation checkpoint — Build #332 KGSL dependency gate (2026-12-16 22:05 UTC)](docs/bringup/CONTINUATION_STATUS_2026-12-16_2205.md)
- [Latest continuation status and subsystem blockers — 2026-12-16 19:30 UTC](docs/bringup/CONTINUATION_STATUS_2026-12-16_1930.md)
- [FTS/NVT donor source audit and safe 5.10 port requirements](docs/bringup/TOUCHSCREEN_DONOR_AUDIT_2026-12-16.md)
- [Latest continuation status, subsystem ledger and release gates — 2026-12-16 18:40 UTC](docs/bringup/CONTINUATION_STATUS_2026-12-16_1840.md)
- [Current continuation status and subsystem completion ledger](docs/bringup/CONTINUATION_STATUS_2026-12-16_1805.md)
# SynThink Kernel 5.10 — POCO F1 (beryllium)

This repository is the Linux 5.10 development line for Xiaomi POCO F1 / beryllium (Qualcomm SDM845).

## Target and compatibility goal

The target is to bring up this Linux 5.10 kernel on the POCO F1 while retaining compatibility with the Android 13 ArrowOS userspace/vendor environment currently shipped with a Linux 4.9-based ROM. This is a kernel replacement project, not a claim that a 5.10 kernel is ABI-compatible with arbitrary 4.9 vendor modules.

A successful compile is only the first gate. Before boot testing, the exact ROM boot image, vendor partition contents, kernel command line, DTB/DTBO arrangement, firmware and vendor module dependencies must be audited. Any 4.9-only vendor modules must be replaced, rebuilt for 5.10, or otherwise accounted for; the 4.9 module ABI must not be assumed compatible.

## Kernel source

- Base tree: [pundiramit/linux](https://github.com/pundiramit/linux)
- Device branch: `beryllium-android-5.10`
- Build target: `beryllium_defconfig`
- Device tree: `sdm845-xiaomi-beryllium.dtb`

## Build framework

- Compiler: Neutron Clang, pinned by default to release `06092026` through AntMan.
- Target LLVM tools: Clang, LLD, LLVM AR/NM/OBJCOPY/OBJDUMP/READELF/STRIP.
- Host tools: Ubuntu runner GCC/G++ and GNU ld/ar for Kbuild utilities.
- Build scripts: `.github/scripts/prepare-neutron-clang.sh` and `.github/scripts/build-beryllium.sh`.
- Explicit target and host compiler separation; `LLVM=1` is deliberately not set.
- Default parallelism: 2 jobs in Actions to keep memory pressure predictable.
- The current build target compiles `vmlinux`, modules and DTBs. `Image.gz` and flashable packaging remain deliberately deferred.

## ROM baseline: ArrowOS 13

The `Arrosos13` release asset `source-romarrow13.zip` was downloaded and SHA-256 verified by the audit workflow. The embedded boot image is Android boot header v1, page size 4096, and contains Linux `4.9.337-Etude-Op.13-No.2-g7c7048d2`. The boot image contains multiple appended Qualcomm SDM845 DTBs, including five Beryllium board variants.

The ROM fstab requires EXT4/F2FS, VFAT firmware mounts, UFS 2.1, ICE-backed userdata encryption, dm-verity/AVB, SELinux, Binder/Ashmem and Android ZRAM/loop backing support. These source/config requirements do not establish successful boot or encrypted /data mounting.

## Bring-up and integration audits

- [Boot-image development ledger and raw Image checkpoint](docs/boot-image/DEVELOPMENT_LEDGER_2026-12-16.md)

- [Whole-kernel integration master audit](docs/bringup/SYSTEM_INTEGRATION_MASTER_AUDIT.md)
- [Current engineering checkpoint — Build #280 and open work](docs/bringup/CURRENT_CHECKPOINT_2026-12-16.md)
- [Build #280 compiler warning audit](docs/bringup/BUILD_280_WARNING_AUDIT.md)
- [Consolidated progress and subsystem audit — 2026-12-16](docs/PROGRESS_2026-12-16.md)
- [Latest progress ledger and open blockers — 2026-12-16](docs/bringup/PROGRESS_2026-12-16.md)
- [Bring-up status and CI history](docs/bringup/STATUS.md)
- [Boot compatibility matrix](docs/bringup/BOOT_COMPATIBILITY.md)
- [Five-variant Beryllium DTB matrix](docs/bringup/BERYLLIUM_DTB_MATRIX.md)
- [Extracted ROM working-image DTB goldens and SHA-256 matrix](docs/bringup/ROM_GOLDEN_DTB_EXTRACTION_2026-12-16.md)
- [Adreno 630 KGSL compatibility and Linux 5.10 port audit](docs/bringup/ADRENO630_KGSL_510_PORT_AUDIT_2026-12-16.md)
- [Rebaseexp donor inventory and KGSL/DT implementation gates](docs/bringup/ADRENO630_KGSL_510_PORT_AUDIT_2026-12-16.md) — rebaseexp is the selected Beryllium donor; archive audit: `.github/scripts/audit-rebaseexp-donor.py`.
- [ROM golden DTB comparison](docs/bringup/ROM_GOLDEN_DTB_COMPARISON.md)
- [SDM845 revision driver-match audit](docs/bringup/SDM845_REVISION_DRIVER_MATCH_AUDIT.md)
- [Vendor HAL ↔ kernel driver matrix](docs/bringup/VENDOR_HAL_DRIVER_MATRIX.md)
- [Touchscreen/display port plan](docs/bringup/INPUT_DISPLAY_PORTING.md)
- [Thermal/CPU/memory audit](docs/bringup/THERMAL_CPU_MEMORY_AUDIT.md)
- [USB/charging port audit](docs/bringup/USB_CHARGING_PORT_AUDIT.md)
- [BakaSU v4.2.0-rc3 integration plan](docs/BAKASU_INTEGRATION.md)
- [BakaSU 5.10 Manual Hook map](docs/bringup/BAKASU_5_10_HOOK_MAP.md)
- [FTS/NVT, LZ4 v1.11.1 and BakaSU integration research addendum](docs/INTEGRATION_RESEARCH_2026-12-16.md)
- [Build #316 verification and next-stage audit](docs/bringup/BUILD_316_VERIFICATION_AND_NEXT_STAGE_2026-12-16.md)
- [Build #316 compiler warning inventory and review baseline](docs/bringup/BUILD_316_COMPILER_WARNING_INVENTORY.md)
- [Continuation audit — latest CI, subsystem blockers and local directory status](docs/bringup/SESSION_AUDIT_2026-12-16_1452.md)
- [CI failure root cause and verifier fix — 2026-12-16](docs/bringup/CI_FAILURE_ROOT_CAUSE_2026-12-16.md)
- [DSI panel address-cell correction and built-in driver inventory — 2026-12-16](docs/bringup/DSI_PANEL_ADDRESS_CELLS_AND_DRIVER_INVENTORY_2026-12-16.md)
- [Build #306 verification and next hardware stage — 2026-12-16](docs/bringup/BUILD_306_VERIFICATION_AND_NEXT_STAGE_2026-12-16.md)
- [Linux 4.9.337 vendor reference and 5.10 port matrix — 2026-12-16](docs/bringup/VENDOR_4_9_337_PORT_REFERENCE_MATRIX_2026-12-16.md)

## Latest verified build checkpoint

**Build #380 passed** on framework commit `0fb850939ef9706a2b1b1eb34f376ee1114b3490`: [GitHub Actions run #380](https://github.com/synarwars/SynThink-5.10/actions/runs/49957767078). Patch Validation #148 also passed: [run #148](https://github.com/synarwars/SynThink-5.10/actions/runs/49957767103).

The #380 diagnostic artifact (ID `17072423500`, SHA-256 `676de33329c5c427dab4b4fec8c83b177083326fa5421f5bdcd00099843012ee`) contains `vmlinux`, ARM64 `Image`, `Image.gz`, the available Beryllium DTB, config and inventories. CI verified gzip integrity and decompression round-trip. Compiler inventory: 74 warnings, 0 errors, 0 high-attention bucket; the previous Clang typecheck initialization and blk-mq alignment warning families are absent. Built-in inventory: 707 entries; loadable modules: 0.

The narrow follow-up warning-cleanup transform is now in Patch Validation #151 (PASS); Build #383 is compiling at the current checkpoint: [Build #383](https://github.com/synarwars/SynThink-5.10/actions/runs/49959688014). Do not count the warning cleanup as build-verified until #383 completes.

See [the current Build #380 checkpoint](docs/bringup/CI_BUILD_367_CHECKPOINT_2026-12-17.md), [warning triage](docs/bringup/BUILD_367_WARNING_TRIAGE_2026-12-17.md), [Clang typecheck fix](docs/bringup/CLANG_TYPECHECK_FIX_2026-12-17.md), and [ArrowOS 13 boot/touch audit](docs/bringup/ARROWOS13_BOOT_AND_TOUCH_AUDIT_2026-12-17.md).

A separate Linux 5.10.246 KGSL donor audit against the pinned target is complete: [KGSL donor audit workflow #2](https://github.com/synarwars/SynThink-5.10/actions/runs/49960410930). It found 135 KGSL source files, 75 Makefile object references, 19 Adreno 6xx files, 82 donor headers absent from the target, and 3 includes unresolved in the sparse donor checkout. This is dependency inventory only; KGSL remains disabled.

Only the MP v2.1 Beryllium DTB identity is currently built and verified; four board variants remain deferred. The diagnostics artifact is not a boot.img or recovery ZIP. No physical POCO F1 boot test is recorded, and Linux 5.10 does not automatically support arbitrary Linux 4.9 vendor modules.

## Hardware and release policy

The project is not a flashable release. Major remaining gaps include full NVT and FTS/FT8719 touch behavior, requested FT5452 support, DT2W/DT2S, EBBG/Tianma panel variants, KGSL/Adreno 630 + GMU, camera_v2, VIDC, charger/fuel-gauge/USB-PD, full reserved-memory and five-board DTB semantics, BakaSU Manual Hook compile/runtime validation, Magisk ramdisk validation, and physical boot/stability tests.

Do not infer that DRM is a substitute for the legacy KGSL vendor ABI, that generic DWC3/Type-C means charging works, or that a compile-time option proves runtime hardware support. Preserve Android userspace LMKD/PSI/memcg/ZRAM and benchmark any scheduler or reclaim changes before claiming reduced stutter.

## References

- [SynThink 5.4 project](https://github.com/synarwars/SynThink-Kernel)
- [POCO F1 Linux 5.10 source branch](https://github.com/pundiramit/linux/tree/beryllium-android-5.10)
- [Linux 5.10 Kbuild LLVM documentation](https://www.kernel.org/doc/html/v5.10/kbuild/llvm.html)
- [Neutron Clang catalogue](https://github.com/Neutron-Toolchains/clang-build-catalogue)
- [Neutron AntMan](https://github.com/Neutron-Toolchains/antman)
- [AnyKernel3](https://github.com/osm0sis/AnyKernel3)
- [Beryllium Linux 4.9 reference](https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/49ad7e7fe816d44bc99f6cacd21c142e79e04e66)
- [LZ4 v1.11.1 release](https://github.com/lz4/lz4/releases/tag/v1.11.1)

A successful compile does not prove that the kernel boots or that all phone hardware works. Runtime testing on beryllium is required before a flashable release.