# Stage I — Beryllium touchscreen, FTS/NVT and DT2W/DT2S audit

Date: 2026-12-16  
Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`  
Beryllium 4.9 donor: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.

## Verdict

**Build-time generic driver support: PASS. Actual Beryllium FTS/NVT variant support and DT2W/DT2S: BLOCKED / NOT IMPLEMENTED.** Build #205 compiles generic Novatek NT36xxx and generic EDT-FT5x06 drivers. Its generated DTB contains only the NVT node (`novatek,nt36525`) and no FocalTech node. The FTS patch only adds generic EDT match-data entries; it does not port the Xiaomi FocalTech vendor driver or its gesture/firmware features. No touch hardware probe or gesture test has been performed.

## Build #205 evidence

Build run `49711439953`, artifact `16960217286`, source commit `b0676710058051cf1836f528e0b72b927e29ef05`:
- `CONFIG_TOUCHSCREEN_NT36XXX=y`
- `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`
- Build log compiles `nt36xxx.o` and `edt-ft5x06.o`.
- Parsed generated Beryllium DTB strings contain `novatek,nt36525` and `tianma,nt36672a`; no `focaltech,focal`, `focaltech,ft8719` or `focaltech,ft5452` node is present.

This proves the generic drivers are built, not that both touch controllers are supported or that the selected ROM DTB binds them.

## Novatek: current generic target path

Target driver:
- `drivers/input/touchscreen/nt36xxx.c`, blob `a572d2b87464c6109c27321ddf057469d6c4a621`.
- Chip table includes NT36525 and NT36672A.
- OF table matches only `novatek,nt36525`.
- Target Beryllium DTS has I2C address 0x62, `compatible = "novatek,nt36525"`, a `vdd-supply`, interrupt GPIO 31 and reset GPIO 32. The DTS contains a TODO suggesting NT36672A, but do not change the compatible based only on the display panel name: the driver reads the controller's chip/trim ID.

ROM-selected Beryllium FDT evidence from Boot Compatibility Audit #7 (run `49653499413`, artifact `16933861045`) instead reports `novatek,NVT-ts`. The target generic driver's I2C ID table contains `NVT-ts`, but its OF match table does not include `novatek,NVT-ts`; an OF-created client therefore will not bind through that I2C ID alone. The exact ROM FDT and the generated target DTB are not the same touch binding.

Target generic NVT PM path:
- Suspend disables the IRQ, writes `NT36XXX_CMD_ENTER_SLEEP (0x11)`, and asserts reset.
- Resume deasserts reset, reboots/recalibrates the controller, and re-enables IRQ.
- `NT36XXX_CMD_ENTER_WKUP_GESTURE (0x13)` is defined but unused.
- There is no gesture packet parser, wake-key input capability, IRQ-wake arming or gesture-mode PM sequence.

Target generic NVT power contract requests optional `vdd` and `vio` supplies. The target Beryllium DTS supplies only `vdd`. The 4.9 vendor NVT node instead describes `vddio`, LAB and IBB rails, plus vendor regulator-name properties. This power-contract difference must be reconciled against the actual board before claiming reliable probe/suspend behavior.

## FocalTech FT5452 / FT8719: generic EDT vs vendor FTS

The current build patch `patches/touchscreen/0001-edt-ft5452-ft8719-match.patch` (blob `2e2d92d9869de972a091348ce4a44838794906a6`) adds:
- `focaltech,ft5452` -> generic EDT data with 5 touch points.
- `focaltech,ft8719` -> generic EDT FT5506-compatible data with 10 touch points.
- Matching I2C IDs and DT binding entries.

This is a minimal generic-controller match extension. It does **not** add:
- `focaltech,focal` ROM compatible;
- Xiaomi vendor FT8719 driver, flash/upgrade flow, embedded firmware or pramboot;
- FTS gesture register/packet support or DT2W;
- Beryllium FTS power sequencing (vddio, avdd, LAB, IBB), project/e10 lockdown handling or vendor panel notifier.

Target generic EDT driver (`edt-ft5x06.c`, blob `6ff81d48da86b783cd1ab0ba6d3e6df2d867d671`) requests a single `vcc` regulator, optional reset and optional wake GPIO. It is not equivalent to the donor's full FocalTech power/firmware integration. The target Beryllium DTB contains no FTS node, so the new matches are compiled capabilities only.

Exact POCO F1 vendor FTS reference:
- `focaltech_core.c`, blob `4997d1a4bece9fff7082aa72e2e0820e687188b4`.
- `focaltech_gesture.c`, blob `60d28b9bfabc898bd2c4ec36680f4313cebd4915`.
- `focaltech_config.h`, blob `568ae2e7bb53785fbb6703a30ee38e22baa40285`.

The vendor config selects FT8719 / project e10, gesture enabled and auto-upgrade enabled. Its gesture implementation maps double-click ID 0x24 to KEY_WAKEUP. The driver depends on a Xiaomi DRM display notifier, panel display-name hooks, charger power-supply notification, multiple regulators, pinctrl and firmware/pramboot. These dependencies must be adapted to target DRM/DPU with real events; no no-op notifier or blind file copy is acceptable.

FT5452 has generic EDT match data in this branch, but the POCO F1 donor evidence specifically identifies FT8719 on the EBBG panel variant. Do not assume FT5452 is present in Beryllium without hardware evidence.

## DT2W and DT2S decision

- **DT2W:** neither current generic target path provides a complete verified wake gesture path. NVT's wake command is unused; generic EDT has no double-tap parser. The donor vendor FTS/NVT implementations are references, but require full PM/IRQ/firmware/display-notifier adaptation.
- **DT2S:** display-off is an Android/input-policy action. The touch driver may report a gesture, but must not independently blank the DSI panel or cut panel rails. The actual Arrosos13 input policy/HWC behavior must be verified.
- Do not treat `wakeup-source;` or a defined gesture command constant as implemented DT2W.
- Donor NVT wake gesture IDs include double-click ID 15 -> KEY_WAKEUP. Its firmware update requests `novatek_nt36672_e10.fw` and hardware-specific variants. The exact firmware files were not found in the inspected Arrosos13 firmware inventory; leave boot-time update disabled.
- Donor FTS firmware and FT8719 pramboot are embedded in source, but must be checksum/version validated before use.

## Board variants and GPIO ownership

Donor Beryllium describes two alternative touch/display paths:
- Tianma NT36672A + Novatek NVT at I2C 0x62.
- EBBG FT8719 panel + FocalTech FTS at I2C 0x38.

Both vendor nodes use shared reset/interrupt GPIO 31/32. They are alternative hardware configurations, not two drivers to enable simultaneously. Target generated DTB currently selects Tianma + NVT. Keep FTS optional and disabled until the physical panel/controller is identified.

## Required implementation sequence

1. Read the physical touch controller ID and panel vendor from a known-good stock/ROM boot, or obtain the exact selected FDT for the handset.
2. Decide whether the target must support the ROM's `novatek,NVT-ts` binding, the generic `novatek,nt36525` binding, or both via a carefully reviewed compatible table.
3. Reconcile NVT vdd/vio versus vendor vddio/LAB/IBB supplies, reset polarity, IRQ trigger and pinctrl.
4. Port FocalTech FT8719 vendor support as an optional separate driver if basic generic EDT support is insufficient; initially keep firmware auto-upgrade and gestures disabled.
5. Implement real target DPU blank/unblank notifications or a standard PM/input interface for FTS/NVT; preserve wake IRQ balance and regulator ownership.
6. Add NVT DT2W only after packet format, firmware state and gesture IRQ behavior are validated. Add FTS DT2W only after the target driver parses the correct gesture packet.
7. Implement DT2S through Android input policy/display integration, not by direct panel power manipulation from the touch driver.
8. Test one selected touch variant at a time: I2C probe, chip ID, multitouch, IRQ rate, gesture wake, suspend/resume, charger noise, battery drain and long-run stability.

## Acceptance checklist

- [x] Generic NVT and EDT drivers compile in Build #205.
- [x] Generated target DTB's active touch compatible inspected.
- [x] Generic FT5452/FT8719 EDT match patch inspected.
- [x] Exact Beryllium vendor FTS and NVT sources inspected.
- [ ] Actual physical touchscreen IC and panel variant confirmed.
- [ ] ROM FDT compatible matched by the chosen target driver.
- [ ] NVT power rails and firmware resolved.
- [ ] FTS vendor driver or generic EDT path validated with correct rails/protocol.
- [ ] DT2W works on both required controller variants.
- [ ] DT2S works through Android display/input policy.
- [ ] Physical suspend/resume and long-run touch tests.

**Decision: touch gate remains BLOCKED for full requested features.** Current build has generic driver objects only. Do not advertise FTS/NVT DT2W/DT2S or dual-controller support as complete.
