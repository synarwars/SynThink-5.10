# Beryllium FTS vendor source audit — FT5452 / FT8719

Date: 2026-12-16
Reference source: `Beryllium-4-19-Project/android_kernel_xiaomi_sdm845`
Pinned review commit: `faa27c6a304c5127aabf3fc315424b00053c4b23`
Target: POCO F1 / Beryllium, Linux 5.10.3 port for Arrosos13 Linux 4.9.337 vendor compatibility.

## Executive result

The inspected 4.9.337-era Beryllium reference does **not** provide a ready-made FT8719 + FT5452 combined configuration:

- Beryllium vendor defconfig sets `CONFIG_TOUCHSCREEN_NT36XXX_LOS=y`, while `CONFIG_TOUCHSCREEN_FTS` is explicitly disabled. The active config therefore selects NVT, not the vendor FTS driver.
- `focaltech_config.h` defines the FT8719 chip ID, but sets `FTS_CHIP_TYPE` to `_FT3518`; its FTS gesture feature is disabled (`FTS_GESTURE_EN 0`).
- The FTS flash dispatcher lists only `upgrade_func_ft5452`. The source file is named `focaltech_upgrade_ft3518.c`, but its implementation and struct are specifically FT5452. This is not proof of FT8719 firmware upgrade support.
- The inspected `focaltech_common.h` has a single chip mapping `{0x81, 0x54, 0x52, ...}`, which is FT5452, not FT8719.
- The generated SynThink Build #219 DTB audit reports no FTS-compatible node. Thus neither FTS variant is currently selected in the tested DTB.

Do not enable FTS by simply setting a Kconfig symbol or adding an OF alias. Exact panel/controller identification, board power wiring, vendor protocol and firmware are still required.

## Source-level evidence

Reference commit: https://github.com/Beryllium-4-19-Project/android_kernel_xiaomi_sdm845/tree/faa27c6a304c5127aabf3fc315424b00053c4b23

| File | Finding | Implication |
|---|---|---|
| `arch/arm64/configs/vendor/xiaomi/beryllium.config` | `CONFIG_TOUCHSCREEN_FTS_MI=y`, `# CONFIG_TOUCHSCREEN_FTS is not set`, `CONFIG_TOUCHSCREEN_NT36XXX_LOS=y` | Current vendor baseline selects NVT; FTS generic driver is disabled. |
| `drivers/input/touchscreen/focaltech_touch/focaltech_config.h` | `_FT8719` constant exists; `FTS_CHIP_TYPE _FT3518`; `FTS_GESTURE_EN 0`; `FTS_AUTO_UPGRADE_EN 1`; sample firmware paths are configured | FT8719 constant alone is not driver support. Sample auto-upgrade must not be enabled in the port. |
| `drivers/input/touchscreen/focaltech_touch/focaltech_common.h` | `FTS_CHIP_TYPE_MAPPING` maps only FT5452 ID bytes | FT8719 identification/protocol mapping is absent in this inspected configuration. |
| `drivers/input/touchscreen/focaltech_touch/focaltech_flash.c` | `upgrade_func_list[] = { &upgrade_func_ft5452 }` | Only FT5452 upgrade routine is registered. |
| `drivers/input/touchscreen/focaltech_touch/focaltech_flash/focaltech_upgrade_ft3518.c` | Function `fts_ft5452_upgrade()`; struct `upgrade_func_ft5452`; `.ctype = {0x81}` | File name is misleading; this is an FT5452 flash implementation, not an FT8719 port. |
| `drivers/input/touchscreen/focaltech_touch/focaltech_core.c` | Global singleton `struct fts_ts_data *fts_data`; legacy GPIO reset and DRM/FB notifier branches | Needs lifetime, PM, GPIO, display-state and multi-device review before port. |
| `drivers/input/touchscreen/focaltech_touch/focaltech_gesture.c` | Gesture implementation exists, but config disables it | Gesture code presence does not mean DT2W is enabled or validated. |

Useful exact source links:
- [Beryllium vendor defconfig](https://github.com/Beryllium-4-19-Project/android_kernel_xiaomi_sdm845/blob/faa27c6a304c5127aabf3fc315424b00053c4b23/arch/arm64/configs/vendor/xiaomi/beryllium.config)
- [FocalTech config](https://github.com/Beryllium-4-19-Project/android_kernel_xiaomi_sdm845/blob/faa27c6a304c5127aabf3fc315424b00053c4b23/drivers/input/touchscreen/focaltech_touch/focaltech_config.h)
- [FocalTech chip mapping](https://github.com/Beryllium-4-19-Project/android_kernel_xiaomi_sdm845/blob/faa27c6a304c5127aabf3fc315424b00053c4b23/drivers/input/touchscreen/focaltech_touch/focaltech_common.h)
- [FTS flash dispatcher](https://github.com/Beryllium-4-19-Project/android_kernel_xiaomi_sdm845/blob/faa27c6a304c5127aabf3fc315424b00053c4b23/drivers/input/touchscreen/focaltech_touch/focaltech_flash.c)
- [FT5452 upgrade routine](https://github.com/Beryllium-4-19-Project/android_kernel_xiaomi_sdm845/blob/faa27c6a304c5127aabf3fc315424b00053c4b23/drivers/input/touchscreen/focaltech_touch/focaltech_flash/focaltech_upgrade_ft3518.c)

## FT8719 cross-check

A separate upstream Beryllium EBBG DTS reference has an I2C node at address `0x38`, compatible `focaltech,ft8719`, IRQ GPIO31 and reset GPIO32. This establishes an EBBG FT8719 board variant exists; it does not establish that every Beryllium handset has this panel. It must remain mutually exclusive with the Tianma/Novatek variant when the lines are shared.

- Reference DTS: https://github.com/beagleboard/linux/blob/e771677c937da5808f7b6c1f0e4a97ec1a84f8a8/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts
- Upstream support commit: https://git.zx2c4.com/wireguard-linux/commit/arch?id=a18226be95c7ae7c9ec22fd31a6124bef5675c64
- Linux EDT driver has OF match entries for `focaltech,ft5452` and `focaltech,ft8719`, but that generic match table does not supply the Xiaomi vendor flash firmware, panel rails, gesture protocol or exact board wiring.

## Port decisions

1. Keep NVT as the default 100% priority path. The inspected Beryllium vendor config selects NVT.
2. Treat FT8719 as a separate EBBG panel variant (60% engineering priority). Do not assume the FTS vendor code above supports it just because the chip constant exists.
3. Treat FT5452 as a separately verified alternate (40% engineering priority). The 4.9 reference contains an FT5452-specific upgrade routine but has it inside a file named for FT3518; audit the actual FT5452 device ID, image format and hardware before reusing it.
4. Keep FTS automatic firmware upgrade disabled until valid vendor images, controller revision, checksum, project/vendor ID and recovery behavior are proven.
5. Do not enable gestures by setting `FTS_GESTURE_EN=1` without auditing wake IRQ balance, suspend/resume, display notifier and power rails.
6. Use separate mutually exclusive DT nodes/overlays for NVT and each FTS panel. Never bind competing controllers to shared GPIO31/GPIO32.
7. DT2W must be a verified controller wake gesture. DT2S remains Android input/display policy; no touch-driver DSI blanking or panel power cut.

## Remaining evidence required

- Exact Arrosos13 vendor source commit and actual live FDT/DTBO for the user's physical panel.
- FT8719 and FT5452 raw controller IDs, panel module IDs and firmware provenance.
- Exact FTS regulator names/voltages, reset polarity, IRQ trigger, pinctrl and suspend rail behavior for each board variant.
- 5.10-native driver adaptation, static checks and build.
- Physical tests: normal touch, multitouch, edge coordinates, charger/noise, gesture wake, repeated suspend/resume, cold boot, long-run, firmware untouched/rollback.
- DTB must contain exactly one active panel/controller node for the target hardware.

## Status

FTS vendor source audit: **PARTIAL / BLOCKED**.
FT8719 support: **NOT IMPLEMENTED / NOT VERIFIED**.
FT5452 support: **DONOR UPGRADE ROUTINE FOUND; NOT PORTED / NOT VERIFIED**.
FTS DT2W/DT2S: **NOT VERIFIED**.
Image.gz: **DEFERRED**.
