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

- [Whole-kernel integration master audit](docs/bringup/SYSTEM_INTEGRATION_MASTER_AUDIT.md)
- [Consolidated progress and subsystem audit — 2026-12-16](docs/PROGRESS_2026-12-16.md)
- [Latest progress ledger and open blockers — 2026-12-16](docs/bringup/PROGRESS_2026-12-16.md)
- [Bring-up status and CI history](docs/bringup/STATUS.md)
- [Boot compatibility matrix](docs/bringup/BOOT_COMPATIBILITY.md)
- [Five-variant Beryllium DTB matrix](docs/bringup/BERYLLIUM_DTB_MATRIX.md)
- [ROM golden DTB comparison](docs/bringup/ROM_GOLDEN_DTB_COMPARISON.md)
- [SDM845 revision driver-match audit](docs/bringup/SDM845_REVISION_DRIVER_MATCH_AUDIT.md)
- [Vendor HAL ↔ kernel driver matrix](docs/bringup/VENDOR_HAL_DRIVER_MATRIX.md)
- [Touchscreen/display port plan](docs/bringup/INPUT_DISPLAY_PORTING.md)
- [Thermal/CPU/memory audit](docs/bringup/THERMAL_CPU_MEMORY_AUDIT.md)
- [USB/charging port audit](docs/bringup/USB_CHARGING_PORT_AUDIT.md)
- [BakaSU v4.2.0-rc3 integration plan](docs/BAKASU_INTEGRATION.md)
- [BakaSU 5.10 Manual Hook map](docs/bringup/BAKASU_5_10_HOOK_MAP.md)
- [FTS/NVT, LZ4 v1.11.1 and BakaSU integration research addendum](docs/INTEGRATION_RESEARCH_2026-12-16.md)

## Latest verified build checkpoint

**Build #227 (run `49740094409`, commit `afcbda6dcf7c4ae50312012bcfbad5d549f8563a`) passed all Actions steps.** It compiled AArch64 `vmlinux`, the modules target and the MP v2.1 Beryllium DTB; the FT5452/FT8719 EDT match patch and `CONFIG_TOUCHSCREEN_EDT_FT5X06=y` were included. DTB identity checks passed for board-id (69,0), msm-id (321,0x20001), FDT size 87,822 bytes, and SHA256 verification passed. [Build diagnostics artifact](https://github.com/synarwars/SynThink-5.10/actions/runs/49740094409/artifacts/16972163603).

The next staged backports add optional EDT IOVCC/VCC sequencing and opt-in NVT double-tap wake. EDT IOVCC patch validation #27 passed; the NVT driver patch has passed source-context matching and earlier patch application. The latest complete NVT DTS validation #40 and full Build #246 are still running:
- [Patch validation #40](https://github.com/synarwars/SynThink-5.10/actions/runs/49784623976)
- [Full Build #246](https://github.com/synarwars/SynThink-5.10/actions/runs/49784545998)

Build #227 proves compile and artifact checks for the earlier FTS match patch only. No build has yet proven NVT wake behavior, EBBG panel support, or physical boot. The latest IOVCC/NVT patches remain pending their full-build conclusions. `Image.gz` remains deferred.

## Hardware and release policy

The project is not a flashable release. Major remaining gaps include full NVT and FTS/FT8719 touch behavior, requested FT5452 support, DT2W/DT2S, EBBG/Tianma panel variants, KGSL/Adreno 630 + GMU, camera_v2, VIDC, charger/fuel-gauge/USB-PD, full reserved-memory and five-board DTB semantics, BakaSU Manual Hook, Magisk ramdisk validation, and physical boot/stability tests.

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