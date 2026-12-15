# USB, charging and battery-management port audit — POCO F1 Beryllium

Updated: 2026-12-15

## Reference baseline

The ArrowOS 13 embedded Linux 4.9.337 vendor behavior is cross-checked against `Kaiyaa77Ar/aozora_kernel_beryllium` commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`, which matches the ROM's kernel generation and contains Beryllium-specific charger/power DTS and driver configuration.

## Linux 4.9 Beryllium implementation evidence

The reference `arch/arm64/boot/dts/qcom/beryllium-p0.dtsi` includes the SMB1355 description and configures:
- `pmi8998_charger` with USB input current limit and thermal-zone name.
- `smb1355_charger_0` and `smb1355_charger_1`.
- Beryllium battery-data profiles.
- USB VBUS detection through `linux,extcon-usb-gpio`, USB extcon linkage and VBUS supply.
- Charger cooling-device links in the thermal zones.

The matching Linux 4.9 defconfig enables `CONFIG_QPNP_FG_GEN3`, `CONFIG_SMB1355_SLAVE_CHARGER`, `CONFIG_QPNP_SMB2` and `CONFIG_QPNP_QNOVO`. These are not generic USB symbols; they represent the PMIC charger/fuel-gauge and charging policy stack expected by the vendor ROM.

## Selected Linux 5.10 source gap

The selected `pundiramit/linux:beryllium-android-5.10` source currently has:
- A Beryllium DTS include for `pmi8998.dtsi`, but that 5.10 PMIC DTSI only defines the PMIC/GPIO/LAB-IBB resources in the inspected source; it does not provide the Beryllium `pmi8998_charger`, SMB1355 charger instances or battery-data overlay found in the 4.9 reference.
- No `QPNP_SMB2`, `QPNP_FG_GEN3`, `SMB1355_SLAVE_CHARGER` or `QPNP_QNOVO` symbols in the 5.10 power-supply Kconfig/Makefile scan.
- Generic USB DWC3, configfs and Type-C config symbols in the current build contract. These do not implement charger detection, battery fuel gauge, current limits, thermal charging limits or the vendor power-supply sysfs contract.

Therefore USB host/gadget configuration must not be described as full USB/charging support. The PMIC charger and battery stack is a major vendor compatibility gap.

## Required port work

1. Map the 4.9 PMIC/charger driver set and all helper dependencies from the pinned Beryllium source: QPNP SMB2, fuel gauge Gen3, SMB1355 slave charger, QNOVO, battery-data, ADC/thermal monitor, extcon and USB VBUS detection.
2. Compare each driver against Linux 5.10 power-supply, SPMI, regmap, IIO/ADC, thermal, USB role-switch/extcon and regulator APIs.
3. Port the minimal coherent driver set; do not copy unrelated Qualcomm charger implementations or enable generic charger symbols as placeholders.
4. Port the Beryllium charger/battery DTS nodes, battery-data profiles, extcon and VBUS wiring, and thermal cooling-device relationships. Preserve PMIC interrupt resources, regulators and GPIO polarity.
5. Add Kconfig/Makefile integration and compile-time checks for the exact required objects/symbols.
6. Validate battery capacity/voltage/current/temperature reporting, USB attach/detach, USB data/OTG role, charging current/voltage limits, thermal throttling, unplug/replug, suspend/resume and shutdown/boot while charging.
7. Test with the original ArrowOS 13 vendor userspace and preserve the existing modem/firmware partitions.

## Safety notes

Do not test charging with arbitrary PMIC settings, guessed current limits or copied battery-data values. Incorrect charger/fuel-gauge configuration can cause unsafe thermal or battery behavior. Keep all stock charger safety limits and thermal protections until the port is validated against the exact hardware.

## Status

- [x] Pin and inspect the matching Linux 4.9.337 Beryllium reference.
- [x] Identify the Beryllium PMIC/SMB2/SMB1355/fuel-gauge/USB extcon DTS contract.
- [x] Confirm the selected 5.10 power-supply Kconfig does not expose the matching vendor QPNP/SMB1355 symbols in the inspected tree.
- [ ] Port the coherent charger/fuel-gauge driver stack to Linux 5.10.
- [ ] Port battery-data, PMIC charger, SMB1355, extcon, VBUS and thermal DTS nodes.
- [ ] Build and validate the complete charger path in CI.
- [ ] Test battery reporting, USB data/OTG, charging and thermal safety on physical Beryllium.

No USB charging or battery-management runtime success is claimed.


## Additional Qualcomm source references

The Android Qualcomm kernel power-supply tree provides a concrete reference layout for the missing pieces:
- QPNP FG Gen3, SMB1355 slave charger, QPNP SMB2, QPNP QNOVO and their shared helper objects are listed in the Qualcomm power-supply Makefile: https://android.googlesource.com/kernel/msm/+/e1e85fa160463d8c5e55c58c1806668e9740a117/drivers/power/supply/qcom/Makefile
- The matching Kconfig definitions describe QPNP FG Gen3 and SMB1355 slave charger dependencies: https://android.googlesource.com/kernel/msm/+/755b1152b3b234ed64da60208635f1d391d49381/drivers/power/supply/qcom/Kconfig
- The QPNP SMB2 driver registers USB/battery power supplies and VBUS/VCONN regulators; this is why DWC3/Type-C symbols alone are insufficient: https://android.googlesource.com/kernel/msm/+/c6fa99b59dd60ef2123883f6571d8e897fe76620/drivers/power/qpnp-smb2.c
- QPNP FG Gen3 is a separate battery fuel-gauge driver and consumes battery-data/thermal/IIO resources: https://android.googlesource.com/kernel/msm/+/6289dd9905d07b82140a93f31229e967a75e595f/drivers/power/supply/qcom/qpnp-fg-gen3.c

These are porting references only. Their API age and dependencies must be checked against the selected Linux 5.10.3 branch before use; do not copy the subtree blindly.
