# Linux 4.19 Beryllium NVT donor audit — 2026-12-16

## Scope

This review inspects the 4.19-era reference repository
`Beryllium-4-19-Project/android_kernel_xiaomi_sdm845` at immutable commit
`faa27c6a304c5127aabf3fc315424b00053c4b23`, to determine whether its
Novatek driver can be used as a direct implementation source for the
Arrosos13 / Beryllium Linux 4.9.337 NVT E10 target.

This is a source-only donor review. It does not establish the exact Arrosos13
vendor source revision or the live panel wiring of the user's handset.

## Executive finding

**Do not port this 4.19 driver unchanged.** It is a generic NT36xxx vendor
driver donor, not a verified Beryllium E10 implementation. The inspected
repository has no Beryllium-specific DTS in `arch/arm64/boot/dts/qcom`
(the directory contains only `sdm845-mtp.dts` and `sdm845.dtsi`).
Its NVT examples found by code search are for unrelated Qualcomm platform
DTS files. The source uses a global singleton, legacy GPIO ownership, and
has wake gestures and firmware update enabled/disabled in ways that are not
safe to copy blindly.

## Exact source observations

Reference files:
- `drivers/input/touchscreen/nt36xxx/nt36xxx.c`
- `drivers/input/touchscreen/nt36xxx/nt36xxx.h`
- `drivers/input/touchscreen/nt36xxx/Kconfig`
- `drivers/input/touchscreen/nt36xxx/Makefile`

### Driver and state model

- `nt36xxx.c` declares global `struct nvt_ts_data *ts`; many paths dereference
  this singleton. Convert to per-device state before any multi-device or
  robust probe/remove integration.
- I2C HW address is `0x62`; the driver name is `NVT-ts`.
- DT parser reads `novatek,reset-gpio` and `novatek,irq-gpio`.
- GPIO request/free uses `gpio_request_one()` and `gpio_free()`, not managed
  GPIO descriptors. Error unwind and remove lifetime need redesign.
- The header contains fallback GPIO numbers 980 and 943 for non-DT builds.
  These are not the Beryllium GPIO31/32 values and must never be copied into
  the Beryllium target.
- The inspected driver does not implement the target E10 `vddio/LAB/IBB`
  regulator contract. It must not be considered power-sequencing compatible.

### Gesture and suspend

- `WAKEUP_GESTURE` is hard-coded to `0` in the header. This donor therefore
  defaults to deep sleep, not DT2W.
- When compiled with gesture enabled, suspend writes the gesture-mode
  command and calls `enable_irq_wake()`. A balanced resume-side
  `disable_irq_wake()` and IRQ-depth audit are required before porting.
- Display handling is conditional on `CONFIG_DRM_PANEL` notifier or legacy
  framebuffer notifier. The exact callback API and event ordering must be
  adapted to the target 5.10 display stack; notifier names alone are not ABI
  compatibility.
- DT2S remains Android input/display policy. The touch driver must not force
  DSI blanking or cut panel rails.

### Firmware and optional features

- `BOOT_UPDATE_FIRMWARE` is hard-coded to `1`.
- Firmware name is the generic `novatek_ts_fw.bin`, not a proven E10
  HW01/HW02 image with verified project ID/checksum.
- The driver schedules firmware update work after probe. Do not copy this
  auto-update behavior. Keep firmware flashing disabled until the exact
  controller revision, project ID, image provenance, checksum and rollback
  are known.
- The Makefile links core, firmware update, extended proc and MP test objects.
  Factory/proc/MP paths should remain out of the initial boot-critical port
  unless separately justified and reviewed.

## Implications for SynThink 5.10

1. Keep the existing generic NT36xxx implementation labelled as generic only;
   it is not NVT E10 support.
2. Use the 5.4.302 E10 donor review as the E10 protocol reference, but still
   treat its global state, regulator lifecycle, notifier and IRQ-wake behavior
   as hazards to redesign.
3. Obtain the exact Arrosos13 Linux 4.9.337 source revision and live FDT/DTBO
   for the handset before choosing the production DTS node.
4. Implement a native 5.10 driver with per-device state, managed resources,
   E10 rail sequencing, strict I2C/packet bounds checks, balanced IRQ wake,
   proper display-state lifecycle and no automatic firmware flashing.
5. Do not enable NVT and FTS nodes simultaneously if they share GPIO31/32 or
   regulators. NVT remains the user's 100% priority; FT8719 60%; FT5452 40%.

## CI evidence at this checkpoint

- Source Audit #622: [run 49734680851](https://github.com/synarwars/SynThink-5.10/actions/runs/49734680851)
  completed **SUCCESS** on framework HEAD
  `68bee99eff98dc1224d988918da93e5bdec16d2f`.
- All nine substantive checks passed, including full pinned submodule
  checkout, source completeness, BakaSU Manual Hook preparation, GPU/Android
  ABI audit, AnyKernel3 and manifest/script checks.
- GPU source-audit artifact: `16969314880`,
  SHA-256 `e9d9606fd26be2d3a021e3f73a7de16ab3a77f221e7cd5741f77e7ef9e684604`.
- This Source Audit does not compile kernel code and does not prove NVT E10,
  FTS, root runtime, or physical boot.

## Status

4.19 NVT donor review: **COMPLETE (source review only)**.
NVT E10 5.10 port: **NOT IMPLEMENTED / BLOCKED**.
DT2W/DT2S: **NOT VERIFIED**.
Physical Arrosos13 boot: **NOT TESTED**.
`Image.gz`: **DEFERRED**.
