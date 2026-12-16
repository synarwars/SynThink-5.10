# Touchscreen wake-path static audit

Date: 2026-12-16
Target: pinned Linux 5.10.3 / Beryllium
Scope: static source inspection only; no hardware or runtime claim.

## Target 5.10 state

- Build #217 compiled the generic nt36xxx.o and generic edt-ft5x06.o path.
- The target NVT suspend path enters sleep and asserts reset. It does not implement the E10 gesture parser or a balanced IRQ-wake lifecycle.
- The target EDT FT5x06 driver is not the Xiaomi vendor FocalTech FTS implementation.
- The build pipeline's 0001-edt-ft5452-ft8719-match.patch adds I2C/OF aliases mapped onto existing generic EDT match-data profiles. It does not add FT8719 firmware/pramboot, FT5452 firmware, vendor flash upgrade, E10 config, charger mode, gesture parsing or display notifier integration.
- The generated DTB is the Tianma/NT36672A path. The lack of an FTS node is expected for that selected variant and does not demonstrate EBBG support.

## 5.4.302 donor comparison

### NVT NT36672 E10
- Vendor compatible: novatek,NVT-ts; I2C 0x62; GPIO31 IRQ; GPIO32 reset; vddio/LAB/IBB rails.
- Host command 0x13 and gesture packet parser exist.
- nvt_ts_suspend() calls enable_irq_wake(), but the inspected nvt_ts_resume() does not call disable_irq_wake(). This is a wake-reference lifecycle defect; do not copy unchanged.
- Saved E10 logs report invalid gesture_id 31 and missing firmware files. Donor implementation is not accepted as functional.

### FocalTech FTS
- Vendor compatible: focaltech,focal; I2C 0x38; shares GPIO31/GPIO32 and supply family with the alternate NVT path.
- Vendor source contains gesture parser and IRQ-wake helper calls; gesture config defaults to disabled.
- Donor relies on drm_panel_notifier_register() and Xiaomi panel blank events, legacy global state, vendor power helpers and firmware/pramboot. Target 5.10 lacks this notifier API.
- FT8719 firmware/pramboot is present in the donor. A dedicated FT5452 firmware/pramboot was not found in the inspected donor tree.

## Correct panel split

Upstream Beryllium references distinguish:
- Tianma panel + NT36672A NVT.
- EBBG panel + FT8719 FTS.

The current target DTS is one monolithic Tianma/NVT device tree. Do not add both controller nodes to it: they share GPIO31/32 and rail ownership. A separate EBBG DTB requires a safe common-DTS refactor, correct DSI panel node and a real FT8719 driver.

FT5452 remains a separate alternate controller; it must not be assumed to be FT8719 or inherit its firmware.

## CI audit behavior

tools/audit_touchscreen_wake_paths.py is a read-only static audit. It reports:
- presence of NVT gesture/wake markers and whether IRQ-wake enable/disable calls are balanced at the source-marker level;
- presence of FTS compatible aliases, gesture markers and IRQ-wake markers;
- a global BLOCKED acceptance result until driver, firmware, panel and hardware tests are complete.

It is informational and does not fail the vmlinux/DTB source-stage build.

## Acceptance

- NVT source compile: PASS.
- FTS generic EDT source compile: PASS.
- NVT E10 vendor port: NOT DONE.
- FT8719 vendor port: NOT DONE.
- FT5452 dedicated port/firmware: NOT DONE.
- NVT DT2W: BLOCKED.
- FTS DT2W: BLOCKED.
- DT2S system/display policy: BLOCKED.
- Actual panel ID and Arrosos13 live FDT: OPEN.
- Hardware suspend/resume/gesture tests: NOT DONE.
