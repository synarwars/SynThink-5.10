# Akedore-neo / Akedore-next touch and display reference
Updated: 2026-12-15

## Project requirement

The 5.10 kernel must support both POCO F1 touchscreen/panel combinations, not choose only one:
- Tianma NT36672A with Novatek NT36XXX/NVT.
- EBBG FHD with FocalTech FT8719.

The ArrowOS ROM DTBs expose both touch I2C nodes (`novatek,NVT-ts` at 0x62 and `focaltech,focal` at 0x38). The current 5.10 DTS selecting only Tianma NT36672A is not a complete panel matrix.

## Akedore-next is a direct 5.10 reference

Repository: https://github.com/umrsrn1318/akedore-next/tree/akedore-next

Its top-level Makefile identifies Linux 5.10.245. Its Beryllium defconfig enables:
- `CONFIG_TOUCHSCREEN_NT36XXX_MI=y`
- `CONFIG_TOUCHSCREEN_FTS_MI=y`
- `CONFIG_TOUCHSCREEN_FTS_MI_DIRECTORY="focaltech_touch"`

### Novatek driver

Reference:
- `drivers/input/touchscreen/xiaomi/nt36xxx_mi/nt36xxx.c`
- Blob SHA: `29147eb7ad3ad734e3a32950af8d6da6a939b361`

It matches the ROM compatible `novatek,NVT-ts`, reads `novatek,reset-gpio` and `novatek,irq-gpio`, reads regulator names `novatek,vddio-reg-name`, `novatek,lab-reg-name`, `novatek,ibb-reg-name`, and uses the same I2C address 0x62. This is a better direct port source than the current target's in-tree `novatek,nt36525` driver.

### FocalTech FT8719 driver

Reference:
- `drivers/input/touchscreen/xiaomi/focaltech_touch_mi/focaltech_core.c`
- Blob SHA: `a62486a0e171ac27bfd54a0cc71e85ca977c89d0`
- `drivers/input/touchscreen/xiaomi/focaltech_touch_mi/focaltech_config.h`
- Blob SHA: `603049f8128098d0ac549aa85a778e0522974472`

The config sets `FTS_CHIP_TYPE = _FT8719`. The driver matches `focaltech,focal` and uses the vendor FocalTech protocol, not the generic EDT FT5x06 driver. It reads the FTS reset/IRQ and panel properties and has a separate FT8719 firmware-upgrade path.

The FTS reference enables custom power control and requests `vddio`, `avdd`, `lab`, and `ibb`. The ArrowOS FocalTech node exposes `vddio-supply`, `lab-supply`, and `ibb-supply`, but no `avdd-supply`. Port `avdd` as optional only after checking the panel power design; do not invent an AVDD phandle.

## Display panel references

Akedore-next includes these legacy Beryllium panel descriptions:
- EBBG FT8719 video: `arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-ebbg-fhd-ft8719-video.dtsi`, SHA `2b39daaac42c31fddb9cd5b5a94a3b25728cd32e`.
- Tianma NT36672A video: `arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-tianma-fhd-nt36672a-video.dtsi`, SHA `b3c90e6bcb6b2d44b70a1f43d9289d4871a36ca9`.
- GVO RM69299 command: `arch/arm64/boot/dts/xiaomi/common/display/dsi-panel-gvo-fhd-rm69299-cmd.dtsi`, SHA `26017652999357d22cf7c2232a058300fa7820de`.
- Shared power definitions and panel includes: `arch/arm64/boot/dts/xiaomi/common/xiaomi-common-sde-display.dtsi`, SHA `7813e99d4c1a837fc4524d9100c6b8a61f0cf667`.

These are Qualcomm MDSS DSI descriptions, while the target 5.10 branch uses a different DRM panel path. Translate the command sequences, timings, reset and supply behavior into compatible 5.10 DRM panel drivers; do not copy the legacy MDSS nodes as if they were native DRM bindings.

## Port blockers in the current 5.10 target

The Akedore-next drivers are 5.10-based but still depend on Xiaomi vendor display APIs:
- `<drm/drm_notifier.h>` and `drm_register_client()`
- `dsi_get_display_name()`
- `dsi_panel_doubleclick_enable()`
- the Novatek header still includes `<linux/earlysuspend.h>`.

The current `pundiramit/linux:beryllium-android-5.10` target does not expose those exact headers/functions. A direct directory copy is therefore not safe. Port the I2C, IRQ, firmware, regulator and gesture behavior while replacing display notification/early-suspend hooks with the target's standard DRM and `dev_pm_ops` interfaces.

## Recommended integration order

1. Add both vendor touchscreen driver directories under separate Kconfig symbols (`TOUCHSCREEN_NT36XXX_MI` and `TOUCHSCREEN_FTS_MI`).
2. Adapt DRM notifier and early-suspend hooks; keep standard device PM callbacks.
3. Match the exact ROM DTB supply/GPIO properties and make the missing FTS AVDD rail optional only if electrically correct.
4. Integrate the FT8719 firmware/pramboot assets and verify licensing/hash provenance.
5. Add both panel command sequences to the 5.10 DRM panel path and select by panel ID/revision; do not hard-code only Tianma.
6. Build and run probe/IRQ/gesture/suspend-resume tests for both panel variants on hardware.

Source references:
- Akedore-neo: https://github.com/umrsrn1318/akedore-neo/tree/akedore-neo
- Akedore-next: https://github.com/umrsrn1318/akedore-next/tree/akedore-next

## 2026-12-16 verification clarification

The successful Build #306 only proves that the current generic upstream `nt36xxx` and `edt-ft5x06` objects compile as built-in drivers. It does **not** prove that the vendor ROM's two touchscreen protocols or both panel assemblies are supported.

- The selected Beryllium target DTS currently binds the Tianma path to `novatek,nt36672a`. The current generic NT36XXX driver does not match the ROM's vendor `novatek,NVT-ts` compatible and does not yet consume the vendor reset/IRQ/regulator property names (`novatek,reset-gpio`, `novatek,irq-gpio`, `novatek,vddio-reg-name`, `novatek,lab-reg-name`, `novatek,ibb-reg-name`). Its `wakeup-source` gesture path is therefore only a compile-tested generic path, not proof of the complete ROM NVT firmware/power contract.
- The current FTS change adds FT5452/FT8719 compatible data to generic EDT FT5x06. The ROM's EBBG node uses `focaltech,focal` and the Akedore reference uses Xiaomi's vendor FocalTech protocol driver. A compatible alias/match-data table does not make the generic EDT report, firmware upgrade or gesture protocol equivalent to that vendor driver.
- The pinned Akedore FTS source commit is `de09960e56c2aa0eb68916ffbb708352e43fe46e`. It includes FT8719 and FT5452 upgrade routines and firmware/pramboot assets. However `focaltech_core.c` depends on `<drm/drm_notifier.h>`, `drm_register_client()`, `dsi_get_display_name()` and `dsi_panel_doubleclick_enable()`; `focaltech_gesture.c` depends on `<linux/input/tp_common.h>`; the source also declares an external `fts_charger_mode_set()` hook. Those interfaces are not part of the pinned target kernel's standard interface as-is. Firmware asset licensing/provenance and panel-specific hashes also need confirmation before copying.
- Do not enable the vendor FTS directory or advertise FT8719 support by copying it wholesale. Port the controller protocol, regulator sequencing, reset/IRQ, firmware validation and gesture handling to standard I2C/regulator/input/dev_pm_ops interfaces, replace display notifier hooks with a target-supported DRM/panel contract, and test the exact ROM DTB panel variant.
- DT2W is a screen-off controller wake gesture and must be verified through IRQ wake + suspend/resume. DT2S is not the same kernel gesture: when the display is awake, double-tap-to-sleep is normally a userspace/display-framework policy. Do not fake DT2S by injecting `KEY_POWER` from the kernel without a defined ROM input policy.

Therefore the truthful status after Build #306 is: **generic NVT/EDT source compiles; vendor NVT/FTS panel compatibility, both DT2W paths, DT2S policy and hardware behavior remain open.**
