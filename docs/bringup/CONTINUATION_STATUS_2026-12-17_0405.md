# Continuation checkpoint — 2026-12-17 04:05 UTC

## Latest verified build

- Main branch continuation commit: `af45d8ee977e7e33a3c8a7864dcab958154012ec`.
- Build #396: **SUCCESS** — https://github.com/synarwars/SynThink-5.10/actions/runs/49969166421
- Tested framework commit: `3e3c753e433c8c57e3ce6b3d7e4b728125af6f28`.
- Artifact: `SynThink-5.10-beryllium-build-diagnostics`, artifact ID `17077118946`.
- Artifact SHA-256: `1c48aea944ec70822db98e624e62802a5b437cf089794820256b4884ab8a5f91`.
- Kernel source: Linux 5.10.3, pinned commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Build generated ARM64 `vmlinux`, `Image`, deterministic `Image.gz`; five board identity checks passed; 708 built-in drivers and zero loadable modules were inventoried; 63 compiler warnings and zero errors were recorded.
- This is a compile/CI result, not proof of physical boot, complete peripheral functionality, or a flashable release.

## Automated continuation

- Updated `.github/workflows/build-5.10.yml` to run on a twice-daily UTC schedule (`17 4,16 * * *`), while retaining push filtering and manual source/toolchain overrides.
- Scheduled builds continuously re-check the pinned kernel source, patch application, Kconfig, ARM64 compile, DTB identities, Image.gz integrity, output checksums, and diagnostic artifact collection.
- This automation validates and surfaces regressions; it does not automatically invent or apply unreviewed driver ports.

## Implemented / source-level progress

- Linux 5.10 remains the target for the POCO F1 / Beryllium device; compatibility target remains the ArrowOS 13 userspace and boot/vendor environment from Linux 4.9.337.
- Five Beryllium board identity tuples and revision-specific P0 v2 SPMI/SMMU/GCC checks are in CI.
- NVT/NT36xxx, EDT FT8719 wake path, and a separately gated FT5452 DT2W RFC-based port exist in the scripted source path. FT5452 gesture firmware and both controllers' physical wake/suspend behavior remain unverified.
- BakaSU/ReSukiSU Manual Hook prerequisites compile; manager install/root persistence/SELinux runtime tests are outstanding. Magisk ramdisk compatibility is a separate unverified path.
- rebaseexp KGSL donor staging has been audited (105 source files); KGSL/Adreno 630 is not yet integrated/enabled. The 5.10.246 donor dependency inventory is also recorded.
- LZ4 v1.10.0 source/API review and caller audit exist; production kernel LZ4 is unchanged pending a kernel-API-preserving port and decompressor/ZRAM/F2FS regression tests.

## Remaining release blockers — ordered execution

1. Close Adreno 630 KGSL/GMU dependency graph: UAPI, ION/DMA-BUF, SMMU/IOMMU, GMU firmware, clocks/regulators/interconnect/LLCC, devfreq, DT and Kconfig/Makefile; keep KGSL disabled until the complete port builds and userspace ABI is checked.
2. Complete five-board DTS semantic comparison against the actual ROM DTBs, not only identity tuples; verify reserved memory, pinctrl, regulators, clocks, panel and touch associations.
3. Complete NVT/FTS mutually-exclusive panel/controller integration, FT5452/FT8719 firmware identity and gesture lifecycle; establish the handset's exact panel before enabling a node. DT2S belongs to Android display/userspace policy unless hardware evidence requires otherwise.
4. Port LZ4 v1.10.0 only through kernel-specific stream/work-memory and PREBOOT-compatible changes; test boot decompression, zram, F2FS and codec vectors before replacing production code.
5. Close camera/ISP/VIDC, audio/DSP, USB role/data, charging/fuel gauge, PMIC, sensors, modem/connectivity and complete thermal/cooling vendor contracts.
6. Validate memory reclaim/LMKD/ZRAM, scheduler and stutter behavior with repeatable frame-time, memory-pressure and thermal workloads; do not make performance claims from config presence.
7. Reconcile the exact boot image header, ramdisk, cmdline/bootconfig, DTB/DTBO selection, reserved-memory layout, firmware and vendor modules. Linux 4.9 proprietary .ko modules are not binary-compatible with Linux 5.10.
8. Generate a device-matched boot image and recovery ZIP only after all required boot inputs and board selection are verified. Run installer syntax, ZIP structure, checksum and rollback tests.
9. Physical POCO F1 validation remains mandatory: staged boot/recovery, /data decryption, display/touch, both wake gestures, GPU, camera, USB/data, charging, thermal soak, suspend/resume and separate BakaSU/Magisk tests.

## Release status

**Not release-ready.** Build #396 is green, but no device-validated boot image or recovery-flashable ZIP is recorded. Do not label the kernel boot-safe or bug-free until the physical test matrix passes.
