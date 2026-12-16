# Touchscreen gesture audit: DT2W / DT2S

Date: 2026-12-16  
Target: POCO F1 / Beryllium, Linux 5.10.3 target, Arrosos13 vendor/userspace baseline Linux 4.9.

## Executive status

| Path | Current build/source state | DT2W | DT2S |
|---|---|---|---|
| Generic Novatek NT36xxx | Built-in and present in Build #201; DTB compatible currently `novatek,nt36525` | NOT IMPLEMENTED | Needs Android/display gesture policy |
| Generic FocalTech EDT | Driver exists in source but disabled in Build #201 | Not available in current config | Needs Android/display gesture policy |
| FT5452 generic EDT | Upstream match patch exists; not yet backported | 2026 RFC adds gesture support for FT5452 only; not integrated or tested | Not a controller responsibility |
| FT8719 generic EDT | Upstream match patch exists; not yet backported | Not proven by the FT5452 RFC | Not a controller responsibility |
| Xiaomi vendor FTS / NVT | 4.9/5.4 donor implementations exist | Vendor gesture code is a reference; notifier/firmware/PM dependencies not ported | Requires Android/display integration |

## Build #201 evidence

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49708318244 — SUCCESS.
- Artifact ID: 16957729614; source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Config: `CONFIG_TOUCHSCREEN_NT36XXX=y`; `CONFIG_TOUCHSCREEN_EDT_FT5X06` is disabled.
- DTB contains `novatek,nt36525` and no FocalTech node.
- `nm vmlinux` confirms NVT driver symbols, but this is only linked-source evidence, not a physical probe test.

## Novatek NT36xxx target audit

The pinned target driver defines `NT36XXX_CMD_ENTER_WKUP_GESTURE = 0x13`, but no code references the command. Its suspend function currently:

1. Disables the touchscreen IRQ.
2. Writes `NT36XXX_CMD_ENTER_SLEEP = 0x11`.
3. Asserts the reset GPIO.

Resume deasserts reset, boots/recalibrates the controller, and re-enables IRQ. There is no gesture packet parser, wake-event input capability, IRQ wake arming, or wake gesture PM path. Therefore the current generic driver cannot provide DT2W even though the command constant is present.

The 4.9 vendor NVT source is the device-specific reference. Before porting, trace:
- exact gesture enable command and firmware state transition;
- gesture packet address/format, checksum and valid gesture IDs;
- interrupt behavior while in gesture mode;
- whether controller stays powered and which regulators/GPIOs must remain active;
- wake IRQ enable/disable balance and resume recovery;
- exact NVT firmware variant and project ID.

Do not merely replace sleep command 0x11 with 0x13: the IRQ handler must distinguish gesture packets from normal touch reports and report a wake key without corrupting the normal report path.

## FocalTech FT5452 / FT8719

### Generic controller support

The upstream 2024 EDT driver patch adds:
- `focaltech,ft5452`: 5 touch points;
- `focaltech,ft8719`: 10 touch points.

The patch author identifies FT8719 in the POCO F1 EBBG variant and FT5452 in Shift6mq. This adds controller identification/match data; it does not itself implement gestures.

### Gesture support status

A 2026-11 RFC adds gesture-mode registers, event child nodes, and a separate input device for wake gestures. The patch sets the gesture capability flag for FT5452 only. It is an RFC and not integrated into this target. It does not prove FT8719 DT2W.

The Xiaomi vendor FT8719 driver has a gesture implementation, but its dependencies include firmware/pramboot, panel blank notifications, and vendor display integration. The target 5.10.3 tree does not expose the same Xiaomi DRM notifier API. Porting only the gesture file without the complete lifecycle is unsafe.

## DT2W and DT2S are different paths

- **DT2W:** controller detects a double tap while the display is off, IRQ wakes the system, and Android handles the wake key. Requires controller firmware gesture mode, retained power, IRQ wake configuration, gesture parsing and PM recovery.
- **DT2S:** generally an Android/UI action that turns the display off after a double tap while the display is on. The touch driver may expose an input gesture, but display blanking and panel power must be coordinated by userspace/display stack. Do not make the touch driver independently cut DSI power.
- `wakeup-source;` alone only describes PM wake capability. It does not create double-tap detection.
- A kernel-only `KEY_WAKEUP` report is not enough if the ROM input policy does not consume it.

## Board and panel constraints

The Beryllium donor identifies Tianma/NT36672A + Novatek and EBBG + FT8719 as alternative touch/panel paths. The donor NVT and FTS nodes share reset/interrupt GPIO resources. The physical panel/controller must be identified before enabling a node. Do not bind both touch drivers to the same hardware or use `focaltech,focal`, `focaltech,fts_ts`, and `focaltech,ft8719` as interchangeable compatible strings.

## Implementation sequence

1. Keep the successful Build #201 baseline immutable and reproducible.
2. Add optional generic EDT match data for FT5452/FT8719 as a separate patch; add binding compatibles; build the driver with no active DTS node.
3. Review the 2026 FT5452 gesture RFC against Linux 5.10 APIs and integrate only if the required firmware/controller behavior is proven. Do not advertise FT8719 DT2W from that patch.
4. Audit the 4.9 NVT vendor gesture implementation and exact packet protocol. Port NVT DT2W only with complete IRQ, input, PM and regulator sequencing.
5. Build NVT and FTS alternatives independently; keep them mutually exclusive for the selected panel.
6. Add DT2S through Android input policy/display stack only after confirming how Arrosos13 consumes gesture events.
7. Test on hardware: probe, input events, gesture wake, double-tap false positives, battery drain, suspend/resume, charging, screen blank/unblank and long-run stability.

## References

- FT5452/FT8719 generic driver support: https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html
- FT5452 wake gesture RFC driver: https://lists.openwall.net/linux-kernel/2026/11/04/1733
- FT wake gesture DT binding RFC: https://lists.openwall.net/linux-kernel/2026/11/04/1732
- POCO F1 panel-specific touchscreen series: https://lists.openwall.net/linux-kernel/2024/10/08/111
- Generic Novatek NT36xxx driver description (explicitly excludes wake gestures): https://lkml.rescloud.iu.edu/2410.1/11379.html

## Current acceptance checklist

- [x] Build #201 `vmlinux + DTB` compilation.
- [x] Confirm NVT driver is built into vmlinux.
- [x] Identify unused NVT gesture command constant and current power-off suspend path.
- [x] Identify upstream FT5452/FT8719 generic match patch.
- [x] Identify FT5452-only wake gesture RFC.
- [ ] Backport FT5452/FT8719 generic driver matches and binding.
- [ ] Implement and compile NVT gesture wake path.
- [ ] Decide and implement FT8719 DT2W through proven vendor path or verified firmware protocol.
- [ ] Implement DT2S userspace/display integration.
- [ ] Confirm actual physical panel and touch controller.
- [ ] Validate DTB and driver probe on hardware.
- [ ] Verify wake/sleep, battery drain and suspend/resume on hardware.

**No DT2W/DT2S functionality is claimed at this checkpoint.**


## Exact Linux 4.9.337 vendor wake-gesture flow inspected

### Novatek vendor driver

Pinned source: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`, `drivers/input/touchscreen/nt36xxx/nt36xxx.c`.

- Gesture IDs include double-click ID 15; the vendor mapping reports it as `KEY_WAKEUP`.
- While the display is powered down, the vendor driver writes host command `0x13` to enter wake-gesture mode and calls `enable_irq_wake()`; it does not take the generic target driver's current deep-sleep/reset path.
- The IRQ worker checks the `bTouchIsAwake == 0` state, reads the touch packet, routes the packet ID to `nvt_ts_wakeup_gesture_report()`, re-enables the IRQ and exits normal touch parsing.
- The display integration is coupled to `DRM_EARLY_EVENT_BLANK` / `DRM_EVENT_BLANK`; it also calls vendor panel reset-skip hooks around blank/unblank. This is a real dependency, not just a gesture bit.
- On resume it coordinates with display reset/DSI command ordering, performs a bootloader reset and waits for firmware recalibration. The target generic driver has a different PM/IRQ implementation and cannot safely receive only the 0x13 write.

### FocalTech vendor driver

Pinned source: same Aozora v10 donor, `drivers/input/touchscreen/focaltech_touch/focaltech_gesture.c`.

- The vendor gesture parser recognizes double-click ID `0x24` and reports a gesture key; the driver also supports swipe and letter gestures.
- Gesture enable state is exposed through vendor sysfs and is coordinated with touch suspend/resume and the Xiaomi DRM blank notifier.
- Its gesture implementation depends on the matching FT8719 firmware/protocol and vendor FTS core/I2C driver. It is not interchangeable with the generic EDT driver.
- The generic EDT 2026 RFC's gesture input path currently marks FT5452 only as wake-gesture capable; no FT8719 equivalent was found in that RFC.

### Port decision

A robust DT2W port must preserve the vendor panel/DRM ordering while replacing the unavailable notifier with a lifecycle-safe target 5.10 panel notification path. It must also balance IRQ wake enable/disable, ensure regulator/pinctrl retention, release active touch slots, handle gesture packets separately from normal touch reports, and recover the controller on unblank. Until that bridge exists, DT2W stays disabled for both vendor drivers in the 5.10 production DTB.

DT2S is still treated as a separate Android input/display policy: the driver can expose an on-screen double-tap event, but the Android policy must consume it and request display blanking. Do not make the controller driver directly disable DSI rails or reset the panel.

**Additional source finding:** the exact vendor NVT path proves the protocol exists in the donor firmware/driver, but does not prove the currently selected Arrosos13 panel/controller firmware has that exact behavior. Validate PID, firmware version and actual panel FDT before port acceptance.


## Build #205 result — optional FT5452/FT8719 generic match compile

- Build #204 failed before compile because the DT binding patch's unified-diff hunk count was corrupt. The YAML hunk was corrected to `@@ -40,5 +40,7 @@`.
- Build #205 [run 49711439953](https://github.com/synarwars/SynThink-5.10/actions/runs/49711439953) completed **SUCCESS**. Its log shows `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`, compilation of `drivers/input/touchscreen/edt-ft5x06.o`, and compilation of `nt36xxx.o`.
- The patch adds generic EDT match data for `focaltech,ft5452` and `focaltech,ft8719` and matching binding entries. This proves the patched generic driver object compiles in the current pinned Linux 5.10.3 build.
- The patch does not add a `focaltech,focal` alias, enable a FocalTech DTS node, or port the full Xiaomi vendor FT8719 driver. It does not establish firmware compatibility, hardware probe, IRQ/reset/regulator behavior, panel notifier behavior or wake gestures.
- Keep NVT and FTS panel paths mutually exclusive until the actual POCO F1 panel/touch controller is identified. FT5452 is an optional generic match target, not evidence that this is a POCO F1 panel.
- **DT2W remains NOT IMPLEMENTED/NOT TESTED** for both the current generic NVT path and the FT8719 path. The NVT 0x13 wake command constant is unused by the target generic driver; the vendor wake path needs packet parsing, IRQ-wake and display/PM sequencing.
- **DT2S remains NOT IMPLEMENTED/NOT TESTED** in kernel. It requires Android input/display policy and safe panel blanking integration.


## Build #205 update — 2026-12-16

Build #205 artifact `16960217286` compiles both generic drivers (`CONFIG_TOUCHSCREEN_NT36XXX=y`, `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`), but the generated DTB contains only `novatek,nt36525`; it has no active FocalTech node. The FTS match patch only adds generic EDT IDs and does not implement a gesture parser or map the ROM's `focaltech,focal` compatible.

Target NVT still enters sleep mode and asserts reset during suspend; its wake-gesture command constant remains unused. The target generic NVT supply contract is optional `vdd/vio`, whereas the exact vendor NVT node describes `vddio/LAB/IBB`. Generic EDT uses one `vcc` supply and optional wake GPIO; it does not provide the vendor FT8719 gesture implementation.

Therefore both DT2W paths remain NOT IMPLEMENTED in the target. DT2S remains an Android input/display policy action. See `docs/TOUCHSCREEN_STAGE_I_FTS_NVT_AUDIT.md` for source blobs and exact blockers.


## Corrected implementation priority — 2026-12-16

User-defined priority is NVT 100% (mandatory baseline), FT8719 60% (first FTS alternative), FT5452 40% (second FTS alternative). These are implementation priority weights, not measured installed-device percentages.

NVT must be closed first. The target generic driver's OF table accepts `novatek,nt36525`, while the ROM vendor FDT uses `novatek,NVT-ts`; the target DTS also uses `reset-gpio` while the generic driver requests `reset-gpios`. Vendor power rails differ from the generic driver's `vdd/vio` supply names. Therefore the NVT gesture implementation must not be attempted as a one-line compatible or sleep-command change. First reconcile DT, rails, reset, chip ID and probe path; then port the vendor gesture packet parser and IRQ/display lifecycle.

FT8719 is the first FTS target. FT5452 follows as a separate optional target. The Aozora 4.9.337 donor selects FT8719 and FT5452 firmware-upgrade objects; the inspected 5.4.302 donor instead selects FT3518 upgrade code despite an FT8719 config define. Do not use the 5.4 flash selection as proof of FT8719 support.

The current generic EDT match patch and Build #205 compile are compile-only evidence. They do not implement vendor FTS gestures, vendor multi-rail power sequencing, or the ROM `focaltech,focal` binding. Both DT2W and DT2S remain unimplemented/unverified at runtime.
