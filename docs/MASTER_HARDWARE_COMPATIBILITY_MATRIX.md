# SynThink 5.10 — master hardware and ROM compatibility matrix

Last verified: 2026-12-16 (source audit 49685567711 PASS; QMP and secure-buffer audits expanded)  
Target: POCO F1 (Beryllium), Linux 5.10.3, Arrosos13 Android ROM whose vendor baseline is Linux 4.9.  
Rule: a source audit or successful CI build is not a physical boot or hardware-function test.

## Evidence levels

- **PASS — source/build audit:** the named static or CI check passed.
- **PARTIAL:** some required components exist, but the complete vendor/ROM contract is not met.
- **BLOCKED:** a known dependency, ABI, board fact, firmware, or runtime check is unresolved.
- **NOT STARTED:** no implementation has been merged into the target kernel.
- **NOT TESTED:** requires the physical POCO F1 and exact ROM build.

## Current verified checkpoints

| Check | Result | Evidence / limitation |
|---|---|---|
| Pinned Linux 5.10.3 source completeness | PASS | Source audit #393, run 49681428282, commit bf7155bf252ee0403a7ce0c6db9e017af80dfc29; pinned source, GPU/Android ABI audit, AnyKernel3 template and build scripts validated. |
| SynThink 5.4.302 reference retrieval | PASS | Reference audit #3, run 49681428281; release assets, source ZIP CRC, source inventory and boot-image headers checked. 5.4 is reference-only because user reports persistent stutter and non-responsive FTS. |
| Linux 5.10 baseline build | PASS (compile only) | Build #177 run 49677565089 and #180 run 49677600669 passed. #180 generated DTB confirms XBL reservation 0x85d00000 + 0x200000. No physical boot claim. |
| KGSL/SDE source and ABI inventory | PASS (audit only) | KGSL audit #107, run 49655201004; 4.9 ROM, 5.4 Beryllium donor and 5.10 same-major reference compared. No KGSL/SDE code imported into target. |
| QMP/AOP transport | AUDIT COMPLETE / NOT INTEGRATED | ROM 4.9 DTS has `qcom,qmp-mbox` AOP node at 0x0c300000, IRQ 389; target 5.10 lacks `MSM_QMP` and the node. No driver/DT patch yet. |
| Secure-buffer SCM API | AUDIT COMPLETE / NOT INTEGRATED | Donor SG-table batch assignment uses `qcom_scm_assign_mem_regions`; target exposes only contiguous `qcom_scm_assign_mem`. Not drop-in compatible. |
| BakaSU v4.2.0-rc3 provenance | PASS (source identification) | Tag resolves to commit 239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb. Non-GKI route is Manual Hook; no code integrated. |
| Arrosos13 boot/runtime | NOT TESTED | No physical boot, boot log, mount test, touch test or hardware test has been performed. |

## Hardware and software subsystem matrix

| Subsystem | Current target state | Required work / gate |
|---|---|---|
| Boot chain / DTB | PARTIAL | XBL range corrected and verified in generated DTB. Reconcile all reserved-memory carveouts, actual board revision/FDT selection, splash/ramdump/ramoops, modem/RMTFS and DTBO overlays. |
| System partition / ext4 | PARTIAL | ext4/UFS support selected in config and ROM fstab identifies ext4 first-stage mounts. Still need exact ROM boot-chain compatibility, first-stage mount and on-device ext4 verification. Keep ext4 first; no EROFS expansion yet. |
| UFS / ICE / fscrypt | PARTIAL | UFS host/PHY and ext4/inline-encryption config exist. Link startup, ICE keyslot behavior, block enumeration, fscrypt, suspend/resume and mount path remain untested. |
| Android vendor ABI | BLOCKED | ROM uses Qualcomm downstream interfaces. Compare every vendor ioctl, struct layout, exported symbol, binder/ashmem/sync/fence, ION and module ABI. A generic upstream equivalent is not automatically ABI-compatible. |
| GPU Adreno 630 / KGSL | NOT STARTED | Current target has DRM MSM but no KGSL. ROM userspace expects KGSL. Port minimal A6xx KGSL only after clock/QMP, IOMMU/SMMU, DMA-BUF/legacy ION, firmware ZAP, SCM/PAS, OPP/devfreq, thermal and secure-memory dependencies close. |
| Display / SDE / DSI | PARTIAL / BLOCKED | Mainline DRM/MSM DPU and DSI are selected, but ROM expects Qualcomm SDE/KGSL vendor stack. Decide and validate a single coherent graphics ABI. Do not bind DRM and KGSL/SDE simultaneously to the same hardware without an explicit design. |
| FocalTech FTS FT8719 | NOT STARTED | Donor source exists and matches the ROM compatible, but notifier bridge, firmware, reset/IRQ, regulator, pinctrl, panel variant and suspend/resume must be ported and validated. |
| Novatek NVT | PARTIAL | Generic NT36xxx is built-in and generated DTB has a candidate compatible. It is not proof of the physical chip or full vendor NVT behavior. Confirm chip/panel and firmware before enabling vendor update paths. |
| CPUFreq / CPU idle / scheduler | PARTIAL | CPUFreq and schedutil are selected. Validate SDM845 OPP tables, cpuidle, thermal pressure, frequency transitions, hotplug, energy model and sustained workloads. Avoid blind tuning. |
| Memory management / LMK / MGLRU | BLOCKED | No accepted LMK/MGLRU integration yet. First audit ROM userspace expectations, PSI, reclaim, lowmemorykiller ABI, zRAM, swap, compaction and Android cgroups. Backport MGLRU only from a compatible 5.10/ACK base with dependency closure. |
| Stutter / latency | NOT TESTED | Build a repeatable baseline and measure frame pacing, scheduler latency, reclaim stalls, storage latency, GPU fences, thermal throttling and touch latency. No tuning claims from config alone. |
| Thermal / cooling | PARTIAL | Generic Qualcomm TSENS/thermal support selected. Need map every ROM thermal zone, cooling device, trip point, CPU/GPU cooling, PMIC sensor and vendor thermal policy. Never stub safety-critical thermal functions. |
| USB / OTG / transfer | PARTIAL / BLOCKED | DWC3 and Qualcomm PHY nodes exist, but current config lacks DWC3 host and dual-role options. Audit extcon/Type-C/role-switch, gadget, host, OTG, USB-PD and cable role behavior. |
| Charging / battery | BLOCKED | ROM uses vendor charger/PMIC paths; target's current generic USB/PHY selection is insufficient. Audit PMIC charger, SMB1355/parallel charging, fuel gauge, battery thermal, USB current/voltage limits and power-supply ABI. |
| Camera | NOT STARTED | ROM DT has Qualcomm camera sensor/CSIPHY/CCI stack; target DTB lacks these vendor camera nodes. Need sensor inventory, EEPROM, actuator, CSID/ISP/VFE, IOMMU, regulators, clocks, firmware and vendor ABI. |
| Audio | NOT STARTED | Audit WCD codec, machine driver, DSP/ADSP, APR/GLINK, routing, calibration and firmware. Preserve ROM audio HAL ABI. |
| Modem / remoteproc / GLINK | NOT STARTED | Audit modem/ADSP/CDSP remoteproc, PIL/SCM, GLINK/RPMSG, shared memory and reserved regions; no firmware/partition writes. |
| Sensors / haptics / NFC | NOT STARTED | Inventory exact board devices, buses, IRQs, regulators, firmware and userspace ABI. |
| Root — BakaSU/ReSukiSU | NOT INTEGRATED | Exact v4.2.0-rc3 pinned. Use built-in KSU + Manual Hook for this non-GKI target; tracepoint hook is GKI2-only. Audit all hook prototypes and compat paths before patching. |
| Root — Magisk | NOT TESTED | Separate boot ramdisk/install path. Validate independently from BakaSU; do not claim simultaneous or interchangeable support. |
| SUSFS | NOT STARTED | Optional separate backport from a compatible 5.10 branch; do not enable as part of initial BakaSU base. |
| Kernel modules | BLOCKED | Build #180 reports zero loadable modules. Decide built-in versus modules per vendor dependency; produce and validate module set, vermagic, symbols, signing/loading and install path where required. |
| Recovery / rollback | NOT TESTED | Preserve original boot/recovery images, verify partition geometry and provide a tested recovery route before any flash. |

## Source strategy

Do not use a single donor kernel as the authority for every subsystem.

1. Linux stable and Android Common Kernel 5.10: core fixes and Android-specific kernel interfaces.
2. Qualcomm downstream / CodeAurora-derived trees: SDM845 clock, power, display, GPU, camera, audio, USB and remoteproc implementations.
3. POCO F1 Beryllium Linux 4.9 sources: hardware-specific DTS, panel, firmware, GPIO, regulator and vendor ABI baseline.
4. Beryllium 5.4/5.10 donors: compare API distance and tested hardware-specific implementations, not their entire defconfig or tuning.
5. Upstream subsystem trees: use maintainer-reviewed implementations where they fit the pinned 5.10 base.

For every imported patch: record exact source URL, commit, license, files changed, target API delta, Kconfig/Kbuild closure, DTS bindings, firmware needs, build result and runtime test. Never use fake-success stubs for clocks, secure memory, IOMMU, thermal, charger, camera or display paths.

## Implementation sequence / exit gates

1. **Boot foundation:** reconcile all reserved memory and board FDT; prove UFS + ext4 first-stage mount on exact ROM.
2. **Android ABI foundation:** binder/ashmem/sync/fence, ION/DMA-BUF and vendor-facing interfaces.
3. **GPU/display:** close KGSL provider dependencies, build minimal A630 KGSL separately, then SDE/DSI compatibility decision.
4. **Touch:** identify actual panel/controller and port FTS + NVT with firmware and notifier handling.
5. **Power and performance:** CPUFreq/idle, thermal, memory reclaim/LMK/zRAM, GPU devfreq and I/O; benchmark each change.
6. **Peripheral stacks:** USB/OTG/charging, camera, audio, modem/remoteproc and sensors.
7. **Root:** integrate BakaSU Manual Hook in a separate revertible patch series; test Magisk separately.
8. **Final validation:** clean build, DTB/overlay checks, ABI tests, module inventory, boot logs, ext4 mount, touch/display/GPU, camera/audio, USB data/OTG/charging, thermal and sustained-load tests.

## Non-negotiable release criteria

- Source audit PASS and reproducible build PASS are necessary but not sufficient.
- No subsystem is marked working without a test result on the actual POCO F1 and exact Arrosos13 build.
- Keep a known-good baseline and separate revertible patches for each subsystem.
- Keep Image.gz packaging/flash deferred until the user explicitly asks; current work is source, audit and build-framework preparation.
- Do not flash modem, bootloader, firmware or vendor partitions as part of kernel bring-up.


## Latest source audit and provider blockers — 2026-12-16

- Source audit [49685567711](https://github.com/synarwars/SynThink-5.10/actions/runs/49685567711) passed all 9 steps on branch `work/full-source-bootstrap`, commit `fffde5f4f452c07f84b553a3536f841a81e3a710`. This is a framework/source audit, not a complete kernel build or device boot.
- QMP/AOP source and DT comparison is complete. Implementation is not started; the ROM node shape is known, but the target kernel lacks the matching mailbox controller and runtime firmware/IRQ behavior remains untested.
- Secure-buffer source/API comparison is complete. Implementation is not started because target SCM API does not support donor SG-region batch semantics without a real provider backport.
- LZ4 v1.11.1 host CLI audit remains PASS; kernel in-tree codec remains unchanged.
- BakaSU v4.2.0-rc3 remains a planned Manual Hook integration only; not yet integrated or tested.


## Evidence corrections and latest CI — 2026-12-16

This section supersedes stale rows above where they conflict with the current branch evidence.

### AOSS/QMP distinction

The target Linux 5.10 source does contain qcom,sdm845-aoss-qmp and an active qcom_aoss.c driver. It maps message RAM 0x0c300000/0x100000, uses &apss_shared mailbox channel 0 as its doorbell, requests GIC SPI 389, negotiates protocol v1, and provides QDSS clock, power-domain and cooling services. What is missing from the target is the donor 5.4 MSM_QMP mailbox-controller / struct qmp_pkt provider expected by the donor A6xx GMU. Therefore the accurate status is **AOSS QMP present; donor GMU packet API not yet bridged; KGSL blocked**. Do not describe the entire AOSS QMP node/driver as absent and do not add a second owner of the same message RAM/IRQ.

### BakaSU status

BakaSU v4.2.0-rc3 is no longer merely planned. It is pinned as a submodule and prepared as built-in KSU Manual Hook. Full build run [49688813856](https://github.com/synarwars/SynThink-5.10/actions/runs/49688813856) succeeded; the log confirms BakaSU objects in drivers/kernelsu/built-in.a and successful vmlinux link plus DTB output. The source/framework audit [49693535111](https://github.com/synarwars/SynThink-5.10/actions/runs/49693535111) also passed. Manager handshake, su grants, module operations and physical device behavior remain NOT TESTED. Magisk remains a separate ramdisk/boot-image path and is NOT TESTED.

### Latest framework source audit

Run [49693535111](https://github.com/synarwars/SynThink-5.10/actions/runs/49693535111) completed SUCCESS on framework commit e25cffe84cbd31a718324c895e02e0b618bfcedc. It validated pinned Linux 5.10 source, BakaSU preparation/Manual Hook checks, GPU and Android ABI source audit, AnyKernel3 template and build scripts/source manifest. This is a source audit, not a new kernel build or physical boot.


## Android memory pressure and zRAM audit — 2026-12-16

The pinned 5.10 Beryllium defconfig already enables PSI, memory cgroups, MEMCG_SWAP, Binder/BinderFS, UCLAMP and Energy Model; the successful full-build log confirms these resolved settings. It does not enable ZSMALLOC or ZRAM. The Beryllium 5.4 donor defconfig enables both, which is a useful device-specific precedent but not a reason to copy its full scheduler/tuning config.

The target does not contain the legacy staging Android lowmemorykiller driver. For Android 13, keep the userspace lmkd + PSI/memcg model rather than importing an old kernel LMK that could duplicate userspace process killing. zRAM is a separate compressed swap block device and can be provided by the standard 5.10 ZRAM/ZSMALLOC implementation.

A minimal build-script overlay now enables built-in ZSMALLOC and ZRAM after beryllium_defconfig, runs olddefconfig, and fail-closes unless SWAP, PSI, MEMCG, MEMCG_SWAP, ZSMALLOC, ZRAM and CRYPTO_LZ4 resolve to y. This only makes /dev/zram0 available; it does not configure swap size, swappiness, compression algorithm or activation policy. Those remain userspace/device-specific and must be tested before tuning.

Acceptance status: source/config rationale PASS; new CI build pending; zRAM runtime and memory-pressure/stutter benchmarks NOT TESTED. Do not import legacy LMK or MGLRU until its exact Android 13 userspace ABI and 5.10 dependency closure are separately audited.


## Build #189 direct FDT evidence — 2026-12-16

Build #189 generated DTB was compared directly with the Arrosos13 MP v2.1 FDT. Board/MSM IDs match statically. XBL range matches; overall reserved-memory remains blocked by removed-region endpoint, splash, ramoops, ramdump framebuffer and RMTFS differences.

Vendor ABI blockers are confirmed: ROM has KGSL/GMU/SDE and vendor DSI compatibles; Build #189 has DRM/MSM Adreno/DPU. ROM has vendor IPA, camera sensor/CSIPHY/CCI and MSM VIDC; Build #189 uses alternate SDM845 bindings or lacks those nodes. ROM AOP QMP is `qcom,qmp-mbox`; target has `qcom,sdm845-aoss-qmp`, whose shared-memory/IRQ ownership cannot be duplicated. ROM touch nodes are NVT + FTS; Build #189 has a different Novatek compatible and no FTS. These are source/DTB findings, not runtime tests.

BakaSU Manual Hook is built-in in Build #189 and expected handler symbols are present in vmlinux. Manager handshake and actual root behavior remain NOT TESTED. Magisk remains a separate untested boot/ramdisk integration.


## Latest checkpoint — 2026-12-16 03:22 UTC

- Source Audit #491 (run 49708318268) passed on branch commit `5aaed1f4a491fa56cd8dd059098a292c73d22996`. This validates source completeness, BakaSU Manual Hook preparation/config checks, GPU/Android ABI inventory, AnyKernel3 and build scripts. It does not establish a successful compile or boot.
- Build #201 (run 49708318244) on the same commit is still compiling `vmlinux` and the Beryllium DTB. Checkout, source-pin validation, host dependencies and toolchain checks passed; compile/config/DTB/artifact steps have not completed at this checkpoint.
- LLD normalizer has passed patch-application and reached kernel compilation in CI. Do not mark it fully verified until the build exits successfully and its config/artifact checks complete.
- Touchscreen: upstream generic `edt-ft5x06` patch supports `focaltech,ft5452` (5 points) and `focaltech,ft8719` (10 points). The upstream patch identifies FT8719 as the POCO F1 EBBG variant and FT5452 on Shift6mq. For Beryllium, FT8719 is the plausible optional path only when EBBG hardware is confirmed; FT5452 remains generic driver support, not confirmed Beryllium hardware. Legacy `focaltech,focal` and donor `focaltech,fts_ts` are separate vendor bindings. No FTS code/DTS change has been applied yet.
- BakaSU v4.2.0-rc3 source preparation and Manual Hook Kconfig/Kbuild audit pass; runtime manager handshake and root behavior remain untested. Magisk remains a separate untested ramdisk integration.
- LZ4 v1.11.1 host CLI build/round-trip audit passed; Linux 5.10 in-tree kernel LZ4 remains unchanged.
- Physical Arrosos13 boot and all subsystem tests remain NOT TESTED. KGSL/SDE, QMP/AOP, secure memory, ION/SMMU, camera, USB role/charging, thermal and Android memory/reclaim remain blocked or partial. `Image.gz` remains deferred.
