# SynThink 5.10 — NVT E10 Stage 1 source review
Date: 2026-12-16
Branch: work/full-source-bootstrap
Target: POCO F1 / Beryllium, Linux 5.10.3 with Arrosos13 Linux 4.9 vendor compatibility

## Verified repository and CI checkpoint

- Framework HEAD at review time: c13ef5477aa3ba16b41acf1ca3a77ec248b3b6ea.
- Kernel submodule: pundiramit/linux at 8675b51ec28a3feafed4e230dd9f62f11b3d8903.
- Latest code build: Build #218, run 49730014018, source HEAD 77690973c55622c98306bfd4cce066c0a5699618 — SUCCESS.
- Build #218 completed pinned-source checks, toolchain setup, vmlinux + Beryllium DTB compilation, config/DTB checks, generated-DTB structure audit, NVT/FTS gesture/wake source audit, and diagnostic artifact upload.
- Build #218 artifact: 16968238423, SHA-256 0bf6464af683b242603a44c3cd54036233d8fbf6fb63a49e8f6e5d83a3675193.
- Latest framework Source Audit #612, run 49730634413, checked HEAD c13ef5477aa3ba16b41acf1ca3a77ec248b3b6ea — SUCCESS; all reported job steps completed successfully.
- These are source/build verification results only. No physical boot, touchscreen probe, DT2W/DT2S, Android graphics acceleration, camera, charging, USB, or root-manager runtime pass is claimed.
- Image.gz remains deliberately deferred.

## User-defined touchscreen priorities

These are engineering priority weights, not estimates of market share:
1. NVT: 100% — primary mandatory target.
2. FT8719: 60% — first alternate FTS target.
3. FT5452: 40% — secondary alternate FTS target.

NVT E10 must be completed and statically validated before shifting implementation effort to the FTS vendor port. NVT and FTS nodes must remain mutually exclusive when they share GPIO31 IRQ and GPIO32 reset wiring.

## Exact NVT E10 source review

Pinned preferred donor:
- umrsrn1318/akedore-neo
- Commit 435c610eeec8938f69134a63e7723fdb9c8fe6ed
- drivers/input/touchscreen/xiaomi/nt36xxx_mi/nt36xxx.c
- drivers/input/touchscreen/xiaomi/nt36xxx_mi/nt36xxx.h

Board evidence from the Beryllium 4.9 vendor DTS:
- I2C address 0x62 on QUPv3 SE14 at 400 kHz.
- OF compatible novatek,NVT-ts.
- Supplies: vddio, LAB and IBB; vddio maps to PM8998 L14.
- Reset GPIO32, IRQ GPIO31, active/suspend pinctrl states.
- E10 firmware variants are hardware-revision specific; exact firmware payloads/checksums must be confirmed before enabling any automatic update.

### Confirmed donor behavior and port hazards

1. The vendor driver uses a global singleton `struct nvt_ts_data *ts`; convert to per-device state and use `i2c_get_clientdata()` / `input_get_drvdata()` consistently.
2. It uses legacy GPIO request/free and direct `regulator_get()/regulator_put()`. Convert to descriptor GPIOs and managed regulator acquisition with explicit, documented enable order and full failure unwind.
3. The donor uses vddio + LAB + IBB. The generic Linux 5.10 NT36xxx path currently requests optional vdd/vio rails and is not an equivalent E10 power implementation. Do not claim the existing generic driver/DT patch is a completed vendor E10 port.
4. Donor OF binding is `novatek,NVT-ts`; target generic driver binding and the generated target DTB have used different compatibles in prior builds. Resolve the exact ROM-selected live FDT and support the real compatible deliberately; do not assume an I2C ID table match compensates for a missing OF match.
5. The donor depends on Xiaomi `drm/drm_notifier.h`, `DRM_EARLY_EVENT_BLANK`, `DRM_EVENT_BLANK`, and external `dsi_panel_doubleclick_enable()`. Those are not a drop-in Linux 5.10 DRM/DPU contract. Replace with a real target-supported panel/display state interface; no no-op notifier or unresolved vendor externs.
6. The donor suspend path sends host command 0x13 and calls `enable_irq_wake()`. No matching `disable_irq_wake()` was found in the inspected resume path. The port must balance IRQ wake enable/disable on every success, failure, resume and remove path.
7. Gesture report maps double-click ID 15 to KEY_WAKEUP. It accepts custom data protocol ID 30, and rejects IDs greater than 30. Saved Beryllium logs report invalid gesture_id 31; preserve strict packet bounds/checksum validation and reject malformed/unknown packets without reporting a wake key.
8. IRQ handling reads the gesture packet while the display is off, dispatches the gesture parser, and re-enables the IRQ. The 5.10 port must ensure IRQ disable depth, threaded handler synchronization, wakeup-source reporting and lock ordering are balanced.
9. Firmware update is scheduled after probe in the donor. Keep boot-time firmware update disabled until exact E10 HW01/HW02 firmware files, project/vendor/revision selection, checksum and rollback behavior are verified. Do not flash firmware as part of the first port.
10. The donor includes proc/debug/MP/ESD and Xiaomi mode-switch paths. Port only what is required for touch + safe suspend/wake first; keep optional factory/debug interfaces out of the initial boot-critical series.

## Important correction to current generic NVT baseline

The current generic NT36xxx build and the NVT E10 vendor implementation are different support levels. The generic driver compiling and a generated DTB containing an NT36672A candidate compatible do not prove:
- ROM OF binding compatibility with `novatek,NVT-ts`;
- E10-specific vddio/LAB/IBB rail sequencing;
- E10 firmware/project/revision correctness;
- vendor gesture packet behavior;
- DT2W or DT2S.

Until the 5.10-native E10 port closes these contracts, keep the generic baseline as a diagnostic/compile reference and mark NVT E10 runtime support BLOCKED. Do not enable two alternative NVT/FTS nodes against shared GPIO resources.

## Stage NVT-1 implementation plan

### NVT-1A — isolated driver skeleton
- Add a separate 5.10-native vendor driver directory and Kconfig/Kbuild option; do not overwrite the generic NT36xxx driver.
- Use per-device state, managed input/I2C/IRQ/GPIO/pinctrl/regulator resources, and complete remove/shutdown handling.
- Add OF match for the exact ROM compatible only after matching the actual FDT contract.
- Keep firmware auto-update, proc flash, factory MP tests and ESD worker disabled initially.

### NVT-1B — power and reset
- Implement vddio/LAB/IBB resource acquisition and board-approved sequencing.
- Handle partial regulator acquisition and enable failures with reverse-order rollback.
- Reconcile reset polarity, IRQ trigger, pinctrl and suspend power retention against the exact Beryllium revision.
- Do not invent voltage values or change shared GPIO ownership.

### NVT-1C — normal touch protocol
- Port only chip identification, firmware info, normal touch packet parsing and multitouch reporting.
- Add packet length, finger-index, coordinate and transfer-result validation.
- Keep the generic driver available behind a separate Kconfig option until the vendor path passes compile and static tests.

### NVT-1D — suspend, DT2W and resume
- Port the E10 gesture command and parser from the exact donor protocol.
- Report KEY_WAKEUP only for verified double-click packet ID 15.
- Balance `enable_irq_wake()` and `disable_irq_wake()`; retain required rails and IRQ state during suspend.
- Restore normal firmware mode, reset/recalibrate only when required, and recover cleanly from failed I2C transfers.
- DT2S remains Android input/display policy work; the touch driver must not directly blank DSI or cut panel rails.

### NVT-1E — static and runtime gates
- Compile the isolated driver with W=1 and relevant sparse/clang checks.
- Run DT schema checks and inspect generated DTB strings/nodes.
- Test probe, chip ID, normal multitouch, repeated suspend/resume, gesture wake, IRQ wake depth, charger attach/detach and long-run touch on actual hardware.
- Only after these gates pass may NVT E10 be marked integrated. Physical boot remains a separate acceptance gate.

## Remaining project gates after NVT

1. Complete NVT E10 first.
2. FT8719 5.10 vendor port and gesture/power/firmware integration (60% priority).
3. FT5452 matching data, panel/firmware verification and optional support (40% priority).
4. DT2S Android input policy/display integration.
5. KGSL A630/GMU, ION UAPI, QMP transport, SMMU, firmware/PAS, clocks and SDE/display ABI.
6. Reserved-memory/FDT ownership and exact Arrosos13 boot chain.
7. TSENS/thermal, PMIC charger/gauge, USB/QMP/Type-C, camera/CSI/ISP, audio/media and sensors.
8. Memory pressure/reclaim/ZRAM/LZ4 kernel codec, CPU/GPU frequency and stutter measurements.
9. BakaSU manager/runtime and Magisk ramdisk integration tests.
10. Reversible physical boot and functional test matrix.

## Acceptance definitions

- SOURCE AUDIT PASS: pinned sources, static scripts and source completeness checks pass.
- BUILD PASS: specified vmlinux/DTB or objects compile and outputs/checksums verify.
- DRIVER INTEGRATION PASS: correct binding, resources, firmware contract, PM and input path are statically validated and compile.
- SUBSYSTEM PASS: driver probes and functions on the actual handset under suspend/resume and long-run tests.
- BOOT PASS: exact POCO F1 + exact Arrosos13 build boots, Android userspace starts, storage mounts, and core hardware/root tests pass.

Current NVT E10 status: donor source reviewed; implementation not yet ported; firmware, live FDT, power/IRQ and gesture runtime remain open. Do not mark DT2W/DT2S or physical boot complete.


## Build-pipeline correction discovered after Stage 1 review

The current build helper `.github/scripts/build-beryllium.sh` applies `tools/apply_nvt_beryllium_patch.py` to the generic `drivers/input/touchscreen/nt36xxx.c`. That applicator adds the generic `novatek,nt36672a` compatible and optional `vdd/vio` regulator handling. This is not the exact ROM vendor E10 contract:
- ROM E10 compatible: `novatek,NVT-ts`.
- ROM E10 rails: `vddio`, `lab`, `ibb`.
- ROM E10 firmware selection: `novatek_nt36672_e10_hw01.fw` / `novatek_nt36672_e10_hw02.fw`.
- ROM E10 wake path: vendor gesture packet parser and IRQ-wake lifecycle.

Consequently, Build #218 proves the generic NT36xxx baseline compiles, not that NVT E10 is integrated. Added `tools/audit_nvt_e10_contract.py` and a build-workflow diagnostic step so CI records the gap explicitly. The next implementation must be a separate 5.10-native E10 port; do not relabel the generic driver as full E10 support.


## Follow-up CI evidence — Build #219 / Source Audit #617

- Build #219 [49732940885](https://github.com/synarwars/SynThink-5.10/actions/runs/49732940885) completed successfully on framework HEAD `9d88225ed11117023bc90e26e67ab9ead8c3b769`; `vmlinux` and Beryllium DTB compile and all static steps passed.
- Its generated-DTB audit explicitly says **no FTS-compatible node was found**. FT5452/FT8719 alias strings in the driver are not evidence that either FTS panel is selected or functional.
- The NVT E10 vendor-contract diagnostic is **BLOCKED**. It states the generic NT36xxx path is not a complete E10 vendor port; no E10/DT2W/DT2S claim is allowed.
- Source Audit #617 [49732968347](https://github.com/synarwars/SynThink-5.10/actions/runs/49732968347) passed on framework HEAD `5500be8061729bf338365e115597a9bea41f2140`, including BakaSU Manual Hook source preparation and GPU/Android ABI audit. This is not BakaSU runtime proof.
- Build #219 artifact: `16968129910`, ZIP digest `sha256:a9dc3588bf9ebb5d57935a896135ec79499fcc20d789c790563c777e7b38392f`.
- The current branch's latest change after Build #219 is documentation-only. Source Audit #617 covers the current branch HEAD.

## Revised gate order

Do not begin by enabling FTS compatible strings or merging NVT and FTS into a single active DT node. First resolve the live Arrosos13 panel variant and its exact 4.9.337 DTS/vendor driver. NVT E10 remains the 100% implementation priority. FT8719 (60%) and FT5452 (40%) are alternate panel targets and require separate, mutually exclusive board descriptions if they share GPIO31/32.

For NVT E10, next implementation is a dedicated 5.10-native driver, not another generic NT36xxx patch. Required gates remain per-device lifetime, managed resource unwind, vddio/LAB/IBB, exact OF binding, packet validation, balanced IRQ wake, display-state lifecycle, firmware provenance/rollback and hardware suspend/wake testing. Keep auto-flash disabled.

DT2W is a touch-controller gesture/wakeup path; DT2S is Android input/display policy. The kernel driver must not directly blank DSI or cut panel rails to implement DT2S.
