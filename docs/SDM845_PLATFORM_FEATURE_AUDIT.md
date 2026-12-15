# SDM845 platform feature audit and integration roadmap

## Objective and guardrails

Bring SynThink Linux 5.10 up on POCO F1 (beryllium) with ROMs whose shipped kernel is Linux 4.9. The first boot target remains system ext4. CPU, GPU, thermal and peripheral work must not destabilize that boot path.

This is an audit plan, not a claim that every feature is currently enabled or working. Every item must be checked against the pinned kernel commit, generated Build #26 config, beryllium DTS, ROM 4.9 interfaces and physical-device logs before being marked complete.

## Current evidence

- Source audit #27: run 49620903487, commit 3e5697d93201e526f2e561b063f4d651d4ef3488 — SUCCESS. It checks pinned source/submodules, required source paths, scripts, manifest and KVM patch dry-run. It does not validate the ROM image or prove device boot.
- Build #26: run 49617678203, commit 26040e473efb18c7c635b990f8a4dfa6be2d9fac — SUCCESS. It produced Image.gz and the beryllium DTB with generated config. This is a baseline artifact, not a boot test.
- ROM profile: ArrowOS Extended Android 13 (22 June 2025) is only a user-supplied reference. The 34.7 MB release asset has not been inspected and is not established as a complete ROM package.
- Physical boot on POCO F1: NOT TESTED.

## Integration order

### Stage 0 — ROM and boot-chain evidence (blocking)

- Identify exact installed ROM, build fingerprint/date and uname -a.
- Obtain complete ROM package or extracted boot.img, dtbo.img, vbmeta.img (if present), vendor image/tree and partition metadata.
- Extract active vendor fstab and first-stage init rc files; map system/system_ext/vendor logical or physical partitions and confirm actual filesystem type.
- Inspect boot header, page size, offsets, cmdline, bootconfig, ramdisk compression and DTB/DTBO placement.
- Inventory vendor modules, modules.load, firmware and symbol dependencies. Linux 4.9 binary modules must not be assumed compatible with 5.10.
- Record original boot image and a tested rollback path before any flash.
- Acceptance: exact ROM profile complete; ext4 and first-stage mount dependencies identified. No flash package before this gate.

### Stage 1 — CPU frequency, idle and power

Audit first, do not tune blindly:
- CPU topology and OPP tables for all eight Kryo 385 cores (little/big clusters).
- cpufreq driver and policy registration; verify supported frequencies/voltage interfaces and firmware dependencies.
- cpuidle states, PSCI suspend/resume and scheduler capacity/energy model.
- CPU cooling-device linkage to thermal zones and frequency caps.
- Qualcomm RPMh, power domains, clocks, regulators and interconnect dependencies.
- Compare the 5.10 DTS and driver bindings with the actual beryllium 4.9 device tree/vendor expectations.

Acceptance: all cores online, valid frequency tables, idle/suspend/resume stable, no thermal safety regression. Only then consider governor defaults or optional tuning.

### Stage 2 — Thermal and sensors (safety-critical)

Audit:
- TSENS sensor driver and sensor channels; PMIC thermal/ADC sensors where used.
- Thermal framework, thermal zones, trips, polling, cooling maps and CPU/GPU cooling devices.
- Qualcomm thermal-engine userspace/vendor integration and expected sysfs nodes.
- Battery/charging temperature reporting and shutdown/skin/SoC safety limits.
- Verify DTS sensor phandles and trips against the actual board/ROM.

Acceptance: sensor values are plausible and stable, trips throttle correctly under controlled load, charging and suspend thermal behavior is safe. Do not disable thermal protection, raise trip limits or add aggressive OC/UV.

### Stage 3 — GPU / display

Audit:
- Adreno 630 KGSL driver path used by this kernel tree and required GPU firmware.
- GMU, OPP, regulators, power domains, clocks, IOMMU/SMMU and memory/interconnect bandwidth.
- GPU devfreq/governor interfaces and thermal cooling linkage.
- Display stack, MDSS/DSI, panel and touch dependencies; distinguish GPU rendering from display bring-up.
- Android userspace/vendor blobs and kernel ioctl/sysfs ABI expectations.

Acceptance: KGSL probes without firmware/GMU errors, renderer initializes, display and touch work, GPU load scales and thermal throttling functions. Do not mix a GPU driver replacement with initial boot fixes.

### Stage 4 — Memory, storage and Android kernel interfaces

Audit separately:
- LMK/LMKD ownership and Android userspace interface; avoid conflicting kernel LMK and userspace lmkd policies.
- MGLRU applicability to this 5.10 tree and backport dependencies; measure before enabling.
- ZRAM, swap, reclaim, PSI and memory cgroup options.
- NTSYNC source compatibility and config/build tests; keep optional until baseline boot.
- LZ4 version/source provenance, kernel API compatibility and actual use-sites. Compression support is not proof every filesystem/image uses LZ4.
- ext4 first-stage mount, F2FS data if relevant, EROFS only as a later separate target.
- Device mapper targets and logical-partition/LP metadata first-stage mount path. CONFIG_BLK_DEV_DM=y alone is insufficient.

### Stage 5 — Remaining hardware and vendor ABI

Audit in dependency order:
- UFS/storage, USB, charging/PMIC, audio/LPASS, Wi-Fi/Bluetooth, modem/subsystems, camera and sensors.
- IOMMU, SMMU, interconnect, clocks, regulators, pinctrl, GPIO and power domains.
- Firmware loading paths, SELinux policy expectations, module signing/versioning and exported symbols.
- Preserve device-specific panel/touch variants and board revision differences.

Acceptance: each subsystem has probe logs, functional test and suspend/resume validation. Vendor 4.9 modules are rebuilt/ported for 5.10 where required; never bypass ABI checks.

## Required evidence format

For each feature record:
1. Pinned source file/driver and relevant commit.
2. Generated .config symbols and built-in/module state.
3. Beryllium DTS node, compatible string, phandles and status.
4. ROM 4.9 counterpart and vendor/userspace dependency.
5. Build log and artifact hash if code/config changes.
6. Device log (dmesg, sysfs, Android service state) and test result.
7. Status: NOT AUDITED, SOURCE FOUND, CONFIGURED, BUILT, DEVICE TESTED, PASS, FAIL.

## Change policy

- Keep each feature in an isolated patch/commit and update this document plus docs/DEVELOPMENT_STATUS.md.
- Never change multiple high-risk subsystems in one experiment.
- Keep the pinned kernel submodule immutable; use documented root-level patches only when necessary.
- Preserve stock thermal safety limits and recoverability.
- Do not call a feature working because its config symbol exists or the kernel compiles.
- No tuning/overclocking before baseline boot, sensor validation and throttling tests.


## Initial pinned-source inspection — 2026-12-15

Inspected the pinned Linux source directly at commit 8675b51ec28a3feafed4e230dd9f62f11b3d8903 (not a moving upstream branch):

- beryllium_defconfig selects CPU_IDLE, CPU_FREQ, THERMAL, CPU_THERMAL, DEVFREQ_THERMAL, DRM_MSM, SDM_GPUCC_845, INTERCONNECT_QCOM, INTERCONNECT_QCOM_OSM_L3 and INTERCONNECT_QCOM_SDM845. This establishes selected config options in the source defconfig, not runtime operation.
- The same defconfig inspection did not find an explicit KGSL config symbol among the matching options. The selected DRM_MSM path must not be assumed equivalent to the Android vendor KGSL ABI; inspect the exact driver tree and ROM userspace interface before deciding the GPU integration path.
- The beryllium DTS enables its GPU node. The shared sdm845.dtsi describes Adreno 630, GMU, GPU OPPs and the SMMU/interconnect dependencies.
- The shared sdm845.dtsi describes eight Kryo385 CPU nodes split across two frequency domains, CPU OPP tables and idle-state references.
- The shared sdm845.dtsi includes SDM845 TSENS sensor nodes and CPU thermal zones/cooling maps. This is a useful starting point, but sensor calibration, PMIC/battery zones, thermal-engine userspace integration and actual throttling still need board/ROM/device verification.
- These source findings do not yet prove the generated Build #26 config contains every selected option, that the drivers probe, or that ROM 4.9 vendor services accept the resulting interfaces.

Source references:
- Pinned beryllium_defconfig: pundiramit/linux @ 8675b51ec28a3feafed4e230dd9f62f11b3d8903.
- Pinned beryllium DTS: arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts.
- Shared SoC DTS: arch/arm64/boot/dts/qcom/sdm845.dtsi.


## Arrosos13 vendor-DTB versus Build #26 interface findings — 2026-12-15

The boot compatibility scan found the following differences between the stock Arrosos13 Beryllium vendor DTB and the Build #26 upstream-style Beryllium DTB:

- Stock ROM DTB candidates advertise `qcom,kgsl-3d0`, `qcom,kgsl-busmon`, `qcom,gpu-gmu`, and `qcom,sde-kms` / Qualcomm DSI vendor nodes.
- Build #26 DTB advertises `qcom,adreno-630.2` / `qcom,adreno` and `qcom,sdm845-dpu`; generated config enables `CONFIG_DRM_MSM=y` and contains no `CONFIG_QCOM_KGSL` entry.
- These represent different driver and userspace interfaces. Do not treat DRM MSM as a drop-in replacement for the ROM's KGSL/SDE Android HAL. Android SurfaceFlinger and proprietary Adreno userspace compatibility remain unproven.
- Stock ROM includes vendor camera, VIDC, audio, IPA and thermal-engine extensions. Build DTB uses upstream bindings for several subsystems; the upstream IPA node is disabled. Each needs a targeted driver, DTB and userspace ABI check.
- Build #26 DTB board-id 0x45 matches only the stock appended Beryllium MP v2.1 FDT candidate. Other ROM candidates use board IDs 0x3e, 0x3d and 0x3c. The user's physical board ID has not yet been obtained.

This does not invalidate the successful kernel compile or prove that Linux 5.10 cannot boot. It means a flashable kernel package must not be produced by simply swapping Image.gz into the old boot image and assuming all Android vendor hardware interfaces will work.

### Revised immediate priority

1. Confirm actual device board ID and preserve correct DTB variant selection.
2. Complete vendor module inventory and compare module vermagic/symbol versions against the 5.10 kernel; Linux 4.9 modules cannot be assumed loadable.
3. Decide whether the first boot target can use the 5.10 DRM/DPU path with a compatible Android userspace, or whether a compatible KGSL/SDE driver path is required.
4. Audit UFS, memory/reserved-memory, clocks/regulators, TSENS and first-stage ext4 mounts before any display/GPU backport.
5. Keep the first test kernel isolated from LMK/MGLRU/NTSYNC/LZ4 tuning and preserve stock boot/firmware for rollback.

The boot-chain audit automation is tracked in `tools/audit_android_boot.py`, `tools/compare_device_trees.py` and `.github/workflows/boot-compatibility-audit.yml`. Physical boot remains NOT TESTED.
