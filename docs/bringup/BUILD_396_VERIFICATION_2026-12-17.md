# Build #396 verification and continuation ledger — 2026-12-17

Framework commit: `3e3c753e433c8c57e3ce6b3d7e4b728125af6f28`
Workflow: [Build #396](https://github.com/synarwars/SynThink-5.10/actions/runs/49969166421)
Artifact: [SynThink-5.10-beryllium-build-diagnostics](https://github.com/synarwars/SynThink-5.10/actions/runs/49969166421/artifacts/17077118946)
Artifact SHA-256: `1c48aea944ec70822db98e624e62802a5b437cf089794820256b4884ab8a5f91`

## Verified completed in Build #396

- Workflow completed with conclusion `success`; compile and all configured verification steps passed.
- Source pinned to Linux 5.10.3 commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- ARM64 `vmlinux`, `Image`, and deterministic `Image.gz` generated; gzip integrity and byte-for-byte decompression checks passed.
- All five Beryllium board identity tuples match the audited ArrowOS 4.9 references:
  - P0 v2: board-id `[3c 0]`, msm-id `[141 20000]`
  - P0 v2.1: board-id `[3c 0]`, msm-id `[141 20001]`
  - P1 v2.1: board-id `[3d 0]`, msm-id `[141 20001]`
  - P2 v2.1: board-id `[3e 0]`, msm-id `[141 20001]`
  - base Beryllium: board-id `[45 0]`, msm-id `[141 20001]`
- P0 v2-only SPMI/SMMU/GCC revision deltas are isolated by the DTB matrix verifier.
- Required config gates passed for storage/encryption prerequisites, ZRAM writeback, Android binder/SELinux, PSI/memcg/cpuset/uclamp, CPU frequency, thermal, NVT/EDT, DWC3/Type-C, SPMI ADC/thermal alarm, and BakaSU Manual Hook prerequisites.
- Built-in driver inventory: 708 entries; loadable module count: 0.
- Compiler warning inventory: 63 warnings, 0 errors.
- LZ4 v1.10.0 upstream/API audit passed against the current kernel consumer contract.
- rebaseexp KGSL donor staging completed: 105 source files copied byte-for-byte and dependency audit emitted. This is staging/research, not an integrated KGSL driver.

## Open work — do not mark complete from CI alone

### Boot chain / Linux 4.9 ROM compatibility
- Reconcile the exact ArrowOS 13 boot image header, ramdisk, cmdline, bootconfig, DTB/DTBO selection, reserved-memory layout, firmware and vendor module dependencies.
- Preserve Linux 5.10 target; do not assume Linux 4.9 vendor modules are ABI-compatible with 5.10.
- Produce a device-matched boot image and validate staged boot/recovery behavior on a physical POCO F1.
- Build #396 emitted Image.gz, but it did not create a validated boot.img or recovery-flashable ZIP.

### Recovery packaging
- AnyKernel3 template syntax is audited, but the final installer must still safely select the correct Beryllium board/DTB, preserve ramdisk/AVB/slot assumptions, install kernel payload, and provide rollback/failure behavior.
- Package only after the exact boot-image and DTB integration path is validated. No flashable ZIP is claimed by this ledger.

### GPU / display
- Complete coherent KGSL/Adreno 630 + GMU port from the version-matched 5.10.246 donor, including UAPI, ION/DMA-BUF, SMMU/IOMMU, firmware, devfreq, DT and Kconfig/Makefile dependencies. Keep KGSL disabled until the whole dependency graph builds and userspace ABI is audited.
- Validate DRM/MSM and panel paths separately; cover EBBG/Tianma panel variants and backlight/regulator/reset/DSI timing.
- Verify GPU/display runtime and suspend/resume on hardware.

### Touch
- Finish FT5452 and FT8719 integration with verified panel-specific power rails, reset/IRQ polarity, firmware identity, input reporting and suspend lifecycle.
- Verify DT2W/DT2S for both FTS and NVT; static checks do not prove physical wake, IRQ behavior or acceptable suspend current.
- Validate all panel/controller combinations against the exact board revision; do not select an unverified touch node.

### Root
- BakaSU/ReSukiSU Manual Hook code and config prerequisites compile, but manager compatibility, install flow, SELinux policy, runtime hooks and root persistence remain unverified.
- Magisk ramdisk compatibility is a separate boot-image/installer test and is not proven by built-in KSU compilation.

### Remaining hardware and performance
- Camera/ISP and VIDC stack; USB role switching/data transfer; charging, fuel gauge and thermal charging policy; complete thermal sensor/trip/cooling map; CPU frequency/voltage and scheduler policy; memory reclaim/LMKD/PSI/ZRAM behavior; audio and other board peripherals.
- Stuttering claims require repeatable workload, frame-time, scheduler, thermal and memory-pressure measurements against the stock 4.9 ROM. Avoid speculative scheduler or voltage changes.

### LZ4 v1.10.0
- Upstream commit `ebb370ca83af193212df4dcbadcc5d87bc0de2f0` is fetched and audited in CI.
- Actual kernel port remains open: preserve Linux 5.10 kernel-specific stream layouts, work-memory APIs, crypto and filesystem consumers, preboot/decompressor constraints, then run codec/decompressor regression tests and full builds.

## Next execution order

1. Turn the current LZ4 audit into a kernel-adapted source patch with regression tests; do not replace kernel APIs with userspace-only interfaces.
2. Continue KGSL dependency closure and API/DT reconciliation; keep the driver disabled until full compile and ABI checks pass.
3. Finish FTS/NVT gesture and panel electrical integration using the exact Beryllium board/ROM evidence.
4. Complete boot-image/DTB/ramdisk/vendor compatibility matrix and separate Magisk from BakaSU validation.
5. Add installer packaging only after the boot payload and board selection are proven; run ZIP structure and installer-script tests.
6. Run staged physical boot, recovery, touchscreen, GPU/display, camera, charging, USB, thermal, root and stability tests before publishing a release.

## Evidence boundary

A green GitHub Actions build proves that the selected source/configuration compiled and the scripted checks passed. It does not prove physical boot, all hardware operation, root manager functionality, reduced stuttering, or safe flashing. The current diagnostic artifact is not a recovery installer.

