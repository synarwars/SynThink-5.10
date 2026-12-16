# Stage I — Beryllium board hardware and Android feature audit

Date: 2026-12-16  
Target kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)  
Board DTS blob: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts` = `711b0696eea3e6488e9f865f55fb20cb1ef0dc62`  
SDM845 common DTS blob: `arch/arm64/boot/dts/qcom/sdm845.dtsi` = `38486cd3b5b4a4c7670d70de4d9e5e981ba8041f`

## Verdict

**Stage I inventory: PARTIAL. This is a source/DT audit only. No kernel source, defconfig, DTS, Kconfig or Kbuild file was changed. No new kernel build was performed.**

The target contains working-source candidates for CPU frequency, TSENS thermal monitoring, DWC3 USB device mode and touchscreen drivers. Several board-specific interfaces are incomplete or ambiguous. In particular, the board DTS currently describes a Novatek `novatek,nt36525` touchscreen with a comment saying it should be `novatek,nt36672A`; it does not describe an EBBG/FT8719 alternative. The target touchscreen drivers do not yet prove DT2W/DT2S behavior.

## I.1 Touchscreen — FTS / NVT

### Board facts from the pinned target

The Beryllium DTS:
- Enables `i2c14` and QUPv3 ID 1.
- Declares one I2C touchscreen at address `0x62`, compatible `novatek,nt36525`, with an explicit TODO to change to `novatek,nt36672A`.
- Uses TLMM interrupt GPIO 31 and reset GPIO 32.
- Does not contain a separate EBBG panel/FT8719 touchscreen node in this monolithic target DTS.

The upstream Beryllium device support series identifies two different hardware variants:
- Tianma panel + Novatek NT36672A touchscreen.
- EBBG panel + FocalTech FT8719 touchscreen.
The EBBG node is at I2C address `0x38`, uses interrupt GPIO 31 and reset GPIO 32, has 1.8 V IOVCC and panel-linked power sequencing. The Tianma and EBBG DTS variants must remain mutually exclusive and must match the physical panel. See the external references in the linked patch series.

### FTS FT5452 / FT8719

The pinned 5.10.3 `edt-ft5x06.c` blob `6ff81d48da86b783cd1ab0ba6d3e6df2d867d671` does **not** contain OF match entries for `focaltech,ft5452` or `focaltech,ft8719` in the inspected source. The upstream 2024 patch series adds both compatible entries and per-controller touch-count data (FT5452 up to 5 points; FT8719 up to 10 points).

The Build #205 log compiled `edt-ft5x06.o`, but compilation of the generic object does not prove that the correct compatible table, controller data, panel power sequencing, IRQ wake behavior or firmware behavior is present in the exact build input. Reconcile the Build #205 patch overlay against the pinned source before claiming both controllers are supported.

FT5452 is documented by the upstream patch as present in SHIFT6mq, while FT8719 is used by POCO F1 EBBG. FT5452 can be included as a supported driver match, but must not be bound to the POCO F1 DT without hardware identification.

### NVT NT36672A

The pinned `nt36xxx.c` blob `a572d2b87464c6109c27321ddf057469d6c4a621` has an internal chip map for NT36672A, but its OF match table only contains `novatek,nt36525`. The board DT compatible is therefore ambiguous and should be corrected only after the exact panel/controller variant is established.

The same driver suspend path sends `NT36XXX_CMD_ENTER_SLEEP`, asserts reset and resumes by resetting/reinitializing the controller. It does not issue the defined `NT36XXX_CMD_ENTER_WKUP_GESTURE` in the inspected suspend path. Therefore NVT DT2W is **not implemented/proven** by this driver path.

The separate upstream `novatek-nvt-ts` NT36672A patch uses per-chip wake-type and chip-ID data, regulator handling and a dedicated wake-gesture command path. This is a better reference for a correct NT36672A implementation than simply renaming the current DT compatible.

### DT2W / DT2S conclusion

- FTS DT2W: not proven. The generic EDT suspend path leaves the controller powered when wake is permitted, but no verified double-tap gesture configuration/firmware command is present in this audit.
- NVT DT2W: not implemented in the inspected `nt36xxx` suspend path; it enters sleep.
- DT2S: usually requires Android display/input policy as well as a valid kernel input wake event. No kernel/ROM integration proof exists.
- Do not advertise either controller as DT2W/DT2S-capable until gesture registers/firmware, IRQ wake setup, suspend/resume, and Android key/event policy are verified on the actual device.

## I.2 USB / OTG / transfer / charging

Target board DTS enables `usb_1`, `usb_1_dwc3`, HS PHY and QMP SS PHY. However, `usb_1_dwc3` is explicitly set to `dr_mode = "peripheral"`. This supports device-side USB functions (for example ADB/MTP, subject to Android gadget config), but does not prove OTG host mode.

The target has the Qualcomm DWC3 glue driver and PHY supply/trim configuration. Still unverified:
- USB host/OTG role switching and Type-C/ID/VBUS detection;
- host power/VBUS source and over-current path;
- USB 3.x link stability, suspend/resume and cable role transitions;
- Android configfs gadget composition, ADB/MTP and high-speed transfer;
- charging detection/current/thermal limits and battery gauge integration.

The attempted target source path `drivers/power/supply/qcom/qpnp-smb5.c` was not found. Do not infer SMB5 charging support from regulator definitions alone. The exact PMIC charger driver and battery/USB power-supply DT nodes must be inventoried from the complete pinned source tree and ROM DTB before changing charging behavior.

## I.3 Camera / media

The common SDM845 DTS reserves camera-related memory, and the target source has generic Qualcomm CAMSS code. The inspected CAMSS driver is not proof of SDM845/Poco F1 camera support or compatibility with the Android vendor camera HAL.

POCO F1 Android camera normally relies on Qualcomm vendor camera/ISP stack, firmware, reserved memory, IOMMU mappings, DMA-BUF/ION and proprietary userspace interfaces. This is coupled to Stages D/E/F and the ROM 4.9 vendor ABI. No sensor-specific camera DT graph, vendor camera ABI, firmware mapping or end-to-end capture test has been closed in this stage.

Do not enable generic CAMSS as a substitute for the device's vendor camera pipeline without a complete sensor/CSIPHY/CSID/VFE/ISP and userspace match.

## I.4 CPU / frequency / thermal

Target SDM845 DTS contains:
- Two CPU frequency domains using `qcom,cpufreq-hw`.
- OPP tables for little and big CPU clusters, including frequency and interconnect bandwidth data.
- CPU cooling-device links and TSENS thermal zones.
- CPU passive trip points at 90°C and 95°C and critical trip points at 110°C in the inspected common DTS.
- GPU, cluster, modem, memory, camera, video and WLAN thermal zones are also represented in the common SDM845 DTS.

Target `drivers/cpufreq/qcom-cpufreq-hw.c` blob `9ed5341dc515bf44e84b90560e7fd5045f893f86` and `drivers/thermal/qcom/tsens.c` blob `d8ce3a687b80d470ae911026074b4e27810091a5` are present.

Presence of these providers does not establish correct Beryllium calibration, PMIC voltage corners, thermal sensor mapping, cooling policy, skin/battery thermal limits or safe sustained performance. Do not raise CPU/GPU OPPs or disable thermal trips to chase benchmark scores. Validate all sensor IDs and trip maps against the exact board DTB and stock thermal policy.

## I.5 Memory management / stutter

The target common DTS contains reserved-memory regions for TZ, ADSP, WLAN, modem, Venus, CDSP, MBA, SLPI, SPSS, RMTFS and camera/GPU related consumers. These carveouts must remain consistent with firmware and IOMMU ownership.

Not yet audited in this stage:
- exact `CONFIG_ZRAM`, zsmalloc, zram writeback and compression settings;
- Android LMK/LMKD integration, PSI and memory pressure signals;
- reclaim, compaction, page migration, CMA and DMA-BUF heap/ION ABI;
- swap sizing and low-memory behavior under camera/GPU workloads;
- memory leak, fragmentation and long-duration pressure testing.

Stutter cannot be fixed by enabling arbitrary scheduler or reclaim patches. First verify memory accounting, CPU/GPU DVFS, interconnect bandwidth, thermal throttling, fence waits and vendor buffer allocator ABI.

## I.6 Audio / Wi-Fi / Bluetooth / storage

The board DTS includes Q6 audio routing, TAS2559 smart amplifier, WCN3990 Wi-Fi, WCN3990 Bluetooth, UFS and SD-card definitions. The exact vendor firmware names, calibration files, DSP topology, WLAN/BT transport, UFS error recovery and Android userspace compatibility remain to be checked. These are inventory observations, not runtime pass results.

## Stage I status

- [x] Beryllium board DTS and common SDM845 OPP/thermal structures inspected.
- [x] Current NVT DT compatible TODO and I2C/reset/IRQ wiring recorded.
- [x] Pinned FTS driver match-table gap compared against upstream FT5452/FT8719 support patch.
- [x] NVT NT36672A chip table and suspend behavior inspected; wake gesture path absent in inspected driver.
- [x] USB DWC3 peripheral-only mode identified.
- [x] TSENS, CPU frequency hardware, OPP and cooling-zone structures identified.
- [x] Camera generic CAMSS versus Android vendor camera stack mismatch recorded.
- [ ] Reconcile exact Build #205 patch overlay with pinned FTS source blob and confirm compatible data.
- [ ] Obtain exact ROM DTB / identify Tianma vs EBBG and actual touch controller.
- [ ] Implement and test FTS/NVT DT2W with IRQ wake + Android input policy; DT2S policy separately.
- [ ] Audit USB role switch/OTG host, gadget config, USB 3.x and transfer.
- [ ] Locate and audit actual PMIC charger/gauge driver, charging DT and battery thermal policy.
- [ ] Audit camera vendor stack, firmware, IOMMU and sensor graph.
- [ ] Audit zRAM/LMK/PSI/reclaim/CMA and memory pressure.
- [ ] Validate audio, Wi-Fi, Bluetooth, UFS, SD and sensors against ROM firmware/userspace.
- [ ] Physical validation: touch, wake gestures, charging, OTG, data transfer, camera, thermal throttling, suspend/resume and sustained load.

## Next framework

Stage J — root/security, suspend/resume, module compatibility, SELinux and runtime stability. Stage I remains partial; the device-specific DTB and ROM vendor ABI are hard gates before any risky driver or power-tree changes.

## External references

- Upstream Beryllium EBBG DT uses `focaltech,ft8719`, I2C 0x38, GPIO 31 IRQ, GPIO 32 reset and panel-linked sequencing: https://linux.googlesource.com/linux/kernel/git/torvalds/linux/+/refs/heads/master/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts
- Beryllium upstream touch series documents Tianma/NT36672A and EBBG/FT8719 variants, and the shared QUP/GPI-DMA requirements: https://lists.openwall.net/linux-kernel/2024/10/08/111
- Upstream NVT NT36672A patch describes chip-ID/wake-type differences and regulator handling: https://lists.openwall.net/linux-kernel/2024/05/24/683
- Upstream FTS FT5452/FT8719 compatible additions: https://marc.info/?l=linux-kernel&m=171630005128092&w=2
- Beryllium variant identification notes: https://pocketblue.github.io/devices/xiaomi-beryllium/


## User-defined touchscreen implementation priority — 2026-12-16

The user corrected the engineering priority to **NVT 100% (mandatory baseline), FT8719 60% (first FTS alternative), FT5452 40% (second FTS alternative)**. These values represent implementation priority, not verified user-population statistics.

The current source evidence makes NVT the first unresolved integration task:
- The ROM/vendor FDT compatible is `novatek,NVT-ts`; target generic NT36xxx OF matching currently accepts only `novatek,nt36525`.
- Target generic NT36xxx requests `reset-gpios`, while the current board DTS uses singular `reset-gpio`.
- Target generic NT36xxx requests `vdd` and `vio`; the vendor NVT path has a different supply/panel-rail contract. A compatible alias alone would not close power sequencing.
- The 4.9 vendor NVT driver matches the ROM string and includes vendor-specific gesture/display handling, but its notifier and panel reset-skip dependencies must be adapted to target 5.10 before enabling those features.

FTS source clarification:
- Aozora 4.9.337's flash Makefile includes both FT8719 and FT5452 upgrade objects; its config selects FT8719. This is the preferred device-specific firmware-selection reference.
- Akedore-neo 5.4.302's composite Makefile selects FT3518 upgrade code despite the inspected FT8719 config define. Do not assume this 5.4 flash object selection supports FT8719.
- Build #205 only proves that the generic EDT object with FT5452/FT8719 match data compiles. It does not prove support for the ROM's `focaltech,focal` compatible or the Xiaomi vendor FTS implementation.

**Next action:** complete NVT DT/power/API reconciliation first, then port and compile FT8719 as an optional independent path, then FT5452. No production DTS node should be enabled without exact panel/controller identification. No DT2W/DT2S runtime claim is made.
