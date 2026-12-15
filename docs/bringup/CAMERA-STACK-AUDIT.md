# POCO F1 camera stack audit
Updated: 2026-12-15

## ROM evidence

The ArrowOS 13 boot image contains Beryllium DTBs with an enabled Qualcomm camera topology:
- CCI at `/soc/qcom,cci@ac4a000` (`compatible = "qcom,cci"`).
- Multiple CSIPHY blocks (`qcom,csiphy-v1.0`), CSID 170 blocks (`qcom,csid170`) and a CSID-lite block.
- Four generic `qcom,cam-sensor` nodes on CCI, EEPROM nodes, an actuator node, two camera-flash nodes, camera power/pinctrl states and a reserved camera DMA region.
- The ROM DTB marks the CCI, CSIPHY, CSID, sensor, EEPROM and flash nodes enabled.

This is not just a generic V4L2 camera node; it is a legacy Qualcomm MSM camera device-tree topology.

## Linux 5.10 source gap

- The Beryllium defconfig does not enable `CONFIG_VIDEO_QCOM_CAMSS`.
- The Beryllium DTS does not enable the `&cci` node or define the ROM's sensor/EEPROM/actuator/flash child topology.
- The SDM845 common DTS has a CCI node but leaves it disabled by default. The current Beryllium DTS has no `&cci { status = "okay"; }` override.
- The source tree contains a mainline-style Qualcomm CAMSS driver, but enabling it alone does not recreate the old MSM camera ioctl interface, sensor power sequences, EEPROM/actuator/flash integration, or compatibility with the ROM's proprietary camera HAL.

## Required work before claiming camera support

1. Identify the exact camera HAL libraries and sensor modules shipped in the ROM's system/vendor partitions.
2. Match the rear/front sensor models and their I2C addresses, CCI masters, CSIPHY lanes, clocks, regulators, reset GPIOs and EEPROM/actuator/flash devices from the complete ROM DTB.
3. Decide between a reviewed port of the Qualcomm MSM camera stack expected by the existing HAL, or a V4L2 CAMSS path plus a compatible camera HAL. Do not assume these interfaces are interchangeable.
4. Port the sensor/CCI/CSIPHY/CSID/VFE/ISP/EEPROM/actuator/flash support and device-tree nodes together.
5. Build, probe and run camera capture tests for preview, still capture, video, flash, autofocus, front camera and suspend/resume.

Camera is a feature gap, not a reason to risk the initial boot-critical kernel bring-up. It must remain explicitly unsupported until the required stack and HAL integration are tested.
