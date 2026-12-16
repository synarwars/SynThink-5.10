# Vendor donor inventory and 4.9 → 5.10 port plan

Date: 2026-12-16

## Pinned source sets

| Role | Repository / commit | Kernel version | Use |
|---|---|---:|---|
| Target | https://github.com/pundiramit/linux/tree/8675b51ec28a3feafed4e230dd9f62f11b3d8903 | 5.10.3 | Current source being built by SynThink-5.10. |
| ROM vendor baseline | https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/49ad7e7fe816d44bc99f6cacd21c142e79e04e66 | 4.9.337 | Exact Beryllium vendor DTS and original downstream driver/API reference. |
| Intermediate donor | https://github.com/umrsrn1318/akedore-neo/tree/435c610eeec8938f69134a63e7723fdb9c8fe6ed | 5.4.302 | Closest complete vendor implementation for backporting into 5.10. |

The versions were verified from each repository Makefile. The 5.4.302 donor is the preferred implementation donor because its APIs are closer to 5.10 than the 4.9.337 baseline; the 4.9.337 source remains the authority for ROM-era DTS, regulators, panel variants and vendor expectations.

## Actual device evidence from saved logs

The user's saved device logs identify the running kernel as 5.4.302-SynThink, not 4.9.337. Treat these logs as hardware/runtime evidence, not proof of the exact Arrosos13 4.9 ROM image.

- NVT panel identified as NT36672 E10, TP vendor 0x46 (decimal 70), hardware revisions 1 and 2.
- Vendor firmware names selected by the board configuration: novatek_nt36672_e10_hw01.fw and novatek_nt36672_e10_hw02.fw.
- Logs report the NVT firmware file missing from the firmware search path. The controller may still respond using existing on-chip firmware, but this is not an acceptable reproducible firmware deployment.
- NVT wake-gesture mode is enabled in the saved log, but the gesture parser repeatedly reports gesture_id 31 as invalid. The vendor implementation exists; the device behavior is not yet accepted as correct.
- FocalTech driver initialization is logged, but no FTS panel probe is present in the inspected log. This supports treating FTS as an alternate panel path, not the active panel.
- The saved log reports SMB1355/QCOM-BATT charger stack activity, including QCOM-BATT callback failures with -22. Charger support must be ported and those failures investigated, not treated as working just because the driver probes.
- The saved log shows CAMERA_ICP.elf loading in the 5.4 environment. This is evidence that the donor camera firmware path is part of the working vendor stack; it does not prove camera HAL capture has been tested.

## Touch panel: exact board wiring and driver requirements

The 4.9.337 and 5.4.302 Beryllium DTS references describe two alternative panel/controller variants:

### Active NVT NT36672 E10 variant

- I2C compatible: novatek,NVT-ts; I2C address 0x62.
- Supplies: vddio from pm8998_l14, LAB from lab_regulator, IBB from ibb_regulator.
- Supply-name properties: novatek,vddio-reg-name, novatek,lab-reg-name, novatek,ibb-reg-name.
- IRQ: TLMM GPIO31, trigger flags 0x2001.
- Reset: TLMM GPIO32.
- Config array selects TP vendor 0x46 and hardware revisions 1 and 2.
- Firmware names are hardware-revision-specific (hw01/hw02 above).
- Vendor driver directory in 5.4.302: drivers/input/touchscreen/xiaomi/nt36xxx_mi/.
- Vendor code includes firmware selection/update, gesture packet parsing, host command 0x13, IRQ wake enable, double-click-to-KEY_WAKEUP and display blank notifier integration.
- Current 5.10 target generic driver is not equivalent: it has a wake-mode command but no vendor gesture packet parser/firmware selection path, and the current generated DTB uses novatek,nt36672a rather than novatek,NVT-ts. The existing applicator's optional vdd/vio supply model does not reproduce the vendor vddio/LAB/IBB sequence.
- Port the 5.4 vendor driver in a 5.10-adapted form, preserve board rails/IRQ/reset/config selection, and fix the observed invalid gesture packet only after the correct firmware/protocol is available. Do not add a blind compatible alias and assume success.

### Optional FTS variant

- Vendor compatible: focaltech,focal; I2C address 0x38.
- Shares the board's GPIO31 IRQ and GPIO32 reset and the vddio/LAB/IBB rail family with the NVT variant.
- Project name e10; panel coordinate range 1080 x 2246; max touches 10; cutoff-power property present.
- 5.4.302 driver directory: drivers/input/touchscreen/xiaomi/focaltech_touch_mi/.
- Gesture implementation exists in focaltech_gesture.c.
- FT8719 firmware and pramboot are present: fw_ft8719_e10.i and FT8719_Pramboot_V0.5_20171221.i.
- FT5452 upgrade algorithm source is present, but no dedicated FT5452 firmware/pramboot blob was found in the inspected donor tree. Do not claim complete FT5452 firmware support until the matching vendor blob is supplied and identified.
- User priority weights: NVT 100%, FT8719 60%, FT5452 40%. Only one controller variant may own the shared resources at a time.

### Touch acceptance

NVT/FTS source compile is not gesture acceptance. Required tests: exact chip/revision detection, correct firmware load, regulator sequencing, IRQ/reset, display blank notifier, gesture command/packet parsing, enable_irq_wake, double-tap wake through repeated suspend/resume, no false wakes, and Android-side double-tap-to-sleep policy. DT2S is a display/input policy action; do not power-cut the panel directly from the touch driver.

## GPU and display donor

The 5.4.302 donor includes the vendor KGSL tree under drivers/gpu/msm/, including Adreno A6xx and GMU components (adreno_a6xx, adreno_a6xx_gmu, kgsl_gmu_core, kgsl_iommu). It also includes techpack/display (328 paths) with Qualcomm SDE/DSI stack.

The 5.10.3 target has DRM/MSM and a mainline panel driver but no CONFIG_QCOM_KGSL or KGSL source/Kconfig/Makefile, and no matching vendor SDE techpack. DRM/MSM is not a drop-in replacement for the Android vendor KGSL/SDE/HWC/gralloc ABI.

Port KGSL and display as a coupled stack. Dependencies to close include GMU firmware/boot, SMMU context banks and mappings, QMP/AOP mailbox, clocks/regulators/interconnect, SCM/secure VMID and protected buffers, ZAP firmware, ION/dma-buf compatibility, DSI panel and HWC/SDE ioctl ABI. Keep the SMMU splash-framebuffer handoff warning in ARROSOS13_BOOT_CHAIN_COMPAT_AUDIT.md as a boot-critical gate.

## Camera donor

The 5.4.302 donor contains techpack/camera-sdm845 (409 paths), including CAM CDM, CPAS, ICP/A5 firmware interface, CSIPHY/CSID, IFE/BPS and sensor modules. The 5.10.3 target has generic V4L2 but no equivalent Qualcomm camera-sdm845 techpack in its pinned source tree. The saved 5.4 log shows CAMERA_ICP.elf being loaded.

Camera is therefore BLOCKED in the 5.10 target until the matching techpack, board sensor DTS, EEPROM/actuator/flash, firmware and vendor camera HAL ABI are ported. Do not equate generic V4L2 or a camera DT node with a working camera stack.

## Charging and battery donor

The 5.4.302 donor includes:
- drivers/power/supply/qcom/qpnp-smb2.c
- drivers/power/supply/qcom/qpnp-fg-gen3.c
- drivers/power/supply/qcom/smb1355-charger.c
- Beryllium E10 ATL and COS 4000mAh battery profiles.

The 5.10.3 target config has no matching QPNP SMB2, FG Gen3 or SMB1355 charger symbols/source enabled. The saved device log shows SMB1355/QCOM-BATT callbacks failing with -22, so even the donor stack has a known behavior to debug. Port charger, fuel gauge, battery profile, PMIC/USB role and thermal limits as one integration; verify USB data and charging independently.

## Audio and other vendor frameworks

The 5.4.302 donor contains techpack/audio (477 paths) and techpack/display (328 paths), plus vendor-specific WLAN, Bluetooth, GNSS, sensor and power-management support. The 5.10.3 target is an upstream-style tree and does not currently include the complete vendor techpacks. Audio, WLAN/BT/GNSS and sensor HAL compatibility remain OPEN until their exact board firmware and userspace interfaces are audited.

## Port sequence

1. NVT NT36672 E10: vendor driver, vddio/LAB/IBB power, correct DTS, firmware provisioning, display notifier and gesture parser; compile and static checks first.
2. FTS alternate: FT8719 full firmware/pramboot path; FT5452 only after the missing firmware/pramboot is obtained. Keep variants mutually exclusive.
3. KGSL + SDE/display: port as a single Adreno 630/vendor-HAL stack; close SMMU/GMU/QMP/secure-memory dependencies.
4. Charging/battery: SMB1355 + QPNP SMB2 + FG Gen3 + E10 battery profile; resolve QCOM-BATT -22 errors.
5. Camera: camera-sdm845 techpack, sensor DTS, firmware and HAL.
6. Thermal, USB/Type-C/OTG, audio, WLAN/BT/GNSS, sensors and power-management.
7. Magisk ramdisk and BakaSU runtime tests separately.
8. Only after static gates and exact Arrosos13 boot/FDT comparison pass: generate Image.gz/boot image and run controlled boot tests.

## Current decision

Build #214 source stage passed, but the target is not ready to flash. The new 5.10.3 target still lacks major vendor subsystems present in the 5.4.302 donor. The next implementation priority is the exact NVT NT36672 E10 path, not generic FTS activation or Image.gz packaging.
