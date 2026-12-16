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
