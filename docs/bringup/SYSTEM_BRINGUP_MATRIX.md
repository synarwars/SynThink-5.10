# SynThink 5.10 — complete device bring-up matrix

Updated: 2026-12-15 UTC

## Target

POCO F1 (Beryllium / SDM845), Linux 5.10.3 device kernel, intended to boot with the ArrowOS 13 Android 13 userspace and vendor stack currently built around Linux 4.9.337. The compatibility target is the existing vendor ABI and boot contract, not a kernel-version string match.

**Packaging policy:** do not generate `Image.gz`, boot.img or flashable ZIP until source structure, DTBs, driver ABI and boot tests pass.

## Evidence levels

- **CI verified:** the exact check passed in GitHub Actions; this is not a device runtime claim.
- **Source audited:** compared against ROM image/config or pinned source; implementation may still be missing.
- **Port required:** source/API/device-tree work remains.
- **Device test required:** only real hardware can prove the behavior.

## Current verified checkpoint

- Build workflow #157: [run 49668790538](https://github.com/synarwars/SynThink-5.10/actions/runs/49668790538), commit `5d9c3819fad84bc1d0f5694ffc769d22d2185f7f`, completed successfully.
- Kernel source: `pundiramit/linux`, branch `beryllium-android-5.10`, source commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Verified outputs: AArch64 `vmlinux`, current MP v2.1 Beryllium DTB (87,818 bytes), resolved config, checksum manifest and diagnostic artifact.
- Verified config includes UFS/QCOM crypto, EXT4/F2FS, dm-verity/AVB, Binder/BinderFS, SELinux, ZRAM/SWAP/ZSMALLOC/ZRAM_WRITEBACK interface, PSI/memcg/cgroups/uclamp, BPF JIT, DWC3/USB configfs/Type-C, thermal, CPUFreq, MSM DRM and the existing NT36xxx/Tianma NT36672A path.
- `CONFIG_MODULES=y`, but the verified build produced **zero loadable .ko files**. The modules target succeeded; selected drivers are built into the kernel. This is not proof that all required vendor drivers exist.
- `Image.gz` was not built. No boot image was flashed and no physical boot/runtime test was performed.
- ROM audit #48 completed and uploaded an audit artifact. The system_ext graphics scan found zero graphics binaries in its searched directories; this does not establish a DRM ABI and does not replace the vendor-side KGSL evidence. The earlier full ROM audit remains the source for boot images, vendor, system and DTB inventory.

## Subsystem status

| Subsystem | Current evidence / implementation | Remaining blocker and acceptance test |
|---|---|---|
| Boot chain / vendor 4.9 compatibility | ROM boot images and embedded Linux 4.9.337 configs were audited; current 5.10 `vmlinux` builds. | Compare boot header, cmdline, ramdisk, AVB/verity, reserved memory and all vendor ABI. Test first-stage mount, SELinux enforcing, services, suspend/resume and reboot on device. |
| DTB / board revisions | ROM contains five Beryllium identities; current build emits MP v2.1 only. | Port P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1 hardware deltas; compile and semantically compare each against ROM golden FDTs. |
| Magisk | Initrd, gzip ramdisk, devtmpfs, tmpfs, overlayfs, seccomp and SELinux config gates pass. | Preserve the exact ROM ramdisk/boot metadata; test Magisk-patched boot and module mount lifecycle on device. No Magisk runtime pass yet. |
| BakaSU / ReSukiSU | v4.2.0-rc3 tag pinned to `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`; Manual Hook is the appropriate non-GKI path. | No BakaSU source linked; Manual Hook call sites/checker and config are not integrated. Port after stable base boot, then test su grant/revoke, SELinux, app launch, input, suspend and reboot. |
| Touch NVT | NT36672A OF-match correction applies and passed the base build. Existing NT36xxx driver/config is present. | ROM uses vendor `novatek,NVT-ts` contract, custom rails/GPIO/firmware. Port the full E10 driver behavior and validate IRQ, firmware, gestures, suspend/resume. |
| Touch FTS | ROM DTB exposes FocalTech I2C 0x38 contract. | Dedicated Beryllium FT8716/FT8719 driver and exact power/reset/IRQ/config contract are not yet ported. |
| Display / panel | Current MP v2.1 DTB builds with DRM_MSM and Tianma NT36672A panel config. | ROM contains RM69299, NT36672A, EBBG FT8716 and FT8719 alternatives. Identify actual panel, port correct DSI timings/reset/rails/backlight and validate both panel families. |
| GPU / graphics | MSM DRM and SDM GPUCC config compile. ROM vendor audit expects KGSL nodes and Adreno 630 GMU/SQE/ZAP firmware. | Current selected source lacks Qualcomm KGSL ABI. Port coherent A6xx KGSL+GMU/IOMMU/clocks/regulators/interconnect/firmware/ioctl stack; do not mistake DRM_MSM for KGSL. Test gralloc/EGL/Vulkan/SurfaceFlinger. |
| CPU / scheduling / stutter | CPUFreq, scheduler stats/debug, uclamp, cgroups, PSI, memcg and cpusets compile. | Legacy Android 4.9 schedtune ABI is absent/unverified; map exact ROM sysfs/cgroup contracts. Validate governor/thermal interaction, frame pacing, latency and sustained load on device. |
| Memory / LMK / ZRAM | PSI/memcg/cgroups and ZRAM/SWAP/ZSMALLOC compile; ROM fstab's ZRAM backing interface is represented by ZRAM_WRITEBACK. | Validate fs_mgr backing_dev setup and flash wear. MGLRU and Simple LMK are not implemented; do not combine Simple LMK with Android LMKD until ownership and OOM policy are designed. Run memory-pressure/reclaim tests. |
| Thermal / power | SDM845 TSENS0/1 and CPU/GPU thermal zones exist in shared DTSI; build script now requires QCOM_TSENS, QCOM_QFPROM, ARM_QCOM_CPUFREQ_HW and generic thermal symbols. | PM8998 `qcom,spmi-temp-alarm` + `qcom,spmi-adc-rev2` providers are not yet required (`QCOM_SPMI_TEMP_ALARM` / `QCOM_SPMI_VADC` gap); GPU cooling awaits KGSL; charger/FG/SMB2 and runtime thermal/charging tests remain open. |
| Camera | ROM requires Qualcomm camera_v2/Spectra and ICP firmware; legacy 4.9 reference is pinned. | Current 5.10 tree lacks the matching vendor camera_v2 stack. Port sensor/CCI/CSIPHY/CSID/VFE/ICP/CPP/JPEG/actuator/EEPROM/flash dependencies and exact HAL ABI. No camera support claim. |
| USB / data transfer / OTG | DWC3, USB configfs and generic Type-C config gates pass. | ROM's QPNP USB-PD PHY/charger integration is not ported; validate device/host role, MTP/PTP, ADB, tethering, OTG, PD negotiation, data transfer and suspend/resume. |
| Charging / battery | Generic power-supply framework and some PMIC regulator infrastructure exist. Pinned ArrowOS 4.9 config selects QPNP_FG_GEN3, QPNP_SMB2, QPNP_QNOVO and QPNP_USB_PDPHY. | Selected 5.10 tree lacks the matching `drivers/power/supply/qcom/` vendor stack; port FG Gen3 + SMB2 + Qnovo + USB PD PHY and PMIC ADC/thermal dependencies. Generic `qcom_smbb` is not an SMB2 replacement. Battery HAL, charge current, PD negotiation, OTG and thermal safety remain untested. |
| UFS / encryption / filesystems | UFS QCOM + UFS crypto, block inline crypto/fallback, fscrypt inline crypto, EXT4/F2FS/VFAT and dm-crypt/verity/AVB config gates pass. | Verify actual UFS link, ICE key programming, metadata encryption, userdata mount/decryption, recovery and data integrity on hardware. |
| Camera-independent DSP/audio | FastRPC/Q6V5/SMEM/SMD and SDM845 audio config present. | Confirm DSP firmware mountpoints, audio routing, codec/amp calibration and vendor device nodes. |
| Wi-Fi / Bluetooth / modem | ath10k, QRTR/SMD basics and networking config present. | Confirm WCN3990 firmware/board data, BT partition firmware, IPA/RMNET control/data ABI, modem partitions and real connectivity. |
| Fingerprint / sensors | Generic input/IIO frameworks exist; ROM services reference Goodix/FPC. | Identify physical sensor SKU; port matching fingerprint and proximity/light/accelerometer/gyro drivers and DTS. |
| Build reproducibility | Build #156 passes source checkout, patch validation, config, compile, output and SHA256 gates. Build #157 was syntax/preflight-only and is not a full kernel compile. | Add five-DTB compile/identity/semantic gates, driver-port compile matrix, config snapshots and runtime test evidence. |

## Ordered implementation plan

1. **Freeze and protect the green baseline.** Keep the verified Build #156/#155 source/toolchain/config baseline recorded; #157 is syntax-only. Avoid unrelated broad changes to the kernel base.
2. **Finish board/DTB foundation.** Extract the five golden FDTs, port SoC-revision and pinctrl deltas, then compile and validate all five board tuples.
3. **Close boot-critical storage and power contracts.** UFS/ICE, reserved memory, regulators, PMIC, thermal zones, USB PHY/role and charging.
4. **Port the display/input pair as a coordinated unit.** Establish physical panel ID first; implement the correct DSI panel plus NVT or FTS controller and power sequence.
5. **Port KGSL/Adreno 630.** This is a blocker for the existing vendor graphics stack and normal Android UI.
6. **Port camera and modem/network vendor ABI.** Work from the pinned 4.9 source and ROM firmware/device-tree contracts.
7. **Integrate root modes separately.** Preserve Magisk ramdisk first; then BakaSU Manual Hook. Test separately before any combined module-manager claim.
8. **Performance and memory work.** Map schedtune, LMKD/LMK, reclaim, ZRAM and governor behavior; only add MGLRU/Simple LMK after the base memory policy is understood.
9. **Physical validation.** Boot, logs, HAL/service checks, charging, USB transfer, camera, audio, radios, thermal soak, memory pressure and repeated suspend/resume/reboot.
10. Only after these gates pass, revisit `Image.gz` and packaging.

## Safety rules

- Never flash a DTB selected only by board-id; use the full board-id + msm-id tuple.
- Never bind DRM_MSM and KGSL to the same GPU hardware simultaneously.
- Never enable both touchscreen alternatives or all panel alternatives by default.
- Never enable BakaSU Tracepoint hook on this non-GKI device tree merely because the kernel version is 5.10; use the audited Manual Hook path.
- Never claim boot, root, camera, GPU, touch, charging or no-stutter success from compile-time config alone.


## CI and five-board identity-validator correction — 2026-12-16

- Build #156 (run `49668557227`) is the latest confirmed full compile after the #155 baseline and completed all build, config, output and checksum steps successfully.
- Build #157 (run `49668790538`) is a syntax/preflight-only run. It must not be described as a full kernel build.
- Build #158 (run `49671448896`) is currently running the full build workflow; at the latest check, toolchain installation was in progress and kernel source checkout/compile had not started.
- Commit `ae53ce71b4136a6d5ceb2d9ca12275715278b5ae` adds `.github/scripts/validate-beryllium-dtb-identities.sh`. It checks the exact five board/MSM identity tuples with `fdtget`, but it is an identity-only validator. It does not create the four missing DTBs, does not port hardware deltas, and is not yet evidence that all five DTBs compile. The current build target remains the MP v2.1 DTB only.
- The validator must not be added as a required passing CI step until the five DTS targets exist. Once ported, invoke it after DTB compilation, then add semantic checks for reserved-memory, PMIC, regulators, pinctrl, panel and touch nodes.



## Correction: Build #157 and current queued validations — 2026-12-16

A later direct check of GitHub Actions run `49668790538` and job `152987016851` confirms Build #157 is a **full successful kernel build**, not a syntax-only run. All 12 job steps completed successfully: toolchain setup, source checkout, kernel configuration/compile, required BPF/BPF_JIT/CGROUP_BPF assertions, `vmlinux`, current MP v2.1 DTB FDT validation, SHA256 verification and artifact upload. Artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49668790538/artifacts/16940648694.

Build #155, #156 and #157 are green full builds. Build #157 still produces only the MP v2.1 DTB and zero loadable modules; no physical boot is established. The five-board validator is `.github/scripts/verify-beryllium-dtb-matrix.sh` (added in commit `ae53ce71b4136a6d5ceb2d9ca12275715278b5ae`); it is a future identity check for five DTB files and does not create or port the four missing DTBs.

At the latest poll (2026-12-15 23:15 UTC), runs #158 (`49671448896`), #159 (`49671511631`), #160 (`49671658711`), #161 (`49671824061`), #162 (`49671837908`), #163 (`49671855463`) and #164 (`49671857413`) were still in progress. Their results must be checked independently before updating any gate to PASS.


## Latest validation gate — 2026-12-15

- A reusable five-variant DTB identity validator is now in the repository. It currently runs against the only built DTB, MP v2.1; the four other board targets still require real DTS/SoC/pinctrl ports.
- CI now installs `fdtget` and the latest run [#164](https://github.com/synarwars/SynThink-5.10/actions/runs/49671857413) also requires SDM845 TSENS and Qualcomm CPUFreq hardware support. At the time of this note, the toolchain install step was in progress.
- Until Build #164 completes, the new validator and thermal/CPUFreq config gates are pending, not verified.


## Thermal and CPUFreq source wiring audit — 2026-12-15

- The selected 5.10 `sdm845.dtsi` contains SDM845 TSENS compatible nodes, the `cpufreq_hw@17d43000` controller node and `thermal-zones`.
- The source's `drivers/thermal/qcom/Kconfig` defines `QCOM_TSENS` with a `QCOM_QFPROM` dependency; the build gate requires both.
- `drivers/cpufreq/Kconfig.arm` defines `ARM_QCOM_CPUFREQ_HW`, and `drivers/cpufreq/Makefile` builds `qcom-cpufreq-hw.o` from that option.
- Build script now requires the DTSI nodes and resolved `THERMAL_OF`, `CPU_THERMAL`, `DEVFREQ_THERMAL`, `QCOM_TSENS` and `ARM_QCOM_CPUFREQ_HW` config symbols. [Build #164](https://github.com/synarwars/SynThink-5.10/actions/runs/49671857413) is validating this expanded configuration together with the DTB identity check.
- Even after CI passes, thermal sensor readings, cooling-device binding, CPUFreq policies, voltage/frequency tables and sustained-load thermal behavior remain device-runtime tests.
