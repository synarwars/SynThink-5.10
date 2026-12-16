# SDM845 TSENS thermal sensor audit

Updated: 2026-12-16

## Scope and pinned evidence

- Target kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- ROM baseline: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.
- Device: Xiaomi POCO F1 / Beryllium, Qualcomm SDM845.
- Initial pre-fix baseline: Build #187 had `CONFIG_QCOM_TSENS` disabled. The corrected Build #205 artifact `16960217286` (run `49711439953`, source `b0676710058051cf1836f528e0b72b927e29ef05`) now confirms `CONFIG_QCOM_TSENS=y` and compiles both `tsens.o` and `tsens-v2.o`.

## Source and device-tree findings

1. The pinned target contains the Qualcomm TSENS v2 driver:
   - `drivers/thermal/qcom/tsens.c`
   - `drivers/thermal/qcom/tsens-v2.c`
   - Kconfig symbol `QCOM_TSENS`, dependent on `QCOM_QFPROM` and `ARCH_QCOM`.
   - Kbuild links `tsens.o`, `tsens-v2.o`, `tsens-v1.o`, `tsens-v0_1.o` and `tsens-8960.o`.
2. The target SDM845 DTSI already describes two TSENS v2 controllers:
   - TSENS0: TM `0x0c263000/0x1ff`, SROT `0x0c222000/0x1ff`, 13 sensors, IRQs SPI 506 (uplow) and 508 (critical).
   - TSENS1: TM `0x0c265000/0x1ff`, SROT `0x0c223000/0x1ff`, 8 sensors, IRQs SPI 507 (uplow) and 509 (critical).
   - Both use `compatible = "qcom,sdm845-tsens", "qcom,tsens-v2"`; the driver matches the generic `qcom,tsens-v2` fallback.
3. The target DTSI contains `thermal-zones` entries consuming the TSENS phandles. The sensor driver must be enabled for those zones to expose actual temperatures and trip events.
4. The pinned ROM Linux 4.9 DTSI also contains the same SDM845 TSENS compatible and IRQ assignments, but its legacy `reg`/reg-name ordering reflects its 4.9 driver. Keep the 5.10 target's own two-resource ordering intact; do not copy the 4.9 register order into the 5.10 DTS.
5. The TSENS v2 implementation handles the SDM845 v2 generation, separate SROT/TM register maps, per-sensor temperature registers and upper/lower/critical interrupts. It is materially more than the generic thermal framework alone.

## Change applied

The build script now adds `--enable QCOM_TSENS` to the existing minimal config overlay and fails the build if either `CONFIG_QCOM_QFPROM=y` or `CONFIG_QCOM_TSENS=y` does not resolve after `olddefconfig`.

- File changed: `.github/scripts/build-beryllium.sh`.
- Commit: `b0871e152d65b404585bda743f01d495f64cad24`.
- No driver source or DTS changes were needed for this configuration step.
- No thermal trip values, sensor offsets, cooling policy or userspace thermal-engine configuration were changed.

## Validation status

- [x] Pinned TSENS driver source and Kconfig dependency inspected.
- [x] Target DTS TSENS nodes and thermal-zone references inspected.
- [x] ROM 4.9 TSENS nodes and compatible/IRQ baseline inspected.
- [x] Minimal build overlay and fail-closed config assertions committed.
- [ ] CI build with `CONFIG_QCOM_TSENS=y` and TSENS objects linked.
- [ ] Generated DTB binding/probe validation.
- [ ] Device runtime: both TSENS controllers register, sensor readings are plausible, IRQ trips work.
- [ ] Sustained CPU/GPU load and suspend/resume thermal safety tests.
- [ ] Confirm Android thermal HAL/thermal-engine sees expected zones and no duplicate/conflicting cooling policy.

## Safety decision

Do not raise thermal limits, remove vendor throttling, or tune cooling states to improve benchmark scores. A thermal sensor that is compiled but not probed is not a working thermal solution. Runtime temperature readings, trip handling and cooling behavior must be confirmed on the actual POCO F1 before marking this subsystem complete.

## References

- Target TSENS Kconfig: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/drivers/thermal/qcom/Kconfig
- Target TSENS driver: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/drivers/thermal/qcom/tsens.c
- Target SDM845 DTSI: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/arch/arm64/boot/dts/qcom/sdm845.dtsi
- ROM Linux 4.9 DTSI: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/blob/49ad7e7fe816d44bc99f6cacd21c142e79e04e66/arch/arm64/boot/dts/qcom/sdm845.dtsi
- TSENS binding: https://android.googlesource.com/kernel/common/+/31a4327ffe2d8cbd0f51a3af6a3ffc5ecd7fdbee/Documentation/devicetree/bindings/thermal/qcom-tsens.yaml
- Qualcomm TSENS Kconfig description: https://gbmc.googlesource.com/linux/+/afe0579334f622c803f2864f22c04c20c320bd80/drivers/thermal/qcom/Kconfig


## Build #205 compile validation — 2026-12-16

The downloaded Build #205 diagnostics artifact (ID `16960217286`) confirms:
- `CONFIG_QCOM_TSENS=y`
- `CONFIG_QCOM_QFPROM=y`
- Build log compiles `drivers/thermal/qcom/tsens.o` and `tsens-v2.o`.
- The same generated DTB is the Beryllium target DTB used by Build #205.

Update to validation checklist:
- [x] CI build with `CONFIG_QCOM_TSENS=y` and TSENS objects linked (Build #205).
- [ ] Generated DTB thermal-zone binding/probe validation.
- [ ] Device runtime: both TSENS controllers register, readings are plausible, IRQ trips work.
- [ ] Sustained CPU/GPU load and suspend/resume thermal safety tests.
- [ ] Confirm Android thermal HAL/thermal-engine sees expected zones and no duplicate/conflicting cooling policy.

This closes the compile/config gate only. Thermal sensor probe, calibration accuracy, trip handling, cooling and Android policy remain untested.


## Downstream 4.9 thermal-policy comparison — 2026-12-16

The successful Build #205 artifact confirms the generic target TSENS compile/config gate (`CONFIG_QCOM_TSENS=y`, `tsens.o`, `tsens-v2.o`). However, the target's pinned thermal Kconfig only exposes generic TSENS and QCOM SPMI temp alarm. The Aozora Beryllium 4.9 donor includes additional downstream components that are absent from the target:
- `QTI_THERMAL_LIMITS_DCVS` / `msm_lmh_dcvs.c` (LMH SCM-based CPU floor/cap mitigation and virtual sensor registration).
- `QTI_VIRTUAL_SENSOR`.
- `QTI_BCL_PMIC5` and `MSM_BCL_PERIPHERAL_CTL` for battery current/voltage threshold thermal zones.
- `THERMAL_GOV_LOW_LIMITS` (`low_limits_floor` / `low_limits_cap`).
- AOP/QMI and regulator cooling-device integrations.

Donor Beryllium defconfig defaults to user-space thermal governor and enables low-limits; target Build #205 defaults to step-wise (while user-space governor remains available). Donor thermal DT has many user-space zones; target SDM845 base DTS has per-CPU zones and different trip/cooling policy. These differences can affect the ROM thermal-engine/HAL even though TSENS itself compiles.

Do not treat generic TSENS as a complete downstream thermal stack. Inventory the selected ROM's thermal sysfs names and thermal-engine configuration, then decide which QTI components can be safely adapted. LMH port requires SCM firmware compatibility; BCL port requires exact PMIC5 register map and IRQ/threshold validation. Do not import either as stubs.

## Updated status

- [x] Build #205 generic TSENS config and objects pass.
- [ ] QTI BCL/LMH/virtual sensor/low-limits compatibility audit and port.
- [ ] ROM thermal-engine/HAL zone-name and governor mapping.
- [ ] Device temperature calibration, trip and cooling validation.
