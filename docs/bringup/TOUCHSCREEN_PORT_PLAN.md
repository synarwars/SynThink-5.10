# Beryllium touchscreen port plan

Status: ROM DTB audit complete; a minimal Novatek OF/DTS correction is in the current build pipeline. Full vendor touchscreen behavior is not yet ported or tested.

## ROM DTB evidence

The five Beryllium DTBs (P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1) expose the same touchscreen nodes.

### Novatek at I2C 0x62

- Compatible: `novatek,NVT-ts`
- Status: `ok`
- Supplies: `vddio-supply`, `lab-supply`, `ibb-supply`
- Supply names: `vddio`, `lab`, `ibb`
- Reset: `novatek,reset-tddi`, `novatek,reset-gpio`
- IRQ: `novatek,irq-gpio`
- Pinctrl states: `pmx_ts_active`, `pmx_ts_suspend`
- Configuration array size: 2
- Firmware configs:
  - `novatek_nt36672_e10_hw01.fw` (TP vendor 0x46, hardware version 1)
  - `novatek_nt36672_e10_hw02.fw` (TP vendor 0x46, hardware version 2)

### FocalTech at I2C 0x38

- Compatible: `focaltech,focal`
- Supplies: `vddio-supply`, `lab-supply`, `ibb-supply`
- Reset and IRQ GPIOs are specified separately.
- Maximum touch count: 10
- Display coordinates: 0..1080 x 0..2246
- Project name: `e10`
- Lockdown info address: `0x1fa0`
- Timeout read register: `0x3e8`
- Pinctrl states: `pmx_ts_active`, `pmx_ts_suspend`

## Current 5.10 driver state

- In-tree `drivers/input/touchscreen/nt36xxx.c` originally matched only `novatek,nt36525`; the Beryllium DTS itself had a TODO comment saying it should use `novatek,nt36672a`.
- Patch `.github/patches/beryllium/0001-nt36xxx-add-nt36672a-compatible.patch` adds the NT36672A OF match and corrects the Beryllium DTS compatible. The canonical patch file now passes `git apply --numstat` format validation and contains sufficient context for both source hunks. Run #148 (49668049281) passed patch-format validation, host dependencies, Neutron Clang and source checkout, but failed before Kconfig because an intermediate Python replacement block lacked its heredoc terminator; no kernel compile ran. The current build script uses an idempotent Python exact-string replacement for the driver and DTS, then verifies both resulting compatible strings. The patch file remains as a reviewed reference and passes `git apply --numstat` format validation; it is not directly applied by the build script. Run #151 (49668267558) has passed patch-format preflight, host dependencies, Neutron Clang and source checkout; the configure/compile step is now in progress, so no compile or runtime validation is claimed yet.
- This is only an OF binding correction. The in-tree driver consumes optional `vdd`/`vio` supplies and a generic reset GPIO; it does not parse the ROM's `vddio/lab/ibb` rails, NVT config array, TP vendor/hardware versions or `novatek,fw-name` entries. Do not mark Novatek touch fully supported from this patch alone.
- The current Beryllium DTS does not yet include the ROM's FocalTech node. No FocalTech driver matching `focaltech,focal` is enabled in the current 5.10 defconfig.

## 4.9 vendor reference

Reference tree: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f

Novatek vendor files:
- `drivers/input/touchscreen/nt36xxx/nt36xxx.c`
- `nt36xxx.h`
- `nt36xxx_fw_update.c`
- `nt36xxx_ext_proc.c`
- `nt36xxx_mp_ctrlram.c`
- `nt36xxx_mem_map.h`
- directory Kconfig and Makefile

FocalTech vendor files:
- `drivers/input/touchscreen/focaltech_touch/focaltech_core.c`
- `focaltech_core.h`
- `focaltech_i2c.c`
- `focaltech_ex_fun.c`
- `focaltech_ex_mode.c`
- `focaltech_flash.c`
- `focaltech_gesture.c`
- `focaltech_esdcheck.c`
- `focaltech_point_report_check.c`
- `focaltech_flash/` subdirectory

These are Android 4.9-era vendor drivers, not drop-in Linux 5.10 sources. They include legacy/vendor interfaces such as `linux/hwinfo.h`, `drm_notifier.h`, `CONFIG_HAS_EARLYSUSPEND`, Xiaomi touchfeature hooks and older user-copy APIs. Porting must reconcile these APIs, locking, regulator handling, IRQ threading, firmware loading and suspend/resume behavior. Avoid importing debug/proc/MP test paths unless the ROM actually uses them.

## Next port stages

1. Keep the minimal NT36672A binding patch build-tested, but do not call touch complete.
2. Port the NVT firmware/config selection and the exact vddio/lab/ibb/reset/IRQ/pinctrl sequence from the vendor reference; validate firmware files exist in the ROM's actual firmware partitions.
3. Port FocalTech as a separate driver option with its correct I2C address, power/reset/IRQ, project and coordinate properties.
4. Keep both drivers independently selectable; determine the physical panel/controller from the device's actual DTB/board ID and I2C response before choosing the runtime path.
5. Test probe, touch coordinates, multi-touch, gestures, suspend/resume, ESD recovery, firmware update and display rotation on the physical POCO F1.
6. Only after runtime validation should either driver be marked as supported in release notes.

The ROM ZIP does not include the separate modem/Bluetooth firmware partitions referenced by fstab. Firmware presence and loading for touch must also be checked against the vendor/system filesystem and the device's mounted firmware partitions.
