# POCO F1 Beryllium panel and touchscreen audit

Last updated: 2026-12-15

## Evidence sources

- Pinned Linux source: pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903.
- Beryllium DTS: arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts.
- ROM comparison: Boot Compatibility Audit #7, run https://github.com/synarwars/SynThink-5.10/actions/runs/49653499413, artifact 16933861045.
- The selected ROM FDT candidate in that audit is Beryllium MP v2.1 (board ID 0x45). The actual physical board/panel revision is still unknown.

## NVT / Novatek

- The pinned drivers/input/touchscreen/nt36xxx.c is the Novatek NT36xxx driver.
- Its supported chip table includes NT36525, NT36672A, NT36676F, NT36772 and NT36870.
- Its OF match currently contains novatek,nt36525; its DT binding also requires novatek,nt36525.
- beryllium_defconfig enables CONFIG_TOUCHSCREEN_NT36XXX=y.
- The Beryllium DTS uses I2C address 0x62 and compatible = novatek,nt36525, but includes a source TODO comment that it may need novatek,nt36672A. The driver identifies the actual chip by reading trim/chip ID, so do not change the compatible string solely from the panel name.
- The ROM selected FDT uses a different vendor compatible string, novatek,NVT-ts. The source's OF table does not match that exact string.
- The display panel node is tianma,nt36672a; panel controller and touchscreen controller are different devices and must not be conflated.

Status: target 5.10.3 has a generic NT36xxx driver whose chip table includes NT36672A, but its current OF match is only novatek,nt36525 and the Beryllium DTS uses singular reset-gpio while the driver expects reset-gpios. The main candidate patch adds novatek,nt36672a and reset-gpios. The exact vendor NVT driver from the 4.9.337 donor matches novatek,NVT-ts, but its firmware blob and display notifier dependencies remain unresolved. No runtime probe is verified.

## FTS / FocalTech ambiguity

The ROM selected FDT reports focaltech,focal. In the pinned upstream input touchscreen directory:
- edt-ft5x06.c is a FocalTech EDT-FT5x06 family driver.
- Its DT binding accepts EDT compatibles and focaltech,ft6236; it does not list focaltech,focal.
- CONFIG_TOUCHSCREEN_EDT_FT5X06 exists in Kconfig/Makefile but is not enabled in beryllium_defconfig.
- No dedicated focaltech_fts/vendor FocalTech driver source was found in the pinned drivers/input/touchscreen directory.
- stmfts.c / CONFIG_TOUCHSCREEN_STMFTS is a separate STMicroelectronics FingerTip controller driver. It is not a FocalTech driver and must not be treated as FocalTech FTS support.

Status: exact FocalTech vendor driver source is now identified in the Beryllium Linux 4.9.337 Aozora v10 donor (commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66), with matching focaltech,focal OF compatible, FT8719 config and embedded firmware/pramboot. It is not yet ported to 5.10.3; the target lacks the donor's Xiaomi DRM notifier API and the EBBG FT8719 panel variant is not present in the target DTS.

## Display panel

- The pinned Beryllium DTS contains compatible = tianma,nt36672a under DSI0.
- This is source-level panel declaration only; it does not prove that every Beryllium panel revision uses Tianma or that the DSI timing, reset, regulator, backlight and touch pairing are correct.
- The ROM DTB has multiple panel/controller-related compatible strings. The physical panel vendor and touch IC must be read from the actual device or verified by stock DTB selection and hardware ID.

## Required work before changes

1. Confirm actual board ID, LCD vendor/panel ID and touchscreen IC ID from the device or known-good stock boot logs.
2. Identify whether focaltech,focal and novatek,NVT-ts refer to alternative panel FDTs, fallback nodes or simultaneously populated hardware.
3. Compare each ROM touch node's I2C address, interrupt polarity/trigger, reset GPIO, supplies, pinctrl, dimensions, firmware name and wake gestures.
4. Match the exact protocol to a driver. If FocalTech needs a vendor driver, audit its source, license, kernel API, firmware and Kconfig/Kbuild dependencies before porting.
5. Confirm NVT firmware and chip-ID autodetection against the actual controller; resolve the DTS TODO with hardware evidence.
6. Build both controller paths only if the hardware/ROM genuinely requires both; avoid duplicate drivers binding to the same I2C address.
7. Device tests: probe, multi-touch, edge/gesture, suspend/resume, wake, rotation, charging noise and long-run IRQ stability.

## Status

- [x] NVT NT36xxx source, Kconfig, Makefile and defconfig selection inspected.
- [x] FocalTech EDT-FT5x06 source/binding/Kconfig inspected.
- [x] STMicro STMFTS distinguished from FocalTech.
- [x] ROM touch compatibles identified in selected FDT.
- [ ] Actual panel and touchscreen IC IDs confirmed.
- [ ] FocalTech vendor driver/source match resolved.
- [ ] NVT ROM compatible / binding and firmware closure resolved.
- [ ] Panel timing, regulators, GPIOs and DSI validated.
- [ ] Both required touch paths compile and probe.
- [ ] Physical touch/suspend/resume test.

**Decision:** touchscreen gate remains PARTIALLY BLOCKED. NVT is configured but not runtime-verified; FocalTech/FTS support is not established. No driver or DTS changes are authorized yet.


## Candidate NVT OF-binding patch on main — validation pending

Main branch now carries a CI-only candidate patch that retains the NT36525 OF match, adds NT36672A, changes the Beryllium DTS node to novatek,nt36672a, and updates the binding schema to accept both compatibles. This corrects the local Beryllium DTS TODO only if the physical controller is confirmed as NT36672A. It does not add a match for the ROM's separate novatek,NVT-ts string and does not establish firmware/probe correctness. The patch remains unaccepted until patch validation, build and generated-DTB checks pass. Runs #173–#176 failed before compilation due to a malformed patch hunk; corrected validation runs #177–#180 are pending.


## Exact 4.9.337 vendor driver reference discovered

The exact POCO F1 donor is Aozora v10 commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66:
- drivers/input/touchscreen/focaltech_touch matches focaltech,focal and is configured for FT8719 / project e10; its firmware and pramboot are embedded in the source tree.
- drivers/input/touchscreen/nt36xxx matches novatek,NVT-ts and uses hardware-version firmware names from Beryllium P0 DTS.
- The donor P0 DTS contains Tianma NT36672A and EBBG FT8719 panel alternatives, with NVT at I2C 0x62 and FTS at 0x38. Both share reset GPIO 32 and interrupt GPIO 31.
- Both donor drivers use Xiaomi DRM blank notifications; target 5.10.3 lacks that vendor API. The 5.4.302 donor provides a notifier shim, but it depends on drm_panel_notifier_register, which is also absent in the target 5.10.3 tree.
- See [TOUCHSCREEN_BACKPORT_PLAN.md](TOUCHSCREEN_BACKPORT_PLAN.md) for the complete source inventory, dependencies and safe port sequence.


## User clarification: supplied boot log is NVT-only — 2026-12-16

The user clarified that the supplied boot log covers NVT only. There is no FTS audit log in that file because FTS cannot be pressed from boot; no FTS runtime messages were captured. Therefore:

- Do not describe the NVT log as an FTS probe failure.
- Do not claim that the log proves FTS is absent, failed to probe, or failed to bind.
- Record “FTS cannot be pressed from boot” as a user-reported symptom, separate from log evidence.
- NVT observations must be limited to the NVT messages actually present in the uploaded log.

The Linux 5.4.302 Beryllium source is the device-specific reference donor. Linux 4.9.337 remains the ROM/vendor compatibility and board-DTS reference; Linux 5.10.3 remains the actual target. No 5.4 source is copied without API, resource-ownership, Kconfig/Kbuild and DT dependency review.

Safe decision: leave FTS and NVT selection conservative until the physical controller/panel is identified. The two donor nodes share reset/IRQ GPIOs and appear associated with alternative panel/controller paths. Continue source-level FTS audit independently; do not enable both paths unconditionally.


## Upstream Beryllium touchscreen reference cross-check — 2026-12-16

New external reference evidence was reviewed after the source-stage build:

- The 2024–2025 upstream POCO F1 touchscreen series explicitly separates the shared Beryllium I2C/GPI-DMA/pinctrl resources from the panel-specific controller nodes.
- The upstream series identifies Novatek NT36672A for the Tianma variant and FocalTech FT8719 for the EBBG variant. It enables the shared `qupv3_id_1` and `gpi_dma1` resources and adds the panel link for the EBBG FT8719 sequencing requirement.
- The upstream EBBG device-tree example uses `compatible = "focaltech,ft8719"`; it is not evidence that the ROM-specific vendor string `focaltech,focal` is directly supported by the target 5.10.3 driver.
- The upstream Novatek support series is useful as a DT/resource reference, but it does not make the exact vendor ROM string `novatek,NVT-ts` automatically compatible with the pinned target driver.
- The target kernel is pinned Linux 5.10.3 and is built against an Android 4.9 vendor userspace. Do not copy current-mainline DTS or drivers wholesale; compare binding schema, kernel APIs, firmware loading, reset/IRQ polarity, panel notifier/power sequencing and Kconfig/Kbuild dependencies first.

References:
- https://lists.openwall.net/linux-kernel/2024/10/08/111
- https://lkml.iu.edu/hypermail/linux/kernel/2412.1/00169.html
- https://lists.openwall.net/linux-kernel/2025/05/06/3184
- https://linux.googlesource.com/linux/kernel/git/torvalds/linux/+/refs/heads/master/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts

Decision remains unchanged: upstream confirms that Tianma/NT36672A and EBBG/FT8719 are distinct device variants with shared bus resources. Actual panel/controller identification is still required. Do not enable both drivers on the same live node or alter shared reset/IRQ resources without confirming the selected ROM FDT and physical hardware. FTS and NVT runtime support remain unverified.


## Upstream FT5452 / FT8719 generic-driver cross-check — 2026-12-16

The upstream Linux patch for `edt-ft5x06` adds two small variant data structures and I2C/OF IDs:
- FT5452: `max_support_points = 5`, compatible `focaltech,ft5452`.
- FT8719: `max_support_points = 10`, compatible `focaltech,ft8719`.

The patch author explicitly identifies FT8719 in the POCO F1 EBBG variant and FT5452 in Shift6mq. The generic driver patch is a plausible optional FT8719 path for an EBBG Beryllium device, but does not prove that the phone has EBBG or that the ROM vendor node `focaltech,focal` will bind to this generic driver. The generic compatible is separate.

For FT5452, the generic driver code exists upstream, but the inspected Beryllium 4.9 donor and upstream POCO F1 EBBG DTS do not establish FT5452 as a Beryllium hardware variant. Do not add FT5452 to the active Beryllium DTS without physical chip-ID evidence.

The pinned Linux 5.10.3 target already has the same `struct edt_i2c_chip_data`, generic I2C ID table and OF match table needed by the upstream 12-line driver change. The binding YAML also has a simple compatible enum list. This makes a narrow backport technically plausible, but it has not yet been applied or compiled. The driver remains separate from the legacy Xiaomi vendor FTS driver and its display-notifier/firmware path.

References:
- https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html
- https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04444.html
- https://android.googlesource.com/kernel/common/+/9c39d5ab450f7181775957000f4aff33bfef9f7b/drivers/input/touchscreen/edt-ft5x06.c

**Decision:** add the generic driver support only as an optional source capability after the current baseline build completes; do not change the active Beryllium DT node until panel/controller identity is confirmed. No hardware functionality is claimed.


## Build #205 and Stage I update — 2026-12-16

Build #205 artifact `16960217286` confirms `CONFIG_TOUCHSCREEN_NT36XXX=y` and `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`; both `nt36xxx.o` and `edt-ft5x06.o` were compiled. The generated DTB contains `novatek,nt36525` and no FocalTech node. This does not prove runtime probe.

The current branch's FTS patch adds only generic EDT match data for `focaltech,ft5452` and `focaltech,ft8719`; it does not add the ROM's `focaltech,focal` compatible or port the exact Aozora vendor FTS driver. The ROM FDT candidate's `novatek,NVT-ts` compatible also differs from the target generic NVT OF match `novatek,nt36525`. Exact findings are in `docs/TOUCHSCREEN_STAGE_I_FTS_NVT_AUDIT.md`.

The target generic NVT path requests optional `vdd/vio` supplies, while the donor vendor node describes `vddio/LAB/IBB`; the FTS EDT path requests a single `vcc` supply, unlike vendor FTS's multi-rail sequence. Do not claim full FTS/NVT support from object compilation. No active FTS node or physical controller ID is confirmed.


## Build #214 compile evidence and remaining gesture gates — 2026-12-16

- Build #214 (run 49721318188) compiled both `drivers/input/touchscreen/nt36xxx.o` and `drivers/input/touchscreen/edt-ft5x06.o`; the complete `vmlinux` link and Beryllium DTB generation passed.
- This confirms the currently selected generic NVT and EDT-FT5x06 code compile in the source-stage build only. It does not confirm either driver probes on the physical device, matches the ROM FDT, loads the correct firmware, or survives suspend/resume.
- Engineering priority requested by the user: NVT 100% priority; FT8719 60%; FT5452 40%. These are project priority weights, not driver readiness or market share.
- FT8719 and FT5452 are currently only optional generic EDT match-data candidates. The FT8719 Beryllium EBBG variant is supported by donor/upstream evidence; FT5452 is not established as a Beryllium hardware variant. Keep FT5452 optional and do not activate its DT node without chip-ID evidence.
- The ROM vendor compatibles `novatek,NVT-ts` and `focaltech,focal` remain distinct from the generic target bindings currently compiled. The exact Xiaomi/Aozora vendor drivers still need a reviewed API/power/notifier/firmware port.
- DT2W/DT2S are NOT VERIFIED for either NVT or FTS. A wake-command constant or object compilation is insufficient. Required closure: IRQ wake path, gesture packet parsing, input wake event, suspend/resume power sequencing, display blank notifier/panel policy, and separate test of double-tap wake and double-tap sleep. DT2S should remain an Android display/input policy action rather than powering down the panel directly inside the touch driver.
- Keep NVT and FTS controller nodes mutually exclusive for the selected panel variant until shared reset/IRQ ownership and the actual hardware are confirmed. Do not enable both drivers against the same I2C address/resources.
- Status: source compilation PASS; panel identity, vendor binding, firmware, power rails, DT2W, DT2S and runtime tests remain BLOCKED/NOT TESTED.

## Build #214 binary/config evidence — 2026-12-16

- Resolved config enables CONFIG_TOUCHSCREEN_NT36XXX=y and CONFIG_TOUCHSCREEN_EDT_FT5X06=y.
- Read-only strings inspection of the linked vmlinux confirms these compatible strings are compiled: novatek,nt36525; novatek,nt36672a; focaltech,ft5452; focaltech,ft8719. This confirms the FT5452/FT8719 match entries are present in the built binary, not that either controller is attached or operational.
- The generated Beryllium DTB contains a Novatek node only; it has no FTS-compatible node. Do not bind FTS against the NVT panel or add an FTS node until the physical panel/controller ID and board wiring prove it is the installed variant.
- The built NVT driver strings do not include the vendor compatible novatek,NVT-ts. The known Arrosos13 vendor FDT candidate uses that compatible, so a binding alias or vendor-driver port must be reviewed after exact ROM FDT is available; do not add a blind alias.
- No wakeup-gesture/double-tap strings were found in vmlinux. Therefore neither NVT DT2W nor FTS DT2W is accepted as implemented. The generic EDT driver is not a gesture implementation. Vendor NVT reference code demonstrates that real gesture support needs a gesture-mode command, IRQ wake enable and packet-ID parser; it is not achieved by a DT property alone:
  - https://android.googlesource.com/kernel/msm/+/d616c9a54122060c1d23b0de1302746b362dd4b2/drivers/input/touchscreen/nt36xxx/nt36xxx.c
  - https://android.googlesource.com/kernel/msm/+/b6410c3f75259c0ca2df45a01838d2e46272723e/drivers/input/touchscreen/nt36xxx/nt36xxx.h
- The vendor NVT header reference sets WAKEUP_GESTURE to 0 by default, reinforcing that gesture support must be explicitly enabled and validated per firmware/panel.
- Current result: NVT/FTS driver compile and match-table presence PASS; physical binding, firmware, power sequencing, DT2W/DT2S and runtime suspend/resume remain BLOCKED/NOT TESTED.

## Exact Beryllium vendor panel and runtime evidence — 2026-12-16

- Confirmed source versions: target Linux 5.10.3; Beryllium vendor baseline Linux 4.9.337; intermediate donor Linux 5.4.302. Full donor inventory and paths are in VENDOR_DONOR_4.9_5.4_AUDIT.md.
- Saved device dmesg is from 5.4.302-SynThink and identifies the active panel as Novatek NT36672 E10, TP vendor 0x46 (70), hardware revision 1 or 2. It is hardware/runtime evidence, not the exact Arrosos13 4.9 boot image.
- Vendor firmware names are novatek_nt36672_e10_hw01.fw and novatek_nt36672_e10_hw02.fw. The saved log reports the requested firmware file missing. The controller may have pre-existing firmware in its flash, but the kernel firmware deployment is not reproducible until the correct blob is available.
- Vendor DTS: I2C address 0x62, compatible novatek,NVT-ts, vddio from pm8998_l14, LAB from lab_regulator, IBB from ibb_regulator, IRQ GPIO31 (flags 0x2001), reset GPIO32, and config array for TP vendor 0x46 / hardware revisions 1 and 2.
- The vendor driver uses the 0x13 host command, gesture packet parser, enable_irq_wake and KEY_WAKEUP reporting. Saved runtime log says gesture wake mode enabled but repeatedly reports gesture_id 31 invalid. Treat this as a real gesture/firmware protocol defect to reproduce and fix, not as a working DT2W implementation.
- Current 5.10.3 generic driver only has a wake-mode command and no equivalent vendor packet parser/firmware selection path. The current generated DTB uses novatek,nt36672a and the existing applicator's vdd/vio rails; this does not reproduce the vendor NVT-ts + vddio/LAB/IBB contract. Do not add a compatible alias alone.
- Optional FTS vendor node: compatible focaltech,focal at I2C 0x38; same GPIO31 IRQ and GPIO32 reset; vddio/LAB/IBB rails; project e10, coordinates 1080x2246, max 10 touches and cutoff-power property. Saved device log shows FTS driver initialization but no FTS probe, supporting NVT as the active panel and FTS as alternate only.
- 5.4.302 donor FTS source includes focaltech_gesture.c and FT8719 firmware/pramboot (fw_ft8719_e10.i and FT8719_Pramboot_V0.5_20171221.i). FT5452 upgrade source exists, but a dedicated FT5452 firmware/pramboot blob was not found in the donor tree.
- NVT priority 100%, FT8719 60%, FT5452 40%. NVT/FTS must be mutually exclusive due shared GPIO/reset/rail ownership.
- DT2W is accepted only after correct firmware, gesture parser, IRQ wake and repeated suspend/resume tests. DT2S is an Android display/input policy action, not a direct panel power-cut command from the touch driver.


## Build #217 verified NVT/FTS driver distinction — 2026-12-16

The Build #217 artifact proves only that the generic NT36xxx and generic EDT FT5x06 objects can compile. The build script applies 0001-edt-ft5452-ft8719-match.patch as a generic OF/I2C match-data extension; that patch maps FT5452/FT8719 onto existing EDT register-profile structs. It does not import the Xiaomi FocalTech vendor driver, its FT8719 firmware/pramboot, flash updater, E10 configuration, charger mode or gesture parser. A compatible alias is not equivalent to a complete FT8719/FT5452 port.

The 5.4.302 NVT donor's suspend function sends host command 0x13 and calls enable_irq_wake(). Its inspected resume function does not call disable_irq_wake(). This is a donor lifecycle defect to correct in a 5.10-native port; do not copy the suspend/resume pair unchanged. The donor NVT parser rejects gesture IDs above DATA_PROTOCOL; the saved E10 device log reports gesture_id 31, so the donor gesture path is not accepted as working.

The 5.4.302 FTS donor does contain a separate gesture parser and balanced enable_irq_wake()/disable_irq_wake() calls in its gesture suspend/resume helpers. However, FTS_GESTURE_EN defaults to 0 in its config, the driver relies on a Xiaomi DRM panel notifier and legacy global state, and its regulator/firmware/pramboot integration is not in the target. This is a source reference, not a ready-to-copy 5.10 driver.

Upstream Beryllium DTS references distinguish Tianma + NT36672A (NVT) from EBBG + FT8719 (FTS). The target's single current DTS is the Tianma/NVT path. The FTS node is absent by design from that selected DTB; it should be added as a separate EBBG panel DTB only after a safe shared-DTS split and target FTS driver port. FT5452 is a separate IC identity and must not be inferred from FT8719 panel data.

References:
- https://lists.openwall.net/linux-kernel/2024/10/08/111
- https://linux.googlesource.com/linux/kernel/git/torvalds/linux/+/refs/heads/master/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts
- https://lists.openwall.net/linux-kernel/2023/08/08/1541

Decision: NVT remains first implementation priority (100%). FT8719 remains alternate panel priority (60%); FT5452 remains separate alternate target (40%). Both gesture paths remain BLOCKED until the protocol, firmware, display policy and balanced wake lifecycle are ported and tested.
