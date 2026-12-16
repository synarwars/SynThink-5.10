# Beryllium NVT / FocalTech touch and gesture port status

Updated: 2026-12-16

## Hardware variants and selection

The ArrowOS Beryllium ROM contains alternative touch-controller paths:
- Tianma / Novatek NT36672A (I2C 0x62; NVT firmware/config is vendor-specific).
- EBBG / FocalTech FT8719 (I2C 0x38; up to 10 contacts).
- FT5452 is supported by the generic EDT driver family with 5 contact points, but it is not established as the active Beryllium EBBG controller in the audited ROM. Do not select it in the Beryllium DTS without matching the physical board/ROM FDT and I2C response.

References:
- Beryllium upstream touchscreen support series: https://lists.openwall.net/linux-kernel/2024/10/08/111
- FT5452/FT8719 chip match data: https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html
- FT5452 gesture RFC (2026-11): https://lists.openwall.net/linux-kernel/2026/11/04/1733
- FT5452 gesture DT binding RFC: https://lists.openwall.net/linux-kernel/2026/11/04/1732
- Beryllium vendor FTS gesture implementation reference: https://github.com/PrimoDev23/kernel_xiaomi_whyred/blob/master/drivers/input/touchscreen/focal_ft8719/focaltech_core.c

## What is in the current build path

- NVT NT36672A OF-match correction and Beryllium node compatible are staged.
- NVT wake gesture patch is gated by `wakeup-source` and reports `KEY_WAKEUP`; it is intended for NT36672A firmware only.
- EDT FT5452 and FT8719 compatible/match data is added; FT5452 max contacts is 5 and FT8719 max contacts is 10.
- EDT optional IOVCC sequencing is added for the EBBG path.
- A vendor-register FT8719 suspend wake path is staged and enabled only for FT8719 match data plus `wakeup-source`.
- These paths compile in the recent baseline CI. They have not been tested on a physical panel; no touch-controller runtime success is claimed.

## Important FT5452 double-tap finding

A November 2026 upstream RFC adds a substantially more complete FT5452 gesture design:
- DT child nodes such as `event-tap-double` map gesture IDs to Linux key codes.
- The driver creates a separate gesture input device, allowing Android userspace to receive gestures while the normal touchscreen input device is closed/inhibited.
- Gesture mode is entered on input-device close and during suspend when wake is allowed; the IRQ reports gestures through the separate input device.
- The RFC uses gesture enable/mask/output registers (0xd0/0xd1/0xd3) and handles the FT5452 firmware gesture IDs.

This is a better architectural reference for screen-off double-tap than simply reporting `KEY_WAKEUP` from the touchscreen IRQ. However, it is an RFC against a newer kernel source. It uses APIs/helpers that must be checked against Linux 5.10 (notably input-device locking helpers and newer scoped-lock syntax). It must be adapted, not copied verbatim.

The current local patch set does **not** yet provide FT5452 gesture support. The 5-contact match-data entry alone is not DT2W.

## DT2W and DT2S behavior

- **DT2W:** kernel touch driver must enter a firmware-supported gesture mode, keep the correct IRQ/wake path armed, and report a wake event. Android display/power policy must permit the wake source. Test both full suspend and display-off/doze behavior.
- **DT2S:** double-tap-to-sleep is normally initiated while Android is awake and belongs in the Android input/display policy or a userspace gesture service. A kernel wake gesture implementation alone does not implement DT2S. A separate gesture input device can provide the event contract if the ROM userspace is configured to consume it.
- NVT and FTS gesture protocols are not interchangeable. Keep their registers, firmware assumptions and wake sequencing isolated by chip match data.
- Do not enable both NVT and FTS nodes on one physical panel. Panel, controller, I2C address, IRQ polarity, reset GPIO, pinctrl and regulator rails must be selected as a matched hardware tuple.

## Remaining work

1. Port the FT5452 gesture RFC to the exact Linux 5.10.3 EDT driver API, remove newer-only helpers, and preserve existing input open/close and PM locking semantics.
2. Reconcile FT8719 vendor gesture sequence with the correct Beryllium firmware and validate register read/write behavior, IRQ edge/polarity and suspend current.
3. Audit NVT host command/gesture report parsing against the exact Beryllium firmware revision; validate reset/IRQ/regulator and firmware-loading sequence.
4. Build mutually exclusive Tianma/NVT and EBBG/FTS DTB configurations; keep the correct panel driver/DSI timing in each.
5. Add DT schema and static checks for I2C address, GPIO, interrupt, regulator and wakeup-source contracts.
6. Test single/multitouch, coordinates, gestures, input-device close/open, suspend/resume, ESD recovery, screen off/on and battery drain on actual Beryllium hardware.
7. Implement DT2S in ROM userspace using the appropriate gesture/input event, not as a fake kernel wake feature.

## Status

- [x] NVT/FTS alternatives and upstream Beryllium touchscreen references identified.
- [x] FT5452/FT8719 match data and contact-count distinction confirmed.
- [x] FT5452 upstream gesture RFC located and reviewed.
- [ ] Linux 5.10 FT5452 gesture backport.
- [ ] Verified FT8719 gesture runtime path.
- [ ] Verified NVT gesture runtime path.
- [ ] Panel-specific DTB configurations and schema checks.
- [ ] Android DT2S integration.
- [ ] Physical touch/gesture/suspend-current testing.

No claim of DT2W/DT2S support for every NVT/FTS controller is made until the corresponding hardware and ROM userspace tests pass.


## CI regression gate update — 2026-12-16 23:40 UTC

The static wake-lifecycle audit added in commit `ce4560d2d38e0f3318eb380724d931773ccfcc31` is now wired into the patch validation workflow. Validation run [#107](https://github.com/synarwars/SynThink-5.10/actions/runs/49930830835) passed after applying the pinned Linux 5.10.3 patch series.

This raises confidence that the source retains explicit wake IRQ enable/disable, gesture-mode transitions and wake-event reporting for the patched NVT and EDT/FT8719 paths. It is still a structural source check only: no physical panel, firmware command, IRQ electrical behavior, Android wake policy, suspend-current or battery-drain test has been performed. FT5452 gesture support remains open; the FT5452 compatible/match entry is not a DT2W implementation.
