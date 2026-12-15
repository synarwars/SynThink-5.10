# Thermal, CPU and memory-management audit — Beryllium Linux 5.10

Updated: 2026-12-15

## Scope and evidence

This audit compares the selected `pundiramit/linux:beryllium-android-5.10` source branch, its Beryllium defconfig and shared SDM845 DTSI. It distinguishes Kconfig/source presence from a successful build and from runtime behavior on ArrowOS 13.

## Thermal findings

- The Beryllium defconfig enabled the generic `CONFIG_THERMAL`, user-space thermal governor, CPU thermal cooling and devfreq thermal framework.
- The shared `arch/arm64/boot/dts/qcom/sdm845.dtsi` contains `tsens0` and `tsens1` nodes (`qcom,sdm845-tsens`, `qcom,tsens-v2`) and many thermal zones that reference these sensors.
- The original Beryllium defconfig did **not** enable `CONFIG_QCOM_TSENS`. This is a real gap: generic `THERMAL=y` alone cannot register the Qualcomm temperature sensors described by the DTS.
- `QCOM_TSENS` depends on `QCOM_QFPROM` and `ARCH_QCOM`; the Beryllium defconfig already enables QCOM_QFPROM.
- The build script has now been updated to enable and require `QCOM_TSENS`, and to require `THERMAL_OF`, `THERMAL_GOV_USER_SPACE`, `CPU_THERMAL` and `DEVFREQ_THERMAL`. It also asserts the expected TSENS and thermal-zone source nodes are present in the shared SDM845 DTSI.
- This new config change is **not yet CI-verified**. The next non-documentation build must run the updated script and confirm the resolved config retains all these symbols.
- Still required after compile: inspect each thermal zone's trip points/cooling maps, CPU/GPU cooling-device binding, PMIC thermal sensor support and vendor thermal userspace expectations. Test throttling, emergency shutdown and sustained load on device.

## CPU frequency and idle

- The Beryllium defconfig enables `CONFIG_CPU_FREQ`, `CONFIG_ARM_QCOM_CPUFREQ_HW`, `CONFIG_CPU_FREQ_STAT`, `CONFIG_CPU_FREQ_TIMES`, powersave and conservative governors.
- The shared SDM845 DTSI defines `cpufreq_hw` and assigns both CPU frequency domains through `qcom,freq-domain` references.
- The build script now explicitly requires `ARM_QCOM_CPUFREQ_HW`; this catches accidental loss of the actual Qualcomm hardware driver while `CPU_FREQ` remains enabled.
- The DTSI also defines PSCI CPU idle states. Runtime validation still needs frequency transitions, policy domains, OPP tables, idle residency, suspend/resume, thermal throttling and scheduler interaction.
- Do not tune governor defaults or voltage/frequency tables until stock ArrowOS policy and thermal behavior are understood.

## Memory pressure and stutter

Already present in the current build/config contract:
- ZRAM, ZSMALLOC and SWAP.
- ZRAM writeback interface and loop-device support for Android 13 fs_mgr backing-device setup. This only exposes the interface; it does not enable automatic writeback policy.
- PSI, memcg, cgroups, cpusets, freezer, CPU accounting and UCLAMP task/group support.
- BFQ and blkio group scheduling support for the ROM's blkio controls.

Not yet integrated or validated:
- Multi-Gen LRU (MGLRU) is not present as an enabled/configurable option in the selected 5.10 branch's `mm/Kconfig` scan. A compatible backport would need to be sourced and reviewed separately.
- Simple LMK is not integrated. ArrowOS includes userspace `lmkd`; preserve PSI/memcg integration and audit the exact LMKD policy before considering a competing in-kernel killer.
- Android `schedtune` compatibility is not yet ported. UCLAMP is present but is not automatically a drop-in replacement for every vendor schedtune interface.
- No claim of reduced stutter, improved app retention or battery gains is valid until runtime tests measure app switching, memory pressure, foreground latency, storage contention and thermal throttling.

## Charging and USB power path

- The build baseline checks USB DWC3, configfs and Type-C framework symbols. These are not proof of charging or battery-management support.
- Qualcomm PMIC charger/fuel-gauge driver selection, USB role/charger detection, battery properties, thermal charging limits, USB-PD/Type-C policy and vendor sysfs ABI still need a device-tree-to-driver audit.
- Do not enable an unrelated generic charger driver merely to make a Kconfig symbol green. Match the actual Beryllium PMIC, regulator, USB controller and ROM power-supply node graph.

## Current status

- [x] Identify TSENS nodes and thermal zones in the SDM845 DTSI.
- [x] Identify missing QCOM_TSENS in the original Beryllium defconfig.
- [x] Update build script to enable/require QCOM_TSENS and require Qualcomm CPUFreq hardware plus thermal framework dependencies.
- [ ] Run CI against the updated build script and verify all resolved thermal/CPU symbols.
- [ ] Audit and validate trip points, cooling maps, PMIC thermal and charger/battery nodes.
- [ ] Backport and validate MGLRU if it is compatible with this 5.10 base.
- [ ] Decide on LMKD strategy from the ROM's actual policy; do not add Simple LMK blindly.
- [ ] Port/validate schedtune compatibility if vendor services require it.
- [ ] Run device tests for throttling, memory pressure, charging, USB data/OTG and suspend/resume.

No thermal, CPU, charging or memory-management runtime success is claimed by this document.


## PM8998 thermal-sensor dependency audit — 2026-12-15

A second pass through the exact selected branch found a separate PMIC thermal path that is not covered by enabling TSENS alone:

- `pm8998.dtsi` defines a thermal zone whose sensor is `&pm8998_temp`.
- `pm8998_temp` is a `qcom,spmi-temp-alarm` device and consumes the ADC5 die-temperature channel from the PM8998 `qcom,spmi-adc-rev2` node.
- The selected source's `QCOM_SPMI_TEMP_ALARM` Kconfig requires `OF && SPMI && IIO` and selects `REGMAP_SPMI`. The `QCOM_SPMI_VADC` Kconfig driver is the SPMI PMIC VADC path. The Beryllium defconfig has `SPMI=y` and `IIO=y`, but these frameworks do not by themselves build either PMIC sensor driver.
- The current SynThink build script now requires `QCOM_TSENS` and `ARM_QCOM_CPUFREQ_HW`, but its required-symbol list does not yet include `QCOM_SPMI_TEMP_ALARM` or `QCOM_SPMI_VADC`. The PM8998 thermal zone may therefore lack its provider even when the generic thermal and TSENS checks pass.
- **Next config action:** after the active Actions queue finishes, enable and assert `CONFIG_QCOM_SPMI_TEMP_ALARM=y` and `CONFIG_QCOM_SPMI_VADC=y`, then confirm both compile and the PMIC thermal sensor registers. Do not alter thermal thresholds or cooling policy in the same change.

### CPU/GPU thermal detail

- The shared SDM845 DTSI binds CPU0–CPU3 to cpufreq hardware domain 0 and CPU4–CPU7 to domain 1.
- CPU thermal zones contain passive trips and CPU cooling maps; GPU top/bottom zones reference TSENS sensors 11 and 12 and define hot trips.
- The GPU cooling relationship is not considered complete because the selected 5.10 source still lacks the required vendor KGSL path. Do not claim GPU throttling is correct based only on the presence of GPU thermal sensor nodes.
- Every board-specific DTB must preserve these inherited nodes and the PMIC sensor/ADC phandles. The five-variant DTS port must run the thermal node assertions in addition to board identity checks.

## Revised thermal completion ledger

| Item | Status |
|---|---|
| SDM845 TSENS0/TSENS1 and CPU/GPU thermal zones | Source audited; build script now requires QCOM_TSENS; latest CI still pending. |
| Qualcomm CPUFreq HW two-domain bindings | Source audited; defconfig enabled and build script requires ARM_QCOM_CPUFREQ_HW; runtime pending. |
| PM8998 PMIC temperature alarm + VADC | DTS source present; driver symbols not yet required by SynThink build; implementation gap. |
| GPU thermal cooling integration | Incomplete until KGSL and its cooling-device interface are ported. |
| Physical thermal safety | Not tested. |


## ArrowOS 4.9 charger/fuel-gauge stack versus selected 5.10 tree

The pinned Beryllium 4.9 reference (`Kaiyaa77Ar/aozora_kernel_beryllium`, commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`) and its `beryllium_defconfig` show the actual ROM-era power stack:

- `CONFIG_QPNP_FG_GEN3=y` — PMIC fuel gauge generation 3.
- `CONFIG_QPNP_SMB2=y` — SMB2 charging peripheral; this is not SMB5.
- `CONFIG_QPNP_QNOVO=y` — Qnovo charging support.
- `CONFIG_QPNP_USB_PDPHY=y` — Qualcomm USB PD PHY path.
- `CONFIG_THERMAL_QPNP=y`, `CONFIG_THERMAL_QPNP_ADC_TM=y`, `CONFIG_SENSORS_QPNP_ADC_VOLTAGE=y` — PMIC thermal/ADC paths.
- `CONFIG_REGULATOR_QPNP=y` and `CONFIG_REGULATOR_QPNP_LABIBB=y` — PMIC regulator dependencies used by the device tree.

The selected Linux 5.10 source tree has no `drivers/power/supply/qcom/` subtree and therefore lacks the matching `qpnp-fg-gen3.c`, `qpnp-smb2.c`, `smb-lib`, `pmic-voter`, battery-data and related vendor components. Its generic `qcom_smbb` driver is for a different Qualcomm charger peripheral and is **not** a substitute for the Beryllium SMB2/FG Gen3 stack. The tree does contain generic Type-C/DWC3 and a QCOM PMIC Type-C controller driver, but that alone does not recreate the 4.9 power-supply/BMS/USB-PD userspace contract.

**Port required:** bring over the matching FG Gen3 + SMB2 + Qnovo family and its shared libraries/dependencies as a coherent, API-reviewed backport; include the correct PMIC ADC/thermal and regulator pieces; preserve the exact Beryllium DTB interrupt, SPMI peripheral, power-supply and USB-PD contracts. Do not enable SMB5 or a generic charger as a shortcut. Build each component and its Kconfig/Makefile dependencies before enabling it in the production defconfig.

The 4.9 source inventory and defconfig are pinned here:
- https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/49ad7e7fe816d44bc99f6cacd21c142e79e04e66/drivers/power/supply/qcom
- https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/blob/49ad7e7fe816d44bc99f6cacd21c142e79e04e66/arch/arm64/configs/beryllium_defconfig

## Updated charging completion ledger

| Item | Status |
|---|---|
| USB DWC3 / generic Type-C framework | Build config exists; data role, ADB/MTP/PTP/OTG and suspend/resume still require device tests. |
| SMB2 charger + FG Gen3 | Present in pinned 4.9 reference; matching QPNP driver family absent from selected 5.10 tree; backport required. |
| Qnovo + USB PD PHY | Enabled in pinned 4.9 defconfig; matching 5.10 vendor integration is not established. |
| PMIC thermal/ADC/regulators | SDM845/PM8998 source nodes exist; TSENS is being gated; PM8998 temp-alarm/VADC and QPNP ADC thermal drivers still need explicit validation/backport. |
| Charging and battery HAL | Not validated; requires power_supply names/properties, battery capacity/health/current/voltage, charger type, USB-PD negotiation and safety behavior to match the ROM. |
