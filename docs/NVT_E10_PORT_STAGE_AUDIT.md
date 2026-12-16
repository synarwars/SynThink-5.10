# NVT NT36672 E10 vendor-port stage audit

Date: 2026-12-16
Target kernel: 5.10.3 (pundiramit/linux 8675b51ec28a3feafed4e230dd9f62f11b3d8903)
ROM baseline: Linux 4.9.337 (Kaiyaa77Ar/aozora_kernel_beryllium 49ad7e7fe816d44bc99f6cacd21c142e79e04e66)
Preferred donor: Linux 5.4.302 (umrsrn1318/akedore-neo 435c610eeec8938f69134a63e7723fdb9c8fe6ed)

## Confirmed board evidence

The Beryllium P0 vendor DTS (arch/arm64/boot/dts/qcom/beryllium-p0.dtsi) declares the active Novatek E10 candidate:
- I2C controller: &qupv3_se14_i2c, 400 kHz.
- Node: novatek@62, compatible novatek,NVT-ts, address 0x62.
- Rails: vddio-supply = pm8998_l14, lab-supply = lab_regulator, ibb-supply = ibb_regulator.
- Supply names: vddio, lab, ibb.
- Reset GPIO32; IRQ GPIO31, trigger flags 0x2001.
- Pinctrl states: pmx_ts_active and pmx_ts_suspend.
- TP vendor 0x46, hardware revisions 1 and 2.
- Firmware names: novatek_nt36672_e10_hw01.fw and novatek_nt36672_e10_hw02.fw.

Saved device logs referenced in VENDOR_DONOR_4.9_5.4_AUDIT.md identify NT36672 E10, TP vendor 0x46, HW revisions 1/2. They also report missing firmware files and repeated invalid gesture_id 31. Thus the donor protocol exists but the saved device runtime did not prove the current firmware/gesture path is correct.

The same P0 DTS also contains a FocalTech alternate at I2C address 0x38, compatible focaltech,focal, sharing GPIO31/GPIO32 and the same supply family. Keep NVT and FTS variants mutually exclusive in the selected DT; never let both claim the shared IRQ/reset lines.

## 5.4.302 donor source inventory

- drivers/input/touchscreen/xiaomi/nt36xxx_mi/nt36xxx.c (2383 lines)
- nt36xxx.h (217 lines)
- nt36xxx_fw_update.c (1039 lines)
- nt36xxx_ext_proc.c, nt36xxx_mem_map.h, optional MP control RAM files
- Kconfig option TOUCHSCREEN_NT36XXX_MI
- Makefile links the core, firmware updater and extended proc files.

The donor contains firmware request/update and version/checksum handling; config selection based on TP vendor and hardware revision; separate vddio/LAB/IBB regulator acquisition and sequencing; gesture ID parsing and mapping double-click to KEY_WAKEUP; host command 0x13 to enter wake-gesture mode; enable_irq_wake() in the wake-gesture suspend path; and DRM display notifier callback/panel double-click hook.

## Port blockers found before importing donor code

The donor cannot be copied wholesale into the 5.10 tree:
1. It includes drm/drm_notifier.h, which does not exist in the pinned 5.10 target.
2. It optionally includes linux/input/tp_common.h, also absent in the pinned target.
3. It references vendor-only dsi_panel_doubleclick_enable() and drm_notify_data / DRM_EARLY_EVENT_BLANK; the target display tree does not provide that notifier contract.
4. The donor has legacy global struct nvt_ts_data *ts, direct regulator_get/put and non-devm IRQ/lifecycle paths. Port must make teardown, probe failure, multi-device state, IRQ and regulator cleanup robust.
5. The vendor code uses board-specific config selection and firmware filenames; firmware binaries are absent from the current target firmware payload and saved logs reported them missing.
6. enable_irq_wake() appears in suspend, but a matching disable_irq_wake() was not found in the inspected resume path. This needs a balanced wake-IRQ lifecycle before accepting the port.
7. Existing generic 5.10 driver has different data structures, regmap integration and PM implementation. Blindly overlaying the 5.4 file would create duplicate bindings and likely break the source build.

## Safe implementation plan

Stage NVT-1 — create a 5.10-native vendor driver port in a separate source directory, preserving current generic driver as a fallback until validation:
- modernize to per-device state; use devm resource APIs where possible;
- use regulator_bulk or explicit managed rails with exact vendor order and error unwind;
- use GPIO descriptor and pinctrl APIs consistent with 5.10;
- retain controller identification, vendor/revision config selection and firmware request/update only after firmware blobs and licensing/provenance are confirmed;
- port packet parsing from the exact E10 protocol, but add bounds checking and reject invalid gesture IDs without emitting key events;
- balance enable_irq_wake() / disable_irq_wake() and ensure IRQ remains capable of waking the system in gesture mode;
- define a target-supported display/screen-state integration contract; do not leave unresolved vendor notifier externs;
- implement remove/shutdown and all probe-error cleanup paths;
- make NVT/FTS DT nodes mutually exclusive using actual panel variant data.

Stage NVT-2 — compile only the new driver and its dependencies; run sparse/clang warnings and static checks; verify firmware file names, DT schema and regulator ordering.

Stage NVT-3 — compare exact installed Arrosos13 live FDT and vendor firmware before changing the selected DT node; verify E10 panel revision.

Stage NVT-4 — runtime tests: cold boot, firmware load, touch, suspend/resume, gesture wake, no false wake, repeated cycles, display blank/unblank, charger attach/detach and recovery.

## Current acceptance

- Vendor board wiring and E10 config: CONFIRMED in pinned 4.9 DTS and 5.4 donor DTS.
- Donor gesture parser and IRQ wake implementation: PRESENT in 5.4 donor source, but known invalid gesture_id 31 in saved device log; runtime correctness NOT ACCEPTED.
- Target generic NVT object build: PASS.
- Target NVT E10 vendor implementation: NOT PORTED.
- Target NVT DT2W: BLOCKED.
- Target NVT DT2S: BLOCKED pending display/system policy integration.
- Actual Arrosos13 FDT match: OPEN.
- Firmware availability and checksums: OPEN.

NVT remains top priority (100%). Do not spend the next implementation stage on FTS until NVT E10 is ported and statically validated. FT8719 remains the first alternate FTS target (60% priority); FT5452 remains 40% and needs a matching firmware/pramboot blob before full support can be claimed.
