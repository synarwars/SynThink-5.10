# SDM845 TSENS thermal sensor audit

Updated: 2026-12-16

## Scope and pinned evidence

- Target kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- ROM baseline: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.
- Device: Xiaomi POCO F1 / Beryllium, Qualcomm SDM845.
- Build baseline: SynThink Build #187, commit `187f2596cad3f958ad3ab9606a37bb0172265a17`; `CONFIG_THERMAL=y`, `CONFIG_CPU_THERMAL=y`, `CONFIG_DEVFREQ_THERMAL=y`, and `CONFIG_QCOM_QFPROM=y`, but `CONFIG_QCOM_TSENS` was not enabled.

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
