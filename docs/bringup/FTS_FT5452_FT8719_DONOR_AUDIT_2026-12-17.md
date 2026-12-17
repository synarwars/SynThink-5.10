# FocalTech FT5452 / FT8719 donor audit — 2026-12-17

## Source provenance

- Device-reference source: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66` (Linux 4.9.337).
- Exact source archive: `aozora-beryllium-4.9.337-device-reference.tar.zst`.
- SHA-256: `82d10287c069d5d23f2f8b5792563464b28cf71f68654f407e07e881c6654982`.
- Source intake container archive SHA-256: `1f4d5436b7fea67617fc8cead1ccb277b471cc6ffa31e9822d85e22f69742c29`.
- Inspected subtree: `drivers/input/touchscreen/focaltech_touch/`.

## What the donor actually proves

### FT8719

- The donor's compile-time `FTS_CHIP_TYPE` is `_FT8719`; its chip mapping identifies FT8719 with ID `0x0D`.
- `FTS_GESTURE_EN` is enabled in that same FT8719 build.
- Gesture control uses `FTS_REG_GESTURE_EN=0xD0`; gesture output is read from `0xD3`; double-click gesture ID is `0x24`, reported as `KEY_WAKEUP`.
- Suspend arms registers `0xD1`, `0xD2`, `0xD5`–`0xD8`, then enables `0xD0`; resume disables `0xD0`. The code retries and verifies register state.
- The driver separately enables/disables IRQ wake in its PM callbacks when LPWG mode is active, and sets device wake capability.
- FT8719 firmware upgrade uses chip type `0x0D`, application offset `0x2000`, new flash mode and a bundled FT8719 pramboot.

### FT5452

- The same vendor tree has a separate `upgrade_func_ft5452` entry with chip type `0x81`, application offset `0x0000`, `pramboot_supported=false`, and HID support.
- The FT5452 upgrade routine uses a different bootloader/flash flow and performs its own ECC validation.
- **The inspected donor does not establish FT5452 gesture-register compatibility.** Its active `FTS_CHIP_TYPE` is FT8719, so the generic gesture code cannot be assumed to work on FT5452.
- Firmware upgrade registration alone is not evidence that a particular FT5452 firmware image is present, correct for the panel, or safe to flash.

## Current Linux 5.10 integration

- The target uses upstream `edt-ft5x06`, with separate match data for FT5452 and FT8719 and optional IOVCC sequencing.
- The existing DT2W backport is explicitly FT8719-only, gated by `wakeup-source`, with IRQ wake lifecycle and KEY_WAKEUP reporting. Its register sequence is cross-checked against the FT8719-configured 4.9 donor.
- FT5452 is deliberately not marked gesture-capable. No FT5452 DT2W register sequence is added from inference.
- The ROM DTB inventory identifies EBBG FT8719 as one panel alternative; it does not identify FT5452 as a Beryllium panel alternative. Actual panel and board identity still need to be read from the user's handset/boot image.

## Remaining work

1. Find a source/firmware pair explicitly validated for FT5452 gesture mode, or obtain a panel-specific FT5452 register protocol from the device vendor. Do not reuse FT8719's `0xD0`–`0xD8` protocol without evidence.
2. Port firmware-upgrade support only after exact chip IDs, firmware provenance, image integrity, bootloader sequence and recovery-on-failure behavior are established. The current Linux 5.10 EDT driver does not become a firmware flasher merely by adding match data.
3. For FT8719, retain the existing gated wake implementation but validate the actual EBBG panel's supply rails, reset/IRQ polarity, firmware, suspend/resume and repeated wake cycles on hardware.
4. DT2S remains an Android display/userspace policy, not a touchscreen register feature.
5. Keep NVT and FTS mutually exclusive in each selected DTB; do not arm both controllers.

## Status

- [x] Inspected vendor FT5452 and FT8719 firmware-upgrade descriptors.
- [x] Identified the exact FT8719 gesture protocol in an FT8719-configured donor.
- [x] Verified the donor's separate LPWG and IRQ-wake PM paths.
- [x] Cross-referenced the FT8719 protocol against the Linux 5.10 FT8719-only patch.
- [ ] FT5452 gesture protocol and firmware validated.
- [ ] FT5452 firmware updater ported and tested.
- [ ] FT8719 panel-specific hardware validation.
- [ ] FT5452/FT8719 panel selection and wake tested on the physical device.

This is source-level evidence, not a runtime or hardware test.
