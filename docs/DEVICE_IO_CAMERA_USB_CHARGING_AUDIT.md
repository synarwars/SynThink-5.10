# Stage K — SDM845 camera/media, USB gadget, MTP and PMIC charging audit

Date: 2026-12-16  
Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`  
Beryllium 4.9 donor: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.

## Verdict

**Camera and PMIC charging: BLOCKED / absent from target. Basic USB peripheral/gadget compile path: PASS; MTP/OTG/PD runtime: PARTIAL.** Build #205 confirms DWC3-QCOM gadget and configfs FunctionFS support. It does not build the SDM845 camera stack, battery fuel gauge, SMB2 charger or PM8998 PD PHY. The generated Beryllium DTB contains the DWC3 node in peripheral mode but no camera VFE/CSID/CSIPHY, SMB2, fuel-gauge or PD-PHY nodes. No hardware test was performed.

## Camera/media: no SDM845 capture pipeline in target

Target tree:
- Contains generic `drivers/media/platform/qcom/camss`, but its OF match table only lists `qcom,msm8916-camss` and `qcom,msm8996-camss`; it has no SDM845 match.
- Build #205 has `CONFIG_VIDEO_QCOM_CAMSS` unset and `CONFIG_VIDEO_QCOM_VENUS` unset.
- Target Beryllium DTB strings do not contain `qcom,cam-req-mgr`, `qcom,csiphy`, `qcom,csid170`, `qcom,vfe170` or `qcom,cam-isp`.
- Target SDM845 base DTS has CAMCC clocks, but the downstream SDM845 camera graph is not present in the target Beryllium DTB.
- Target pinned tree has no `drivers/media/platform/msm/camera_v2` or downstream `techpack/camera` stack.

Donor:
- `drivers/media/platform/msm/camera_v2` includes camera request manager, sensor, CCI, CSIPHY, CSID, ISP/VFE, JPEG, CPP, buffer manager and related UAPI/ioctl code.
- Donor `sdm845-camera.dtsi`, blob `73a429647674197cc17b58fd26822f2bf7a2264a`, defines `qcom,cam-req-mgr`, CSIPHY, `qcom,csid170`, `qcom,vfe170`, `qcom,cam-isp`, CAM CPAS and associated clocks/regulators/SMMU context banks.
- Donor camera Kconfig, blob `e5439d85357cef052161a281feb5169da4dd5fe3`, contains the downstream `MSM_CAMERA_SENSOR`, `MSM_CSIPHY`, `MSM_CSID`, `MSM_ISP_V1`, `MSM_CPP` and camera feature options.

The generic upstream CAMSS driver is not a drop-in SDM845 VFE170 driver. Camera requires a deliberate downstream camera_v2 port, matching sensor drivers and DT, ION/DMA-BUF/secure memory, SMMU, clocks, regulators, interconnect and firmware. Do not enable a generic CAMSS config or create placeholder sensor nodes and claim camera support.

## USB controller and data transfer

Target:
- `drivers/usb/dwc3/dwc3-qcom.c`, blob `c703d552bbcfc9ea26ee9a2637b6c93b81ef6129`, supports SDM845 DWC3, extcon, interconnect bandwidth, clocks and suspend/resume interrupts.
- Target Beryllium DTS enables `usb_1` and sets `usb_1_dwc3` to `dr_mode = "peripheral"`.
- Build #205 config: `CONFIG_USB_DWC3=y`, `CONFIG_USB_DWC3_QCOM=y`, `CONFIG_USB_DWC3_GADGET=y`, `CONFIG_USB_GADGET=y`, `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_CONFIGFS_F_FS=y`, `CONFIG_USB_CONFIGFS_RNDIS=y`, plus ACM/serial/mass-storage.
- Build #205 has `CONFIG_USB_DWC3_DUAL_ROLE` unset and no host mode. This matches the current peripheral-only DT selection; it does not provide USB OTG host mode.
- Target config has FunctionFS, but no dedicated `USB_CONFIGFS_F_MTP` / `USB_F_MTP` function option and no `f_mtp.c`.

Donor:
- `drivers/usb/dwc3/dwc3-msm.c`, blob `0071692951858df15efe01a38f26e45950d50a65`, adds Qualcomm-specific PHY power, DBM/GSI/BAM, USB role, VBUS, IRQ affinity and platform hooks.
- `drivers/usb/gadget/function/f_mtp.c`, blob `355ec7dbf2a61c6f0390fc8e2c6ac9f2719f8517`, is the legacy dedicated MTP gadget function. Donor Kconfig includes `USB_CONFIGFS_F_MTP`.

Target FunctionFS may be sufficient if the selected Android 13 USB HAL configures MTP through FunctionFS. It is not equivalent to the donor's dedicated MTP function or old android_usb sysfs interface. Verify actual ROM init/USB HAL configfs functions and device node expectations. The current target is gadget/peripheral-only; do not claim OTG host or MTP compatibility until tested.

## Charging, fuel gauge and USB-PD: target PMIC stack is missing

Target:
- `pm8998.dtsi` (blob `67283d60e2ac4def69ea74a7577f0516e3a4ac27`) contains PM8998 GPIO, ADC, PON, RTC and temperature alarm; it has no SMB2 charger or fuel-gauge node.
- `pmi8998.dtsi` (blob `d016b12967eb1f97aec55bb6ed2eab31b2731bc9`) has PMIC GPIO and LAB/IBB regulators; it has no SMB2, FG Gen3 or QPNP PD-PHY node.
- Target tree has no `drivers/power/supply/qcom/qpnp-smb2.c`, `qpnp-fg-gen3.c`, `drivers/usb/pd/qpnp-pdphy.c` or QPNP Type-C driver.
- Target `qcom-pmic-typec.c`, blob `a0454a80c4a21b3d609ae3506c6dee03da4bae10`, matches only `qcom,pm8150b-usb-typec`, not POCO F1's PM8998/PMI8998.
- Build #205 has `CONFIG_TYPEC_QCOM_PMIC` unset, `CONFIG_CHARGER_QCOM_SMBB` unset, no QPNP SMB2 or FG Gen3 config, and no battery gauge driver enabled. `qcom_smbb.c` in target is for PM8941 SMBB hardware, not PM8998/PMI8998 SMB2.

Donor:
- PMI8998 DTS, blob `8883324ff91b7b05c32c4cd282d497d9f11daa1c`, defines `qcom,qpnp-smb2`, `qcom,fg-gen3`, `qcom,qpnp-pdphy`, Type-C/PD, LAB/IBB and WLED.
- Donor SMB2 driver, blob `9aa0fda71c8370822fc82c57ee16031be1dfc226`, implements USB/DC/battery power-supply properties, Type-C roles, current/voltage limits, thermal mitigation and charger state.
- Donor FG Gen3 driver, blob `7b06086b24ca3f49b29ce8d423ba395680da86a5`, implements fuel-gauge SOC, battery profile, temperature, voltage/current, ESR, capacity learning and SRAM handling.
- Donor QPNP PD-PHY driver, blob `a1b8a3258bba252dee414474644cf080cef16ad1`, implements USB-PD PHY message/IRQ handling and regulator sequencing.

**Charging gate is BLOCKED.** Do not use the target's PM8941 SMBB driver as a substitute for PM8998/PMI8998 SMB2. The exact PMI8998 register base, charger subtype, battery profile, PD-PHY IRQs and power-supply ABI must be matched to the board and ROM. Porting only SMB2 without FG Gen3, PD-PHY, BCL/thermal and batterydata would be incomplete and unsafe.

## Required implementation sequence

1. Port and compile the SDM845 downstream camera_v2 stack as a separate project, including sensor drivers, VFE170/CSID/CSIPHY, camera DT, ION/DMA-BUF/SMMU, clocks, regulators and secure memory. Verify exact sensors before enabling.
2. Reconcile the ROM's USB HAL: FunctionFS vs dedicated MTP, configfs function list, sys.usb.config, ADB, RNDIS, MTP/PTP, serial/diag and role expectations.
3. Preserve current peripheral-only mode until host/OTG role detection and PD-PHY are available. Do not enable DWC3 dual-role without a working role/CC source.
4. Port PMI8998 SMB2 + FG Gen3 + QPNP PD-PHY + Type-C + batterydata as a reviewed set. Match DT and PMIC subtype to the actual POCO F1 board revision.
5. Integrate thermal BCL/LMH and charger thermal mitigation (Stage J) before fast-charge/USB-PD enablement.
6. Test host/peripheral attach, high-speed/superspeed negotiation, MTP transfer, ADB, RNDIS, USB suspend/resume, OTG, charger type detection, current/voltage limits, fuel-gauge SOC/temp and charging safety on hardware.

## Acceptance checklist

- [ ] SDM845 camera_v2/VFE170 pipeline port and sensor nodes.
- [ ] Camera HAL preview/capture/video and secure buffer tests.
- [x] DWC3-QCOM gadget peripheral and FunctionFS compile path in Build #205.
- [ ] Actual Android 13 MTP/ADB/RNDIS FunctionFS test.
- [ ] USB OTG host/role switch (not enabled in current build).
- [ ] PMI8998 SMB2 charger driver and matching DT.
- [ ] FG Gen3 + batterydata + battery power-supply interface.
- [ ] QPNP PD-PHY/Type-C role and PD negotiation.
- [ ] Charging current, thermal mitigation, battery SOC and safety tests.

**Stage K status: CAMERA AND CHARGING BLOCKED; USB PERIPHERAL COMPILE PASS, MTP/OTG NOT VERIFIED.** Do not treat the current build as daily-driver safe for camera or charging.
