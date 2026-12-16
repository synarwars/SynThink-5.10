# Touchscreen priority and next implementation gates

Date: 2026-12-16
Target: POCO F1 / Beryllium, Linux 5.10.3 kernel with Android ROM Linux 4.9 vendor baseline.

## User-defined priority

| Controller path | Priority | Order |
|---|---:|---:|
| Novatek NVT | 100% | Mandatory baseline; close first |
| FocalTech FT8719 | 60% | First FTS alternative |
| FocalTech FT5452 | 40% | Second FTS alternative |

The percentages are engineering priority weights, not measured population shares.

## Verified gaps

### NVT baseline

- The ROM/vendor FDT compatible is `novatek,NVT-ts`; target generic NT36xxx OF matching accepts only `novatek,nt36525`.
- The target generic driver requests `reset-gpios`; current target board DTS spells the property `reset-gpio`.
- The generic target driver requests `vdd` and `vio`; the vendor NVT path describes a different rail/panel sequence including `vddio`, LAB and IBB.
- The 4.9 vendor NVT driver matches `novatek,NVT-ts`, but depends on Xiaomi DRM blank notifications and panel reset-skip integration for its gesture path.
- The target generic NVT driver enters sleep and asserts reset in suspend; it does not currently parse wake-gesture packets or arm IRQ wake.

### FT8719 / FT5452

- Aozora 4.9.337's FTS flash Makefile builds both `focaltech_upgrade_ft8719.o` and `focaltech_upgrade_ft5452.o`; its config selects FT8719.
- Akedore-neo 5.4.302's composite Makefile selects `focaltech_upgrade_ft3518.o` despite the inspected FT8719 config define. Do not trust that flash selection for FT8719.
- The current target build applies generic EDT FT5452/FT8719 match data and Build #205 compiled `edt-ft5x06.o`. This is not the Xiaomi vendor FTS driver, does not match ROM `focaltech,focal`, and does not prove vendor rails, firmware, gesture or runtime behavior.
- The Aozora vendor FTS driver has auto-upgrade, gesture, charger and panel-notifier features enabled in its config. These must be independently gated during a 5.10 port; do not enable all features by copying the config.

## Implementation order

1. NVT: compare exact ROM-selected FDT and target 5.10 node; close compatible, I2C address, chip ID, interrupt, reset polarity, regulators, pinctrl and panel rails. Choose either a fully adapted generic driver or a reviewed vendor NVT port; do not add a compatible alias alone.
2. NVT: compile and inspect generated DTB; validate probe, input registration, IRQ, firmware/PID and suspend/resume. Implement DT2W only after gesture packet parsing, IRQ wake and panel blank/unblank sequencing are complete.
3. FT8719: port as an independent optional path using Aozora 4.9.337 as device-specific firmware reference. Resolve the `focaltech,focal` vs upstream `focaltech,ft8719` binding from the actual ROM FDT and chip ID. Disable automatic flashing initially.
4. FT5452: add a separate chip data/firmware path only after exact hardware evidence. Do not infer POCO F1 FT5452 from the upstream generic driver match or another device's use.
5. Keep NVT, FT8719 and FT5452 selections mutually exclusive per physical panel. Do not bind both FTS alternatives or FTS plus NVT to one controller.
6. DT2S is an Android input/display policy path, separate from controller DT2W. Validate the ROM consumes the selected input event before advertising it.

## Acceptance evidence required

- [ ] Exact stock ROM FDT and physical panel/touch IC ID.
- [ ] NVT compatible, reset, interrupt, regulator and panel power contract reconciled.
- [ ] NVT target driver compile and generated DTB validation.
- [ ] NVT probe/input/IRQ/touch/suspend/resume logs on device.
- [ ] NVT DT2W gesture parser, IRQ wake and display sequencing tested.
- [ ] FT8719 driver Kconfig/Kbuild and 5.10 API port compiled independently.
- [ ] FT8719 firmware version/checksum and no-auto-flash first-probe test.
- [ ] FT8719 probe/input/IRQ/touch/gesture/suspend tests on device.
- [ ] FT5452 exact device/firmware identity and independent compile/probe tests.
- [ ] DT2S Android policy/input event integration verified.

## Safety boundary

No production DTS node, regulator mapping, automatic firmware update or gesture path is enabled by this audit. Build #205 is compile-only evidence. Physical probe, touch and suspend/resume remain unverified. Image.gz remains deferred.
