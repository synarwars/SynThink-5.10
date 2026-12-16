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
| Touch NVT | Active panel identified by saved 5.4.302 device log as NT36672 E10, TP vendor 0x46, HW1/HW2. Vendor DTS requires novatek,NVT-ts, vddio/LAB/IBB, GPIO31 IRQ and GPIO32 reset; target generic driver/DTB does not match the full contract. | PARTIAL | Vendor firmware hw01/hw02 is missing in saved log; gesture mode reports invalid ID 31. Port vendor parser/firmware selection, rails and display notifier; obtain firmware and validate IRQ wake. |
| Touch FTS | Optional vendor node focaltech,focal at I2C 0x38 shares GPIO31/32 and vddio/LAB/IBB with NVT. 5.4 donor has FTS gesture source and FT8719 firmware/pramboot; FT5452 updater source but no dedicated firmware blob. | PARTIAL | FT8719 priority 60%; FT5452 priority 40%; FTS driver init appears in saved log but no probe. Keep as alternate panel; verify actual IC, firmware/pramboot, rails and gesture path. |
| DT2W / DT2S | No runtime gesture test or complete gesture path accepted for NVT or FTS. | BLOCKED | Implement gesture packet parsing + IRQ wake + input event + display policy and test suspend/resume. |
| Display | DRM/MSM and SDM845 display nodes exist. | PARTIAL | Compare panel/DSI, DPU, backlight, splash framebuffer handoff, SDE/HWC/gralloc vendor ABI. |
| GPU Adreno 630 | Target 5.10.3 has DRM/MSM but no KGSL. 5.4.302 donor has KGSL A6xx/GMU plus techpack/display (328 paths). | BLOCKED | Port KGSL + SDE/DSI as a coupled vendor-HAL stack; close SMMU, QMP/AOP, clocks, secure VMID/buffers, ZAP firmware, ION and HWC ABI. |
| CPU/performance | CPUFreq/schedutil and devfreq governors enabled. | PARTIAL | Compare OPP tables, CPR/clock providers, CPU idle, scheduler tuning, thermal caps, boost and sustained-load/stutter tests. |
| Memory/storage | PSI, MEMCG, zRAM/zsmalloc, ext4/F2FS and LZ4 codec enabled. | PARTIAL | Compare RAM/reserved map, CMA, swap policy, reclaim, low-memory killer/vendor userspace, UFS, encryption and fsck/mount. |
| LZ4 1.11.1 | Kernel lib/lz4 not replaced; host v1.11.1 CLI/round-trip checks passed previously. | OPEN | Safe 5.10 caller/API backport, decompressor/zRAM/F2FS/EROFS compatibility, KUnit/fuzz and boot tests. |
| Thermal | Thermal framework, QCOM TSENS and cooling frameworks enabled. | PARTIAL | Vendor sensor calibration, trip points, PMIC/BCL thermal, skin/battery sensors, shutdown and throttling tests. |
| USB/data | DWC3/QCOM, gadget/configfs, role switch, Type-C/TCPM and USB storage enabled. | PARTIAL | Exact PHY/TCPC/extcon/role wiring, VBUS, host/device, MTP/ADB, fastboot, high-speed transfer, suspend/resume and OTG. |
| Charging/battery | Target 5.10.3 lacks QPNP SMB2, FG Gen3 and SMB1355. 5.4.302 donor has all three plus E10 ATL/COS battery profiles; saved log reports QCOM-BATT callback -22. | BLOCKED | Port charger/FG/profile/USB-role as one stack and investigate callback -22, charging, battery reporting and thermal limits. |
| Camera | Target 5.10.3 has generic V4L2 but no camera-sdm845 techpack. 5.4.302 donor has 409 camera paths; saved log shows CAMERA_ICP.elf load. | BLOCKED | Port camera-sdm845, exact sensors/EEPROM/actuator/flash, firmware and vendor HAL ABI. |
| Audio | Target 5.10.3 lacks the 5.4.302 vendor techpack/audio stack (477 paths). | BLOCKED | Port Beryllium ASoC/machine/codec, DSP firmware, routing, TAS2559/amp and audio HAL ABI. |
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
\n\nSee VENDOR_DONOR_4.9_5.4_AUDIT.md for pinned source repositories, panel wiring, donor firmware inventory and subsystem port sequence.\n
## Build #215 refresh — 2026-12-16

Build #215 (commit 470ed0786988129aba388d250110031e172b90f9) completed successfully through vmlinux link, Beryllium DTB generation, config/DTB checks and the new DTB audit. Full detail and artifact hashes: BUILD_215_VERIFIED_SOURCE_DTB_AUDIT.md.

The DTB audit confirms Beryllium/SDM845 root, Adreno 630.2 node, 20 reserved-memory children, NVT node and DSI panel. It also explicitly warns that the generated NVT compatible is novatek,nt36672a (not novatek,NVT-ts) and that no FTS-compatible node exists. Do not enable/alias an FTS controller until the exact Arrosos13 selected FDT and panel ID are available.

Gesture source review: NVT suspend currently disables IRQ, writes ENTER_SLEEP and asserts reset; no double-tap gesture parsing or IRQ-wake path was found. EDT FT5x06 only bypasses suspend when device_may_wakeup() is true; the inspected path does not parse gesture packets or arm IRQ wake. Therefore NVT/FTS DT2W and DT2S remain BLOCKED, not supported.

Update status:
- Source compile/link + generated DTB audit: PASS.
- BakaSU Manual Hook: compile/source audit PASS; runtime root not tested.
- Magisk: not tested.
- NVT/FTS gesture support: BLOCKED.
- KGSL, camera ISP, charger/fuel gauge: BLOCKED.
- ROM 4.9 boot compatibility: NOT PROVEN; exact Arrosos13 boot.img and live FDT still required.
- Image.gz and repack: deferred.

## NVT E10 donor port analysis — 2026-12-16

Pinned Linux 4.9.337 P0 DTS and Linux 5.4.302 donor confirm the E10 panel wiring: NVT at I2C 0x62, compatible novatek,NVT-ts, vddio/LAB/IBB rails, GPIO32 reset, GPIO31 IRQ, TP vendor 0x46, hardware revisions 1/2, and revision-specific firmware names. The same DTS contains an alternate FocalTech node at 0x38 sharing GPIO31/GPIO32 and supply rails; only one controller may be active for a given panel variant.

The 5.4 NVT donor implements firmware update, revision-based config, gesture parser, host command 0x13 and enable_irq_wake. However it depends on vendor DRM notifier headers and touch-common interfaces missing from the pinned 5.10 target, uses legacy global state/resource handling, and the inspected resume path did not show a balancing disable_irq_wake. The saved device logs report missing NVT firmware and invalid gesture_id 31. Do not import the donor wholesale or claim DT2W works.

Detailed port blockers and staged plan: NVT_E10_PORT_STAGE_AUDIT.md. NVT implementation is still NOT PORTED; DT2W/DT2S remain BLOCKED.


## Build #217 touch-source review — 2026-12-16

Build #217 and its structural DTB audit passed, but a source-level review tightened the touchscreen status:

- NVT: target generic NT36xxx has no complete gesture packet parser or IRQ-wake lifecycle. The 5.4 donor sends 0x13 and enables IRQ wake, but its inspected resume path does not balance this with disable_irq_wake(); donor code cannot be copied unchanged.
- FTS: target generic EDT driver has only a match-data alias patch for FT5452/FT8719. This is not the Xiaomi FocalTech vendor driver and does not provide its E10 firmware/pramboot, flash updater, charger integration or gesture parser.
- The 5.4 FTS donor does contain gesture parsing and balanced IRQ-wake helpers, but gesture defaults disabled and the driver depends on the vendor DRM panel notifier and global state.
- The active upstream Beryllium variants are panel-specific: Tianma/NT36672A/NVT versus EBBG/FT8719/FTS. Current generated DTB is the Tianma/NVT variant; absence of FTS node is expected for that variant, not a build failure.
- FT5452 must remain an independently identified controller path; do not reuse FT8719 firmware or panel assumptions.

The new CI static audit tools/audit_touchscreen_wake_paths.py reports these gaps in every source-stage build. DT2W and DT2S remain BLOCKED; see TOUCHSCREEN_PANEL_AUDIT.md and NVT_E10_PORT_STAGE_AUDIT.md.


## CI verification update — 2026-12-16

- Source Audit #611 (run 49730014074) on commit 77690973c55622c98306bfd4cce066c0a5699618: PASS, all steps.
- Build #218 (run 49730014018) on the same commit: still compiling vmlinux/DTB at the time of this update; final result and touchscreen wake JSON not yet available.
- No subsystem runtime status changes. NVT/FTS gesture paths, KGSL, camera, charging and ROM boot compatibility remain blocked/open as described above.
