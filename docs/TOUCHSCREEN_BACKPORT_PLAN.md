# Beryllium FTS / NVT touchscreen backport plan

Last updated: 2026-12-15

## Pinned reference sources

1. POCO F1 Linux 4.9.337 vendor-style source:
   - Repository: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium
   - Branch: v10
   - Exact commit: 49ad7e7fe816d44bc99f6cacd21c142e79e04e66
   - Exact board DTS: arch/arm64/boot/dts/qcom/beryllium-p0.dtsi
   - Exact driver roots: drivers/input/touchscreen/focaltech_touch and drivers/input/touchscreen/nt36xxx
   - Defconfig enables CONFIG_TOUCHSCREEN_FTS=y and CONFIG_TOUCHSCREEN_NT36XXX=y.
2. POCO F1 Linux 5.4.302 reference:
   - Repository: https://github.com/umrsrn1318/akedore-neo
   - Exact commit: 435c610eeec8938f69134a63e7723fdb9c8fe6ed
   - Board DTS: arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi
   - Same exact touch compatibles and panel pairing are present.
3. Target:
   - Repository: https://github.com/pundiramit/linux
   - Exact commit: 8675b51ec28a3feafed4e230dd9f62f11b3d8903
   - Linux 5.10.3 Beryllium source.

## Confirmed hardware / DT contract from the donor trees

- Novatek node: I2C address 0x62, compatible novatek,NVT-ts, interrupt GPIO 31, reset GPIO 32, shared pinctrl groups, vddio + LAB/IBB panel supplies.
- Novatek config array has two hardware variants (vendor 0x46, HW 1 and HW 2) and firmware names:
  - novatek_nt36672_e10_hw01.fw
  - novatek_nt36672_e10_hw02.fw
- FocalTech node: I2C address 0x38, compatible focaltech,focal, same interrupt/reset GPIO 31/32, 10 touch points, coordinates 1080x2246, project e10, lockdown address 0x1FA0, timeout 1000 ms, vddio + LAB/IBB and pinctrl.
- The donor panel set includes Tianma NT36672A and EBBG FT8719 alternatives; donor DTS sets Tianma NT36672A as default panel. The FocalTech FT8719 controller is therefore a panel-variant path, not proof that both controllers are simultaneously populated.
- Both nodes share reset/interrupt GPIOs. Do not enable both unconditionally until actual board/panel variant and probe ordering are verified.

## Driver source inventory

### FocalTech FTS

Aozora v10 source:
- focaltech_core.c / .h
- focaltech_i2c.c
- focaltech_config.h
- focaltech_common.h
- focaltech_esdcheck.c
- focaltech_ex_fun.c
- focaltech_ex_mode.c
- focaltech_flash.c / .h
- focaltech_gesture.c
- focaltech_point_report_check.c
- focaltech_flash/focaltech_upgrade_ft8719.c plus shared flash helpers
- include/firmware/fw_ft8719_e10.i and include/pramboot/FT8719_Pramboot_V0.5_20171221.i

Config sets FTS_CHIP_TYPE=_FT8719, project e10, gesture enabled, auto-upgrade enabled, charger mode enabled, pinctrl and power control enabled. Do not enable every feature blindly: gesture requires display/blank notifier and panel power coordination; auto-upgrade must be checked against the exact firmware; charger hooks need the Android power-supply path.

### Novatek NT36xxx

Aozora v10 source:
- nt36xxx.c / .h
- nt36xxx_fw_update.c
- nt36xxx_mem_map.h
- nt36xxx_ext_proc.c
- nt36xxx_mp_ctrlram.c / .h

The donor matches the ROM compatible novatek,NVT-ts and uses per-hardware-version firmware names from DT. Its header enables wake gestures, proc interfaces and boot firmware update. Firmware-update behavior must not be enabled until the exact NVT firmware file is present and its version/board match is proven.

## Target 5.10 differences and blockers

- Target 5.10.3 already contains generic drivers/input/touchscreen/nt36xxx.c and its chip table includes NT36672A.
- That generic driver only matches novatek,nt36525 in OF today; it uses standard reset-gpios and vdd/vio supplies. Target Beryllium DTS currently has compatible novatek,nt36525 and singular reset-gpio. Main's candidate patch changes compatible to novatek,nt36672a, extends the binding schema and converts reset-gpio to reset-gpios. This is a minimal generic-driver path, not the full Xiaomi vendor NVT driver.
- Target 5.10.3 has no FocalTech vendor driver matching focaltech,focal. Its generic edt-ft5x06 driver is not the same controller implementation.
- Target source has no Xiaomi INPUT_XIAOMI_DRM_NOTIFIER, drm/drm_notifier.h, drm_register_client(), drm_panel_notifier_register() or dsi_panel_doubleclick_enable() integration. The donor FTS/NVT drivers depend on vendor blank/suspend notifications and DT2W panel-power hooks. Copying the drivers without a real 5.10 display-notifier bridge is not acceptable.
- The 5.4 donor's xiaomi_drm_notifier shim uses drm_panel_notifier_register; the pinned 5.10.3 target has no such API. This shim cannot be copied verbatim.
- The donor NVT driver requests novatek_nt36672_e10.fw for boot update and also names HW-specific firmware files in DT (novatek_nt36672_e10_hw01.fw / hw02.fw). The Arrosos13 fstab mounts the modem partition read-only at /vendor/firmware_mnt as vfat. The inspected vendor /firmware listing and mountpoint inventory do not show touch firmware. Both supplied firmware ZIPs contain modem.img FAT16 images; their recursive file-name inventories do not contain novatek_nt36672_e10.fw, hw01/hw02 variants, or an obvious touch firmware payload. The ROM source ZIP itself does not include a modem image. Therefore NVT firmware-update availability on the user's installed device remains unknown; do not enable boot-time update until the exact blob is verified.
- FTS firmware arrays and FT8719 pramboot are present in the donor source tree.

## Safe integration sequence

1. Identify actual LCD and touch controller on the physical phone (board revision, panel ID, I2C chip ID). Keep the Tianma/NT36672A and EBBG/FT8719 paths separate.
2. Keep the current minimal generic NT36xxx candidate patch isolated. Verify reset-gpios, supplies, interrupt polarity and actual NT36672A chip ID; do not enable vendor firmware update without the blob.
3. Port FocalTech FT8719 as an optional driver in a separate patch series. First compile/probe with gesture and auto-upgrade disabled; use the embedded firmware only after checksum/version validation.
4. Adapt display blank/suspend notifications to the target 5.10 DRM/MSM DPU panel stack. Do not add a notifier that never emits events or a no-op that pretends DT2W works.
5. Add the EBBG FT8719 DSI panel only if the actual hardware variant requires it and after display/DSI dependencies are closed.
6. Verify both drivers' GPIO ownership and probe-failure cleanup; avoid simultaneous binding to the shared GPIO 31/32 pair.
7. Compile, inspect generated DTB, then test I2C probe, firmware version, multi-touch, gesture, suspend/resume, charger noise and long-run IRQ behavior on device.

## Current status

- [x] Exact Beryllium 4.9.337 donor commit pinned.
- [x] FTS and NVT driver roots and config options identified.
- [x] Exact ROM-compatible strings and shared GPIO contract identified.
- [x] Target 5.10 generic NVT driver and reset-gpios requirement identified.
- [x] Display notifier API gap identified.
- [x] FTS firmware files found in donor source.
- [ ] Actual physical LCD/touch controller ID confirmed.
- [ ] NVT firmware availability/version verified on actual device.
- [ ] FTS vendor driver backported and built against 5.10.
- [ ] Display blank notifier / DT2W integration implemented and tested.
- [ ] EBBG FT8719 display panel compatibility resolved if required.
- [ ] Touchscreen probe, touch, gesture, charging and suspend/resume tested on hardware.

**Decision:** the donor sources are now identified exactly, but no FTS vendor driver has been copied into the 5.10 source. NVT minimal generic-driver candidate is isolated and still needs build/DTB validation. Touchscreen runtime is not claimed.


## Firmware partition evidence — 2026-12-15

- Arrosos13 vendor fstab maps /dev/block/bootdevice/by-name/modem to /vendor/firmware_mnt as read-only vfat.
- The ROM source ZIP does not contain a modem partition image.
- The two supplied firmware ZIPs were inspected; each contains a modem.img FAT16 image. The file-name inventory of both modem images does not show the NVT driver firmware names novatek_nt36672_e10.fw, novatek_nt36672_e10_hw01.fw or novatek_nt36672_e10_hw02.fw.
- The NVT driver may still operate with firmware already present in the touch controller, but boot-time firmware update is not proven safe or possible. The actual device's modem/firmware_mnt contents must be inspected before enabling that path.


## Display notifier dependency audit

The Xiaomi legacy DRM notifier bridge is separately audited in [DRM_PANEL_NOTIFIER_BACKPORT_AUDIT.md](DRM_PANEL_NOTIFIER_BACKPORT_AUDIT.md). The 5.4 donor shim depends on drm_panel_notifier_register and a qcom,mdss-dsi-panel-name node property; both assumptions differ from the pinned 5.10.3 target. The target DRM panel core has lifecycle wrappers but no notifier chain. A generic panel notifier and legacy bridge must be implemented against the target core before the FTS/NVT blank-state callbacks can be enabled. DT2W remains disabled until an actual panel doze/power-retention hook exists; a weak no-op is not acceptable.


## Linux 5.4 donor re-audit — 2026-12-16

Pinned donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed`.

### Confirmed source facts

- Donor contains `drivers/input/touchscreen/focaltech_touch/` with FocalTech core, I2C, gesture, ESD, flash and point-report components.
- Its Kconfig option is `CONFIG_TOUCHSCREEN_FTS`; Makefile builds `focaltech_fts.o` and selects `focaltech_flash/focaltech_upgrade_ft3518.o`.
- `focaltech_config.h` defines FT8719, but the selected upgrade object is FT3518-family. Therefore the presence of the FT8719 define or firmware blob alone does not prove the built driver is configured for FT8719.
- The donor tree separately contains `drivers/input/touchscreen/xiaomi/focaltech_touch_mi/include/firmware/fw_ft8719_e10.i` and an FT8719 pramboot file. These must be traced to the exact consumer/configuration before enabling any firmware flashing.
- The donor driver's I2C OF table matches `focaltech,fts_ts`, not the ROM log's previously inventoried `focaltech,focal` string. This is a real binding mismatch that must be resolved by checking the exact selected ROM FDT and driver probe logic; do not change the ROM-compatible string speculatively.
- The donor's FTS driver registers its I2C and SPI drivers at late init. The log line `fts_ts_init: Enter/Exit(2588)` from the user's device is not enough to establish successful I2C client binding or input registration. The return value must be traced in the exact running kernel source/build, and the later I2C probe/input/IRQ lines must be checked separately.
- The 5.4 Beryllium P0 DTS includes both Tianma NT36672A and EBBG FT8719 panel alternatives and selects Tianma as default in that file. The existence of the FTS driver and alternate panel is not proof that the physical device has FT8719.

### Safer 5.10 integration decision

1. Preserve the currently evidenced NVT path; its boot log reports NVT PID 5907, input device registration and successful IRQ request.
2. Keep FTS disabled / unbound in the production DTB until physical touch-controller and panel identity are confirmed.
3. Port the 5.4 FTS source only as an isolated optional patch series. First resolve the OF-compatible mismatch, actual chip ID, bus address, reset/IRQ GPIO, regulator and pinctrl contract.
4. Disable auto-upgrade, gesture, trusted-touch and panel-notifier-dependent features for the first compile/probe stage. Do not flash embedded firmware automatically.
5. Adapt suspend/resume and DRM panel blank handling to the target 5.10 panel lifecycle only after the basic I2C probe and input path are stable.
6. Verify no conflict with NVT over shared GPIO 31/32 and the alternative panel selection. Never bind both touch drivers to the same physical controller.
7. Gate acceptance on: driver compiles, selected DT node matches, probe returns success, input device appears, IRQ increments, evdev reports touch events, and suspend/resume works on physical hardware.

### Evidence status

- [x] 5.4 FTS source directory, Kconfig and Kbuild inspected.
- [x] 5.4 FT8719 firmware/pramboot paths found.
- [x] Driver OF compatible inspected: `focaltech,fts_ts`.
- [x] ROM FTS compatible from prior ROM FDT audit recorded as `focaltech,focal`; mismatch remains unresolved.
- [x] NVT-only nature of supplied boot logs clarified.
- [ ] Actual physical FTS chip and panel ID confirmed.
- [ ] FTS probe error 2588 mapped to exact running source revision.
- [ ] FTS 5.4 driver API compatibility with target 5.10 assessed by compile.
- [ ] FTS input/IRQ/touch event and suspend/resume tested on device.

**Status: NVT path evidence is positive at boot-log level. FTS remains an optional, unverified hardware path and is intentionally not enabled in the safe baseline. No FTS driver or DTB change is made by this audit.**


## Runtime log clarification and conservative decision — 2026-12-16

The user clarified that the previously supplied boot log is NVT-only. It contains no FTS audit messages because the FTS path is not touchable from boot and no FTS log was captured. Keep evidence categories separate:

- NVT: attribute observations only to the exact NVT messages present in that log.
- FTS: no FTS probe/runtime log was captured. The user's report that FTS cannot be pressed from boot is an observed symptom, not proof from an FTS log that probe failed or that the driver is absent.
- Hardware/source: FTS remains an independent investigation against the 5.4 donor, 4.9 vendor DTS/driver, selected ROM FDT and actual physical panel/controller. Do not infer FTS failure from an NVT-only log.

### Role of the Linux 5.4 source

The Beryllium Linux 5.4.302 tree (umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed) is a device-specific reference donor for reviewing driver implementations and API adaptations. The target remains Linux 5.10.3; the installed ROM compatibility baseline remains Linux 4.9.337. The 5.4 code must be dependency-audited and adapted to target 5.10 APIs rather than copied wholesale. The 4.9.337 Aozora tree remains valuable for ROM/vendor DT and exact hardware contract.

### Conservative next steps

1. Keep touchscreen code unchanged while panel/controller identity is unresolved; do not bind NVT and FTS simultaneously based only on alternative FDT entries.
2. Preserve the current NVT path as a candidate only; confirm controller ID, compatible, GPIO polarity/naming and supply mapping before accepting DT changes.
3. Audit FTS independently from the 5.4 implementation and 4.9 vendor source, including FT8719 panel pairing and notifier/power dependencies. No FTS enablement or firmware update until those checks close.
4. Continue boot-critical framework work in isolated, reversible patches. For QMP/AOP, finish client/IRQ/shared-memory ownership inventory before adding a controller or DTS node.
5. Build and inspect vmlinux/DTBs after each dependency-closed patch. Runtime success requires device logs and physical touch/suspend-resume tests.

Current evidence status: NVT-only runtime log supplied; FTS runtime log absent; FTS unpressable-from-boot is user observation; physical panel/controller identity remains unconfirmed.


## Upstream generic FocalTech FT5452 / FT8719 support cross-check — 2026-12-16

A separate upstream Linux patch series adds OF match data for `focaltech,ft5452` and `focaltech,ft8719` to the generic `edt-ft5x06` driver. Its stated hardware references identify FT8719 in the POCO F1 EBBG variant; FT5452 is referenced on Shift6mq, not as a Beryllium population. The matching upstream driver has variant-specific data structures for both IDs.

This creates two distinct possible integration paths and they must not be conflated:

1. **Generic upstream path:** backport the FT5452/FT8719 match-data additions to the target 5.10 `edt-ft5x06.c` plus matching DT binding schema. This may be substantially smaller than the Xiaomi vendor FTS driver, but still requires review of the exact 5.10 probe, report format, reset/power sequencing, IRQ, firmware requirements and panel suspend/resume behavior.
2. **Legacy Xiaomi vendor path:** donor FTS driver with vendor-specific `focaltech,focal` / `focaltech,fts_ts` compatible variants, Xiaomi notifier hooks, EBBG panel sequencing and firmware/pramboot. This is not interchangeable with the generic driver's `focaltech,ft8719` compatible.

### Hardware-specific conclusion

- FT8719 is a documented POCO F1 **EBBG** variant. It is a plausible target if the physical device/selected ROM FDT actually uses the EBBG panel.
- FT5452 has upstream generic driver support but is not established by the inspected Beryllium donor DTS or upstream POCO F1 EBBG DTS as a POCO F1 controller. Do not enable it as a Beryllium default or claim the phone supports it without chip-ID evidence.
- Tianma NT36672A + Novatek and EBBG + FT8719 are alternative panel/controller combinations in the inspected Beryllium sources. Preserve the shared I2C/pinctrl/GPIO resource contract and avoid enabling both touch clients against the same physical resources.
- The ROM vendor compatible `focaltech,focal`, the 5.4 donor compatible `focaltech,fts_ts`, and upstream generic compatible `focaltech,ft8719` are different strings. No compatibility alias is approved without tracing the exact driver's OF match and panel-specific initialization.

### References

- Upstream patch series: https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html
- Upstream generic driver match table: https://android.googlesource.com/kernel/common/+/9c39d5ab450f7181775957000f4aff33bfef9f7b/drivers/input/touchscreen/edt-ft5x06.c
- Upstream POCO F1 EBBG DTS: https://linux.googlesource.com/linux/kernel/git/torvalds/linux/+/refs/heads/master/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts

### Validation still required

- [ ] Read actual touch IC ID and LCD panel vendor/revision from the physical device or known-good stock DTB/log.
- [ ] Compare FT8719 generic driver code against the pinned Linux 5.10.3 API and DT binding; backport only if the exact protocol is supported.
- [ ] Decide generic upstream FT8719 versus Xiaomi vendor FTS path; do not merge both without a demonstrated need.
- [ ] Treat FT5452 as unsupported for Beryllium until physical evidence confirms it.
- [ ] Build the isolated driver and generated DTB, then verify probe, input events, IRQ, multi-touch, suspend/resume and wake behavior on hardware.

**Status: upstream source support identified; no FT5452/FT8719 code or DTS change has yet been applied to SynThink-5.10.**


## Build #201 result and DT2W/DT2S requirement — 2026-12-16

Build #201 (run 49708318244) now passes `vmlinux + DTB` compilation. Its exact config and DTB were inspected from the uploaded artifact. Current config has `CONFIG_TOUCHSCREEN_NT36XXX=y`, but `CONFIG_TOUCHSCREEN_EDT_FT5X06` is disabled; generated DTB has `novatek,nt36525` and no FocalTech node. The target generic NVT driver has an enum value `NT36XXX_CMD_ENTER_WKUP_GESTURE=0x13`, but it is not used. Suspend currently disables IRQ, sends sleep command 0x11 and asserts reset. Thus current NVT DT2W is not implemented.

### Upstream FocalTech update

- The 2024 upstream patch adds `focaltech,ft5452` (5 touch points) and `focaltech,ft8719` (10 touch points) to generic `edt-ft5x06`. The author identifies FT8719 on POCO F1 EBBG and FT5452 on Shift6mq. References: https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html
- A separate 2026-11 RFC adds wake-gesture event support for the generic driver, but the code marks only FT5452 as gesture-capable. It uses firmware gesture registers and a separate input device; it is not evidence of FT8719 wake support. References: https://lists.openwall.net/linux-kernel/2026/11/04/1733 and https://lists.openwall.net/linux-kernel/2026/11/04/1732
- Do not claim that both FT5452 and FT8719 support DT2W from the generic patch. FT8719 requires a separately audited vendor gesture implementation or verified firmware support and driver path.

### NVT wake and double-tap behavior

- Target generic NT36xxx currently has no wake gesture reporting path despite the unused command constant 0x13. Its current suspend path powers down/reset the controller and disables IRQ. A correct implementation must understand the NVT gesture packet format, enable gesture firmware mode, keep/arm the IRQ as a wake source, read and validate gesture packets, report a wake key, and restore normal mode safely on resume.
- The 4.9 vendor NVT driver is a reference for the exact POCO F1 protocol, but its display notifier and firmware handling cannot be copied blindly. First map its gesture register/packet flow and confirm the actual firmware revision/variant.

### DT2W versus DT2S

- DT2W means a touch controller detects a gesture while the display is off and generates a wake event; this needs controller firmware support, IRQ wake, suspend/resume handling and userspace wake-key policy.
- DT2S (double-tap-to-sleep) is generally handled by the display/UI gesture policy to blank the screen. A touchscreen driver can report gestures while the screen is on, but should not independently manipulate DSI power. It needs Android/userspace integration and panel lifecycle coordination.
- Do not use `wakeup-source;` as proof of double-tap support. It only declares wake capability to the PM framework.

### Acceptance gate

- [ ] Backport FT5452 and FT8719 generic match data as a separate optional patch; validate DT schema and compile.
- [ ] Decide whether FT8719 uses generic driver or the Xiaomi vendor FTS path; do not mix bindings/firmware.
- [ ] Port NVT gesture mode only after exact protocol and firmware are confirmed; add a separate gesture input path and PM wake handling.
- [ ] FT8719 DT2W requires independent evidence; do not inherit FT5452 RFC behavior.
- [ ] DT2S integration must be defined with Android userspace/display stack, not faked in the kernel touch driver.
- [ ] Keep both touch paths out of active DTB until the physical panel/controller variant is confirmed.
- [ ] Test wake IRQ, double tap, false wakes, battery drain, suspend/resume and normal multitouch on physical hardware.

**Status: Build #201 PASS; NVT DT2W NOT IMPLEMENTED; FT5452/FT8719 IDs NOT YET BACKPORTED; FT8719 DT2W NOT PROVEN; DT2S userspace/display integration NOT IMPLEMENTED.**


## Build #205 result and next port boundary — 2026-12-16

Build #205 artifact `16960217286` verifies that generic NVT and EDT objects compile. The FTS patch `patches/touchscreen/0001-edt-ft5452-ft8719-match.patch` adds only compatible/I2C ID match entries and 5/10 point data; it is not the Xiaomi vendor FTS driver. The generated DTB has NVT `novatek,nt36525` only and no FTS node.

The exact vendor NVT ROM compatible `novatek,NVT-ts` is not in the target generic NVT OF table. The exact FTS ROM compatible `focaltech,focal` is not in the generic EDT OF table. The generic target supply models also differ from the vendor Beryllium rail contract (NVT vddio/LAB/IBB; FTS vddio/avdd/LAB/IBB). Do not add a FTS node or mark either vendor binding supported until the correct driver, power rails, reset/IRQ ownership and panel variant are reconciled.

Full details and current acceptance status: `docs/TOUCHSCREEN_STAGE_I_FTS_NVT_AUDIT.md`.


## Updated implementation priority — user clarification, 2026-12-16

The user-defined engineering priority is:

| Path | Priority weight | Meaning |
|---|---:|---|
| Novatek NVT | 100% | Mandatory baseline; close first |
| FocalTech FT8719 | 60% | First FTS alternative to close |
| FocalTech FT5452 | 40% | Secondary FTS alternative to close |

These are implementation priorities, not measured device-population percentages. NVT is not to be downgraded to a 40% path. FT8719 and FT5452 are independent FTS controller targets; each requires its own verified compatible, controller data, power sequence, firmware/protocol and test evidence.

### New source-level findings

- The exact Aozora 4.9.337 donor's nested `focaltech_flash/Makefile` builds both `focaltech_upgrade_ft8719.o` and `focaltech_upgrade_ft5452.o`. Its `focaltech_config.h` selects `_FT8719`, enables gesture and charger features, and enables automatic firmware upgrade. These options must be split into safe per-controller configurations; automatic upgrade and gesture must remain disabled until firmware and panel lifecycle are validated.
- The Akedore-neo 5.4.302 donor's composite Makefile selects `focaltech_upgrade_ft3518.o`, while the inspected config defines FT8719. This is not a trustworthy FT8719 firmware-upgrade donor as-is. Do not port its flash object selection blindly.
- The target build script applies `0001-edt-ft5452-ft8719-match.patch` and enables `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`. Build #205 compiled `edt-ft5x06.o`, but this generic EDT path does not provide the Xiaomi vendor `focaltech,focal` binding, FT8719 vendor gesture implementation, multi-rail vendor power sequencing or firmware upgrade path.
- The exact ROM/vendor NVT compatible is `novatek,NVT-ts`; the target generic driver's OF table currently matches only `novatek,nt36525`. Its I2C ID table contains `NVT-ts`, but OF matching does not fall back to the I2C ID when a DT node is present and unmatched.
- The target generic NVT driver obtains reset through `reset-gpios`, while the target board DTS currently spells the property `reset-gpio`. The target generic driver also requests `vdd` and `vio`; the 4.9 vendor NVT node uses a different vendor rail contract including `vddio`, LAB and IBB. These differences mean that a compatible-string-only edit is not a complete NVT port.
- The 4.9 vendor NVT source matches `novatek,NVT-ts` and contains the device-specific blank/gesture flow. Its display notifier and panel reset-skip dependencies still need a target-5.10 lifecycle adapter.

### Immediate sequence

1. Close the NVT baseline first: reconcile the exact Arrosos13-selected NVT FDT, I2C address, chip ID, interrupt trigger, reset polarity and regulator/panel rails with the target 5.10 implementation. Do not add a string alias alone and call it complete.
2. Preserve the current generic NVT build as a compile baseline while auditing the vendor 4.9 NVT implementation and its target-5.10 dependencies.
3. Build the FTS alternatives separately: FT8719 first, FT5452 second. Do not bind both FTS drivers or either FTS driver alongside NVT to the same physical controller.
4. For FT8719/FT5452, use the Aozora 4.9.337 flash object map as the primary device-specific firmware reference; cross-check the 5.4 donor only for API patterns, not as the firmware-selection authority.
5. Keep auto-upgrade, gesture, trusted-touch and panel-notifier-dependent features off until their complete paths are ported and validated.
6. DT2W requires controller-specific gesture packets, IRQ wake, retained power and panel blank/unblank ordering. DT2S remains Android input/display policy work.

No NVT compatible, regulator, GPIO, FTS DT node, firmware update or gesture code has been changed by this audit. Source compilation is not a runtime pass.
