# SynThink 5.10 — subsystem boot-readiness matrix

Date: 2026-12-16
Target: POCO F1 / Beryllium / SDM845
ROM goal: Arrosos13 Android 13 userspace with existing Linux 4.9.337 vendor baseline
Build source: pinned Linux 5.10 tree at 8675b51ec28a3feafed4e230dd9f62f11b3d8903
Branch: work/full-source-bootstrap

Status meanings:
- PASS (source/build): static source or compile check passed; not hardware validation.
- PARTIAL: foundation exists, integration/runtime proof incomplete.
- BLOCKED: critical required implementation or ABI missing.
- OPEN: exact ROM/device artifact or test evidence is not available.

| Subsystem | Current evidence | Status | Remaining gate |
|---|---|---|---|
| Kernel source/build | Build #214 linked vmlinux and generated Beryllium DTB; Source Audit #580 passed. | PASS (source/build) | New DTB audit CI #216 must complete. |
| ROM boot chain | DTB root IDs match Beryllium MP v2.1 reference (MSM ID 0x141/0x20001, board ID 0x45/0). Candidate boot header v1 + 21 appended DTBs. | OPEN | Obtain exact Arrosos13 boot.img, selected FDT/DTBO, bootloader version, cmdline, ramdisk, AVB and partition layout. |
| Reserved memory | 20 ranges parsed from Build #214 DTB, including TZ, ADSP, WLAN MSA, MPSS and RMTFS. | OPEN | Diff against the actual Arrosos13 selected FDT and firmware ownership; inspect overlaps and SMMU mappings. |
| BakaSU | CONFIG_KSU=y and CONFIG_KSU_MANUAL_HOOK=y; BakaSU objects archived into drivers/kernelsu/built-in.a and linked into vmlinux. | PASS (compile only) | Manager handshake, root grant, module mount, SELinux and reboot persistence tests. |
| Magisk | No boot/ramdisk integration test has been run. | OPEN | Test separately against exact Arrosos13 boot header/ramdisk; verify Magisk and BakaSU coexistence or document separate variants. |
| Touch NVT | nt36xxx.o compiles; generated DTB uses novatek,nt36672a. Known ROM vendor FDT candidate uses novatek,NVT-ts. | PARTIAL | Exact IC/panel ID, compatible, firmware, regulators, reset/IRQ, suspend/resume, gesture parser and wake IRQ. |
| Touch FTS | CONFIG_TOUCHSCREEN_EDT_FT5X06=y; vmlinux contains focaltech,ft8719 and focaltech,ft5452 match strings, but current DTB has no FTS node. | PARTIAL | FT8719 priority 60%; FT5452 priority 40%; prove actual IC, vendor firmware/pramboot, rails, IRQ and panel binding. No gesture strings found in vmlinux. |
| DT2W / DT2S | No runtime gesture test or complete gesture path accepted for NVT or FTS. | BLOCKED | Implement gesture packet parsing + IRQ wake + input event + display policy and test suspend/resume. |
| Display | DRM/MSM and SDM845 display nodes exist. | PARTIAL | Compare panel/DSI, DPU, backlight, splash framebuffer handoff, SDE/HWC/gralloc vendor ABI. |
| GPU Adreno 630 | DRM/MSM present; KGSL Kconfig/source absent. GMU/ZAP/SMMU/secure memory dependencies not closed. | BLOCKED | Port/validate KGSL 5.10 vendor ABI, GMU, SMMU context banks, QMP/AOP, clocks, secure VMID/buffers, firmware, ION and SDE/HWC. |
| CPU/performance | CPUFreq/schedutil and devfreq governors enabled. | PARTIAL | Compare OPP tables, CPR/clock providers, CPU idle, scheduler tuning, thermal caps, boost and sustained-load/stutter tests. |
| Memory/storage | PSI, MEMCG, zRAM/zsmalloc, ext4/F2FS and LZ4 codec enabled. | PARTIAL | Compare RAM/reserved map, CMA, swap policy, reclaim, low-memory killer/vendor userspace, UFS, encryption and fsck/mount. |
| LZ4 1.11.1 | Kernel lib/lz4 not replaced; host v1.11.1 CLI/round-trip checks passed previously. | OPEN | Safe 5.10 caller/API backport, decompressor/zRAM/F2FS/EROFS compatibility, KUnit/fuzz and boot tests. |
| Thermal | Thermal framework, QCOM TSENS and cooling frameworks enabled. | PARTIAL | Vendor sensor calibration, trip points, PMIC/BCL thermal, skin/battery sensors, shutdown and throttling tests. |
| USB/data | DWC3/QCOM, gadget/configfs, role switch, Type-C/TCPM and USB storage enabled. | PARTIAL | Exact PHY/TCPC/extcon/role wiring, VBUS, host/device, MTP/ADB, fastboot, high-speed transfer, suspend/resume and OTG. |
| Charging/battery | PMIC SPMI/regulators and generic power_supply exist; dedicated charger/fuel-gauge driver not found in resolved config. | BLOCKED | Identify exact PMIC/charger/gauge from Arrosos13 DTS and vendor source; port driver, thermal limits and charge policy. |
| Camera | Generic V4L2 framework and some camera-related DT nodes exist; Qualcomm ISP/ICP/CSIPHY/CSID/CCI/VFE stack not found in resolved config. | BLOCKED | Port matching camera stack, sensors, EEPROM/actuator/flash, firmware and vendor HAL ABI. |
| Audio | Not yet fully audited against Arrosos13 DSP/codec/machine driver and firmware. | OPEN | Audit ASoC, APR/ADSP, codecs, routing, headset/mic, DSP firmware and audio HAL. |
| Wi-Fi/Bluetooth/GNSS | Not yet fully audited against exact ROM firmware and vendor interfaces. | OPEN | Audit WLAN/BT chip, firmware, QMI/QCA interfaces, GNSS, power sequencing and suspend/resume. |
| Sensors/fingerprint/IR | Not yet fully audited. | OPEN | Inventory exact devices, buses, firmware, input/HAL interfaces and wake behavior. |

## User-requested priorities

- NVT: 100% project priority.
- FT8719: 60% project priority.
- FT5452: 40% project priority.
- Both NVT and FTS must eventually support DT2W/DT2S, but neither gesture path is accepted until it has complete IRQ-wake and suspend/resume evidence.
- Magisk and BakaSU/ReSukiSU support must be verified separately; successful KSU object compilation is not a runtime root test.
- LZ4 v1.11.1 is not to be force-copied into kernel 5.10; API/caller compatibility must be preserved.

## Current acceptance decision

The source-stage build is real and repeatable, but the kernel is NOT ready to flash or claim safe boot. The critical blockers are exact Arrosos13 boot/FDT/reserved-memory comparison, KGSL/display ABI, camera, charging, panel-specific touch/gestures, and runtime root validation. Image.gz and boot-image repacking remain deferred.
