## PMIC, charging and camera FDT gap

- ArrowOS golden P2 has 36 QPNP PMIC-compatible nodes, 3 SMB charger nodes and 1 QNovo node; Build #524 candidate has zero of these compatible nodes.
- Golden camera/ISP inventory has 25 `cam-*` nodes and 9 VIDC nodes; candidate has no vendor `cam-*` or VIDC compatibles. It contains an upstream Venus node, but `CONFIG_VIDEO_QCOM_VENUS` is off.
- Golden UFS/TSENS/SPMI temp alarm nodes do have candidate counterparts, but UFS/TSENS compatible/property differences still need driver binding and trip/cooling validation.
- USB candidate has two Qualcomm DWC3 wrappers and two DWC3 core nodes; host/device role, PHY, extcon and charger integration are not yet verified.
- Exact inventory is in [the golden-DTB binary diff report](ARROWOS13_GOLDEN_DTB_BINARY_DIFF_2026-12-18.md). Camera, charging and power management are not complete.

---

## FTS firmware-upgrade completeness

- Current Linux 5.10 changes add FT5452/FT8719 EDT match data and separate gesture paths only. This is not equivalent to the Xiaomi FocalTech vendor driver or its firmware-upgrade implementation.
- Pinned Beryllium Linux 4.9.337 donor contains `focaltech_upgrade_ft5452.c` and `focaltech_upgrade_ft8719.c`, FT8719 PRAM boot support and E10 firmware assets under `drivers/input/touchscreen/focaltech_touch/`.
- Those upgrade files, firmware version checks, ECC validation and vendor core are not yet ported into the 5.10 build. Their Xiaomi-specific hwinfo/display notifier dependencies require a reviewed adaptation.
- Therefore FT5452/FT8719 firmware upgrade is **not complete**; do not claim full FTS support based only on EDT match/gesture code.

---

## Exact touch DTB contract gap

- ArrowOS P2 golden FDT contains both `novatek,NVT-ts` and `focaltech,focal` nodes under the same I2C controller, sharing reset/IRQ GPIO lines and power rails.
- Build #524 candidate has only upstream-style `novatek,nt36672a` and a Tianma panel node; it has no Focaltech alternate node and does not preserve the legacy NVT power/reset/IRQ/pinctrl contract.
- This is not fixed by adding a compatible alias alone. FTS/NVT must be mutually exclusive per active panel and their reset/IRQ ownership, firmware, supplies and gesture behavior must be mapped to exact 5.10 drivers.
- Exact properties are recorded in [the golden-DTB diff report](ARROWOS13_GOLDEN_DTB_BINARY_DIFF_2026-12-18.md).

---

## P2 board identity correction — merged (2026-12-18)

- PR #1 merged as `9ac933dce8cade04ba9f2128e0629d7ab44d5db1`.
- Both inspected ArrowOS/GUA P2 golden FDTs use board-id 0x3e / decimal 62. Generator, verifier, build matrix, installer selector, selector audit and stable ZIP inventory now agree on this identity.
- Stable recovery package now includes five target-ROM profiles; the P2 KGSL test DTB remains separate.
- Build #528 is queued to verify the merged source and packaging: https://github.com/synarwars/SynThink-5.10/actions/runs/50199033837.
- This fixes identity dispatch only. The large FDT content/compatible gap remains a boot blocker.

---

- KGSL SMMU/IOMMU + SCM donor references and semantic port sequence are pinned in [KGSL SMMU/IOMMU API port references](KGSL_SMMU_IOMMU_API_PORT_REFERENCES_2026-12-18.md). No stub-based enablement is permitted.

## Build #524 resolved-config cross-check (2026-12-18)

- `CONFIG_DRM_MSM=y`, but `CONFIG_QCOM_KGSL` is unset/off; the stock graphics HAL expects KGSL sysfs and Adreno 630 firmware, so DRM alone is not a replacement.
- `CONFIG_VIDEO_QCOM_VENUS` is unset/off; VIDC/VENUS remains a missing media path.
- `CONFIG_POWER_SUPPLY=y`, but target ROM QPNP FG Gen3, SMB2, QNovo and Qualcomm PMIC Type-C charger integration are not enabled/present in this resolved config.
- UFS QCOM, inline block encryption, fs encryption, ZRAM/writeback, PSI, memcg, BFQ group I/O, UCLAMP, schedutil, thermal core and QCOM TSENS are enabled at config level; runtime and DT contract remain unverified.
- `CONFIG_TOUCHSCREEN_NT36XXX=y`, `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`; the ROM's custom `CONFIG_TOUCHSCREEN_FTS` is not active. Legacy `focaltech,focal` is not proven to bind to EDT.
- `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`; this does not certify Magisk ramdisk or BakaSU/ReSukiSU manager/root lifecycle.

These resolved-config facts are added to the release gates; do not mark GPU, camera/video, charging or root as complete based on broad subsystem Kconfig alone.

---

## New high-priority finding — ROM golden FDT structural comparison (2026-12-18)

- Compared Build #524 DTBs with extracted ArrowOS 13 / Linux 4.9.337 and alternate GUA golden DTBs.
- Candidate DTBs are ~93 KB with 838 nodes / ~3,088 properties; ArrowOS golden DTBs are ~478 KB with 3,273 nodes / ~15,466 properties (GUA P2 ~446 KB, 2,881 nodes / 14,241 properties).
- Candidate has 158 unique compatible strings versus 319 in ArrowOS; 278 golden compatible strings are absent. Examples include legacy NVT/FTS, camera/ISP, CCI, ADSP/CDSP loader and peripheral contracts.
- The normal P2 candidate uses board ID 0x44, while both inspected P2 v2.1 golden FDTs use 0x3e. The current selector routes 0x3e to the GUA DTB; the 0x44 mapping is not supported by these ROM references.
- This is a **major boot-compatibility blocker**. CI identity checks are insufficient; DTB node/property/compatible and phandle/reference semantics must be reconciled against each golden FDT. Do not promote the current package as boot-safe.
- Detailed evidence and next steps: [ArrowOS13 golden-DTB binary diff](ARROWOS13_GOLDEN_DTB_BINARY_DIFF_2026-12-18.md).

---

## Superseding checkpoint — Build #524 and #525 gate (2026-12-18)

- Build #524 package validation PASS; recovery ZIP SHA256: `3b98ac2967be3d32980b3615d2d366ace2633e4890b62deee60fbc8c6f5e807a`. This is not a physical boot certification.
- Build #525 adds a static AnyKernel selector gate for all six board/MSM tuples and verifies all six selected DTB filenames are present in the recovery payload. Kernel workflow #525 and patch validation #244 were queued at checkpoint; results must be checked separately.
- New gate: `.github/scripts/audit-anykernel-dtb-selector.py`; integrated in recovery packaging step.
- Current detailed checkpoint: [CONTINUATION_BUILD525_2026-12-18.md](CONTINUATION_BUILD525_2026-12-18.md).
- Stable kernel remains KGSL-off; experimental RebaseExp KGSL is blocked on SMMU/IOMMU and SCM API porting. No Adreno 630 runtime certification.
- The DTB selector proves identity-to-filename routing only. It does not resolve the known identity-only hardware-profile issue or substitute for comparison against all ROM golden FDTs.
- NVT/FT8719/FT5452 source-level gesture checks remain conditional and generic DTS wake remains disabled. Legacy ROM compatible mapping, firmware and panel wiring remain unresolved.
- BakaSU Manual Hook source/build checks passed historically; Magisk/BakaSU runtime root, exact boot/ramdisk integration and SELinux lifecycle are not device-tested.
- ArrowOS 13 Linux 4.9.337 compatibility remains unproven until exact boot image/DTB/DTBO/vendor ABI reconciliation and physical boot/runtime tests.
- Do not claim bug-free, safe-to-flash, universal board support or working KGSL/root from CI alone.

---

# SynThink 5.10 system integration master audit

## Latest verified checkpoint — Build #388 (2026-12-17 03:25 UTC)

- Build #388 PASS: https://github.com/synarwars/SynThink-5.10/actions/runs/49965974758
- Patch Validation #152 PASS: https://github.com/synarwars/SynThink-5.10/actions/runs/49965974732
- Framework commit: `3dd4588e0129da805902203a6c6f3b8d1e6cfc58`.
- Artifact ID `17076417980`, archive SHA-256 `ab6921eb95ca513cea001bc9b84308b5812880b6f82d9b68362fc3c8da135aab`.
- Locally downloaded and inspected at `/mnt/data/SynThink-5.10-build-388.zip`, extracted to `/mnt/data/build384-audit/build-388/`.
- `Image` 60,293,632 bytes; `Image.gz` 15,085,621 bytes; `vmlinux` 357,764,752 bytes. Gzip round-trip matches `Image` byte-for-byte. All nine portable checksums and `Image.gz.sha256` pass.
- One MP v2.1 DTB passes identity: board-id `[69, 0]`, msm-id `[321, 131073]`, matching the ArrowOS 4.9 MP v2.1 identity.
- Compiler inventory: 63 warnings, 0 errors, high-attention bucket 0. Built-in inventory 708 entries, loadable modules 0.
- EBBG FT8719 DRM panel driver is now compiled and built-in. NVT and EDT drivers are built-in; BakaSU KSU integration is built-in. These are compile-time results, not runtime hardware validation.
- `CONFIG_DRM_MSM=y`; `CONFIG_QCOM_KGSL` remains disabled. The KGSL donor remains staged for porting only.
- LZ4 v1.10.0 is audited only; the production kernel codec has not been replaced.

See [Build #388 result and release gates](BUILD_388_RESULT_2026-12-17.md) and [ArrowOS 13 boot/touch audit](ARROWOS13_BOOT_AND_TOUCH_AUDIT_2026-12-17.md).

**Still not a boot/recovery release:** only MP v2.1 is built; four board variants and separate Tianma/NVT versus EBBG/FT8719 DTS profiles remain incomplete. KGSL/ION vendor ABI, camera/ISP, VIDC, charging/fuel-gauge/USB-PD, Magisk ramdisk and BakaSU runtime validation remain open. No boot.img, recovery ZIP, physical flash or device boot test exists.


Updated: 2026-12-17 01:55 UTC  
Target: POCO F1 / Beryllium, ArrowOS 13, vendor kernel ABI baseline Linux 4.9.337.  
Kernel source: `pundiramit/linux`, branch `beryllium-android-5.10`, based on Linux 5.10.3.  
Packaging: `Image.gz`, boot.img and flashable ZIP remain deferred.

## Latest verified build checkpoint — 2026-12-17 01:45 UTC

- Build #367 succeeded: https://github.com/synarwars/SynThink-5.10/actions/runs/49951276837
- Patch Validation #134 succeeded: https://github.com/synarwars/SynThink-5.10/actions/runs/49951276898
- Framework commit: `8b58e621c43e59c833cbb3d8374172b25276fcc0`.
- Diagnostic artifact ID `17070625808`, archive SHA-256 `0a86e3713ebbdd8f269e8a47b66cd6c172a6f808bf3cfad80fbb3a1eaaab2e76`.
- ARM64 `Image`, `vmlinux`, config and Beryllium DTB were produced; checksums passed.
- 313 compiler warnings, 0 errors; 707 built-in inventory entries, 0 loadable modules.
- FT5452/NVT/FT8719 patch application and structural touch-wake checks passed. Hardware gesture operation and exact panel-specific DT selection remain unverified.
- LZ4 v1.10.0 is not integrated; only existing Linux kernel LZ4 API contract checks passed.
- Only one Beryllium DTB target is present; four variants remain deferred. No physical boot test has been performed.
- KGSL/Adreno 630, camera/ISP, VIDC, charging/USB-PD, Magisk ramdisk, BakaSU runtime, and vendor 4.9 ABI reconciliation remain release blockers.
- This artifact is diagnostics, not boot.img or a recovery ZIP.

See [Build #367 continuation](CONTINUATION_STATUS_2026-12-17_0145.md) and [boot-image ledger](../boot-image/DEVELOPMENT_LEDGER_2026-12-16.md).

## Project acceptance rule

A green compile is only one gate. The target is accepted only after the correct board DTB is selected, Android 13 userspace reaches a stable boot, all required vendor HALs can open their kernel interfaces, and hardware stress/suspend/resume tests pass. No "bug-free" or boot-success claim is valid from Kconfig symbols or a successful `vmlinux` link alone.

The original ArrowOS 13 ROM audit identifies a Linux 4.9.337 boot kernel and five Beryllium board DTBs inside the boot image. The 5.10 kernel must preserve the vendor-facing ABI expected by this userspace; newer upstream driver frameworks are not automatic replacements for legacy Qualcomm interfaces.

## Verified baseline

| Gate | Evidence | Status |
|---|---|---|
| Linux 5.10 core compile | GitHub Actions Build #155, run `49668538969`, commit `ba29b254d5b2db6b46fd90877315add32498e33c` | PASS |
| AArch64 `vmlinux` | ELF machine check in CI | PASS |
| Existing MP v2.1 DTB | FDT v17, 87,818 bytes; header/size and SHA256 checks passed | PASS |
| Kernel config | UFS/ICE, EXT4/F2FS, Binder, SELinux, ZRAM, PSI/memcg, cgroups/UCLAMP, USB, QUP, NT36xxx, thermal/CPUFreq symbols | CONFIG PASS; runtime unverified |
| Loadable modules | `modules.count=0`, empty `modules.list` | No .ko coverage demonstrated; built-in selection only |
| Physical boot | No on-device test evidence | NOT TESTED |
| Image.gz | Explicitly postponed | DEFERRED |

A new CI guard checks the current DTB's complete identity tuple (board-id 69/0 and msm-id 321/0x20001), rather than merely checking the FDT magic/header. This guard validates the current MP v2.1 artifact only; it does not make that DTB universal.

## Whole-kernel subsystem audit

| Area | Current evidence | Gap / acceptance work |
|---|---|---|
| Boot chain / ramdisk | ArrowOS boot image v1, gzip kernel, ramdisk and appended DTB inventory audited; initrd, gzip ramdisk and overlay prerequisites enabled | Preserve boot header/cmdline/ramdisk/AVB expectations; test repack/flash/rollback; no replacement boot image yet |
| DTB / board revisions | Five Beryllium tuples decoded; MP v2.1 DTB compiles | Port SoC v2/v2.1, board and pinctrl deltas; compile/semantically compare all five; test actual board selection |
| Display / DSI | MSM DRM and one Tianma NT36672A panel path configured | Four ROM panel variants need distinct compatible/power/display sequencing; early framebuffer and vendor display behavior unverified |
| Touch NVT | NT36xxx driver exists; NT36672A OF-match patch applies in CI | ROM uses `novatek,NVT-ts`, IRQ/reset, LAB/IBB/VDDIO, pinctrl and firmware contract; verify firmware lookup, suspend/resume, gesture and ESD recovery |
| Touch FTS | No dedicated matching FocalTech FT8719 driver in selected tree | Port matching FocalTech vendor behavior and panel-coupled power; validate `focaltech,focal` contract, I2C 0x38, IRQ/reset, firmware and touch coordinates |
| GPU / display acceleration | DRM MSM and SDM GPUCC config pass | Legacy KGSL/Adreno 630 + GMU/firmware/HAL ABI missing or unverified; DRM alone is not a substitute for vendor KGSL |
| Camera / ISP | ROM declares camera provider 2.4 and sensors IMX363/OV7251/S5K3T1/S5K5E8YX | MSM camera_v2/VFE/CSID/CSIPHY/CCI/EEPROM/actuator/flash and sensor graph port is a major gap; generic CAMSS is not proven equivalent |
| Video / codec | Vendor media OMX and CVP/video services are declared | MSM VIDC/VENUS/CVP driver and firmware ABI need port and test |
| CPU / scheduler | CPUFreq, UCLAMP, scheduler debug/stats and Qualcomm core config gates pass | Validate cpufreq policy, schedutil/EAS, idle states, thermal limits and frame-time behavior; don't add fake schedtune interface |
| Memory / LMKD | PSI, memcg, swap, zram, zsmalloc and writeback interface configured | Preserve native Android LMKD; verify pressure signals, zram 3 GiB, 512 MiB backing, reclaim, swap and OOM behavior; MGLRU is not integrated |
| Block / filesystem / encryption | UFS, ICE, EXT4/F2FS, DM verity/crypt, inline crypto and BFQ config gates | Verify mount/encryption/decryption, fs_mgr zram backing, UFS recovery and sustained I/O on device |
| Thermal / cooling | SDM845 TSENS0/1 and CPU/GPU zones source-audited; build script requires QCOM_TSENS, QCOM_QFPROM and CPUFreq HW | PM8998 temp-alarm/VADC drivers are not yet required; GPU cooling awaits KGSL; verify every board DTB, trip/cooling maps and device heat-soak behavior |
| Battery / charging | Pinned ArrowOS 4.9 config uses QPNP_FG_GEN3, QPNP_SMB2, QPNP_QNOVO and QPNP_USB_PDPHY; selected 5.10 has generic power-supply/PMIC framework only | Matching QPNP FG Gen3 + SMB2 + Qnovo + USB PD PHY source family is absent from 5.10; port coherent driver/dependency/DT contract, then test battery HAL, charge current, PD, OTG and thermal limits |
| USB / data transfer | DWC3 gadget, configfs and generic Type-C framework symbols pass | ROM's QPNP USB PD PHY/SMB2 integration is not present in 5.10; port matching PHY/charger contract and verify host/device role, MTP/PTP, ADB, tethering, OTG, PD negotiation and data transfer |
| Audio / DSP | SDM845 ASoC/WCD-related config present | DSP firmware, GLINK routing, codec, speaker/mic/headset and suspend/resume runtime unverified |
| Wi-Fi / Bluetooth | CFG80211/MAC80211/ATH10K and QCA HCI support in source/config | Firmware/calibration, board data, Bluetooth transport and coexistence unverified |
| Modem / GNSS / IPA | QRTR/GLINK/SMEM/SMP2P infrastructure partly present | QMI, IPA/RMNET, GNSS, radio/IMS and modem subsystem restart interfaces require port/runtime audit |
| Fingerprint / sensors | ROM VINTF/ueventd identifies Goodix/FPC/QBT1000 and sensor/context hub services | Identify exact physical sensor SKU; port matching driver/DT/device nodes and SELinux permissions |
| Secure world | SELinux enabled; ROM declares Keymaster, Gatekeeper, QSEE/TUI | Validate SCM/QSEE/secure monitor ABI and trusted-app interactions; do not relax SELinux to hide failures |
| Root: Magisk | initrd/gzip/overlay prerequisites enabled | Validate Magisk-patched ArrowOS ramdisk and systemless module behavior on actual boot image |
| Root: BakaSU | v4.2.0-rc3 pinned to `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`; official guide recommends Manual Hook for non-GKI | Source not linked; required manual hook callsites absent; port/check/compile/runtime root grant/revoke still pending |
| Stability | Base compile only | Bootloop, panic, watchdog, suspend/resume, reboot, thermal soak, camera, storage and long-run tests not run |

## Root strategy

- Magisk: preserve and test the original boot ramdisk path; don't overwrite ramdisk/AVB metadata blindly.
- BakaSU v4.2.0-rc3: this is a non-GKI device kernel, so start with Manual Hook, not Tracepoint GKI2. Do not enable SUSFS until its non-GKI backport is independently matched and reviewed.
- Do not combine multiple kernel root implementations or promise Magisk + BakaSU module-manager coexistence without testing. First validate Magisk ramdisk preservation and BakaSU kernel `su` separately.
- BakaSU's exact Kbuild manual-hook checker must pass after porting all required syscall hooks and 32-bit compat paths. Do not set `CONFIG_KSU=y` before that gate is satisfied.

## Performance and stutter policy

First preserve the ROM's native PSI + LMKD + memcg + zram + BFQ + UCLAMP contract. Measure frame-time, app launch/reload, memory pressure, I/O latency, CPU/GPU thermal throttling and idle drain. Avoid stacking Simple LMK, aggressive reclaim, MGLRU, scheduler tweaks or ZRAM writeback policy until each change has an isolated benchmark and rollback. A feature that compiles but changes reclaim/scheduler behavior unpredictably is not a stability improvement.

## Next execution order

1. Validate the newly added FDT identity parser in CI; keep Image.gz deferred.
2. Complete ROM golden-DTB semantic comparison and port the actual SoC/board/pinctrl deltas. Do not create cosmetic wrappers with shared MP hardware content.
3. Implement separate panel/touch contract ports (NVT and FTS) including firmware, regulators, GPIO, pinctrl, suspend/resume and panel coupling.
4. Close boot-critical storage, encryption, USB and charging paths against the ArrowOS vendor contract.
5. Port KGSL/GMU, camera_v2 and VIDC from pinned Beryllium 4.9 references in staged, API-reviewed changes.
6. Port only the physically required fingerprint/sensor/charger variants.
7. Integrate BakaSU Manual Hook as a separate pinned stage; validate Magisk separately.
8. Run hardware tests and publish a test matrix before packaging.

## References

- ArrowOS 13 ROM compatibility audit: [ARROWOS13_ROM_COMPATIBILITY.md](../ARROWOS13_ROM_COMPATIBILITY.md)
- Vendor HAL/driver gap matrix: [VENDOR_HAL_DRIVER_MATRIX.md](VENDOR_HAL_DRIVER_MATRIX.md)
- Five-board DTB matrix: [BERYLLIUM_DTB_MATRIX.md](BERYLLIUM_DTB_MATRIX.md)
- Android cgroup/scheduler contract: [ANDROID_CGROUP_COMPAT.md](ANDROID_CGROUP_COMPAT.md)
- BakaSU integration plan: [BAKASU_INTEGRATION.md](../BAKASU_INTEGRATION.md)
- Exact BakaSU hook map: [BAKASU_5_10_HOOK_MAP.md](BAKASU_5_10_HOOK_MAP.md)
- BakaSU official integration guide: https://bakasu.org/guide/build
- BakaSU v4.2.0-rc3: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- Beryllium touchscreen upstream series: https://lists.openwall.net/linux-kernel/2024/10/08/111
- Beryllium vendor 4.9 reference: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/49ad7e7fe816d44bc99f6cacd21c142e79e04e66
- Akedore NEO 5.4 intermediate reference: https://github.com/umrsrn1318/akedore-neo/tree/435c610eeec8938f69134a63e7723fdb9c8fe6ed

This audit records known evidence and gaps. It does not claim the kernel is bootable, bug-free, feature-complete, or ready to flash.


## Latest CI correction — 2026-12-16

Build #157 (`49668790538`) is confirmed as a full successful kernel build, not a syntax-only run. Job `152987016851` completed all 12 steps, including kernel compile, BPF/BPF_JIT/CGROUP_BPF config assertions, current MP v2.1 DTB FDT identity/size checks, SHA256 verification and artifact upload. This is the latest confirmed green full build at this checkpoint. It still covers only MP v2.1 and has no physical boot or runtime evidence.

Builds #155, #156 and #157 are green. The subsequent runs #158–#164 were in progress at the latest poll and remain pending until final conclusions are checked. The thermal/CPU source audit identified the missing `CONFIG_QCOM_TSENS` in the original defconfig and updated the build script to require TSENS, thermal framework dependencies and Qualcomm CPUFreq hardware; that change is pending its own CI run. See [THERMAL_CPU_MEMORY_AUDIT.md](THERMAL_CPU_MEMORY_AUDIT.md).

## Thermal / CPU and DTB validation update — 2026-12-15

- The source audit confirms SDM845 DTSI includes TSENS0/TSENS1, CPU/GPU/AOSS thermal zones and cpufreq_hw domains. Generic THERMAL config alone was insufficient because the original Beryllium defconfig omitted QCOM_TSENS.
- The build framework now enables/requires QCOM_TSENS and explicitly requires ARM_QCOM_CPUFREQ_HW plus thermal framework dependencies. This change is pending full CI confirmation; it is not yet a runtime thermal result.
- The current source's QCOM_TSENS Kconfig depends on QCOM_QFPROM and ARCH_QCOM/COMPILE_TEST; the Beryllium config already enables QCOM_QFPROM. CPUFreq HW is a separate ARM_QCOM_CPUFREQ_HW symbol and must be retained in the resolved config.
- Build #155 remains the last confirmed green full compile baseline. Runs #161–#164 were in progress at the latest poll, including the reusable DTB identity checker, MP v2.1 FDT identity assertion, dtc installation and TSENS/CPUFreq config changes.
- The next DTB stage remains the real board/SoC/pinctrl port. The five-variant identity script does not replace semantic comparison of reserved-memory, regulators, pinctrl, display and touch nodes.
- Memory/stutter policy remains based on the ROM's Android lmkd + PSI + memcg + ZRAM contract. MGLRU, Simple LMK and schedtune are still open tasks; no performance claim is made.

Image.gz remains deferred. Physical boot, runtime thermal behavior, charging, USB, camera, GPU/KGSL, touch and root remain unverified.


## Build #165 evidence update — 2026-12-15

The base compile gate is now green: [Build #165](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226) built AArch64 `vmlinux` and the MP v2.1 Beryllium DTB, passed resolved-config/output/checksum checks, and uploaded diagnostics. This advances the compile baseline only.

The following remain open and are not upgraded by this run:
- Board identity: only MP v2.1 (board-id 69) is built; physical device revision is not yet confirmed.
- Boot memory contract: ROM golden DTB reserved-memory and dynamic pool semantics still differ materially from the current 5.10 DTB.
- Vendor graphics: legacy ION ioctl and KGSL/GMU/SDE ABI remains unresolved; DRM_MSM is not a replacement for the vendor KGSL interface.
- Touch: NT36XXX/Tianma is compile-gated; NVT firmware/rail runtime and EBBG/FTS FT8719 path remain incomplete.
- Charging: matching SMB2/FG Gen3/Qnovo/USB-PD driver family is absent from the selected 5.10 source and requires a coherent port.
- Camera: vendor camera_v2/CCI/CSIPHY/CSID/VFE/ICP/EEPROM/actuator/flash path remains incomplete.
- Root: BakaSU is pinned and audited but not linked; Magisk ramdisk behavior is not tested.
- Physical boot, suspend/resume, thermals, storage encryption, USB transfer/OTG, audio, modem and long-duration stability are not tested.

Next gate: board revision + semantic reserved-memory + bootloader DTB handoff. Do not start broad optional tuning or claim no-stutter until the boot-critical and vendor ABI gates are closed.


## Latest continuation — Build #343 and LZ4 guard verified (2026-12-17 00:34 UTC)

- Build #343 ([run 49938424465](https://github.com/synarwars/SynThink-5.10/actions/runs/49938424465)) and patch validation #110 ([run 49938409165](https://github.com/synarwars/SynThink-5.10/actions/runs/49938409165)) both completed successfully.
- Build job completed the kernel compile, config/output/checksum checks, available Beryllium DTB identity validation and diagnostic artifact upload.
- Artifact ID `17064927557`, SHA-256 `98b853c3ff7f5f08bc8bf4067d06480e94ca4d5a8883ddb34bbf58e6a64416e0`.
- The LZ4 kernel API audit now passes in the build. This is a compatibility guard, not an upstream LZ4 v1.10.0 source backport.
- FT5452 DT2W, Android DT2S policy, full board/panel DTB matrix, KGSL/ION-DMA-BUF, camera/ISP, VIDC, SMB2/fuel-gauge/QNOVO/USB-PD, Magisk ramdisk validation, BakaSU runtime tests and physical boot remain open.
- The build artifact is diagnostics, not a boot.img or recovery ZIP. Linux 5.10 does not inherit arbitrary Linux 4.9 vendor-module ABI compatibility. No flashable package is approved until exact ROM boot inputs, board selection, installer rollback and device validation are complete.

See [the detailed continuation checkpoint](CONTINUATION_STATUS_2026-12-17_0034.md).


## FocalTech donor audit — 2026-12-17

The pinned Beryllium Linux 4.9.337 donor source (`Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`) was inspected. Its active build selects `FTS_CHIP_TYPE=_FT8719` and enables the generic FocalTech gesture implementation; the donor uses gesture enable register `0xD0`, report address `0xD3`, double-click ID `0x24`, and arms `0xD1/0xD2/0xD5-0xD8`. Its PM callbacks separately manage IRQ wake while LPWG is active. This corroborates the existing FT8719-only 5.10 patch.

The same donor has a separate FT5452 firmware-upgrade descriptor (`ctype=0x81`, app offset `0x0000`, no pramboot) but does **not** prove FT5452 uses the FT8719 gesture protocol. FT5452 DT2W and firmware update remain unimplemented until a matching firmware/protocol source is verified. The 5.10 EDT driver match-data support is not a firmware flasher. See [FTS donor audit](FTS_FT5452_FT8719_DONOR_AUDIT_2026-12-17.md).



## LZ4 v1.10.0 and FTS wake guard — 2026-12-17 00:58 UTC

- Upstream LZ4 v1.10.0 is pinned at `ebb370ca83af193212df4dcbadcc5d87bc0de2f0`; Build #346 passed the fetch and source-contract audit step. The full kernel compile was still running at the last poll. No production LZ4 code has been replaced.
- Touch-wake static audit now asserts FT8719 match data alone carries `.has_gesture = true`; FT5452 remains explicitly non-gesture until its own firmware protocol is proven. Build #347 / Patch Validation #114 were queued at the last poll.
- See [continuation checkpoint](CONTINUATION_STATUS_2026-12-17_0058.md) and [FTS donor audit](FTS_FT5452_FT8719_DONOR_AUDIT_2026-12-17.md).


## BakaSU / ReSukiSU supplied reference audit — 2026-12-17

The supplied compare `1bb23a222b05...8b98ae9133db` contains one commit changing only `scripts/ksubot.py` (Telegram rich-message formatting); it contains no kernel changes. Supplied workflow run `47363854843` is the Build Manager pipeline for manager APK and userspace components, not a Linux kernel build or device root test. The workflow uses package ID `com.resukisu.resukisu`. The kernel remains pinned to BakaSU `v4.2.0-rc3` Manual Hook integration; Kbuild's exact hook checker previously passed. Root grant/revoke, SELinux, modules, Magisk ramdisk preservation and physical device validation remain open. See [BakaSU/ReSukiSU hook map](BAKASU_5_10_HOOK_MAP.md).


## FT5452 DT2W port — 2026-12-17 01:12 UTC

A separate FT5452 wake-gesture implementation is now staged from the 2026-11-04 upstream RFC and adapted to the Linux 5.10 I2C register helper/input API. It uses the D1 gesture mask, D0 enable, D3 output and double-tap ID 0x24, with a separate gesture input device, DT event child and PM/open/close lifecycle. FT8719's vendor D1/D2/D5-D8 sequence remains separate. The port is wired into build and patch-validation workflows; Build #360 is queued and Patch Validation #127 is running. It is not yet compile-verified. Generic Beryllium DTS remains unarmed until panel identification. See [FTS donor/RFC audit](FTS_FT5452_FT8719_DONOR_AUDIT_2026-12-17.md) and [continuation checkpoint](CONTINUATION_STATUS_2026-12-17_0112.md).

## Build #383 verified checkpoint — 2026-12-17 02:50 UTC

- Build #383: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/49959688014
- Patch Validation #151: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/49959716130
- Framework source commit: `4807bcf3a34ee3f816be13a347f817a5ac233adf`.
- Artifact ID `17074203144`; archive SHA-256 `9b57ab4abb5fb4d451307b42112ef78c145b6c586a8fea35c95176070356b9ea`.
- ARM64 Image (60,293,632 bytes), Image.gz (15,084,847 bytes), vmlinux, one Beryllium DTB, config and diagnostic inventories are present. Image.gz gzip integrity passed; SHA-256 `b8b60de52d634da709bb84c2abf0927e4a24e1d60a8a072a2f82647f7e83e285`.
- Warning inventory: 63 warnings, 0 compiler errors, 0 high-attention warnings (55 unused-code, 7 deprecated host API, 1 KGSL-disabled notice). This improves on Build #380's 74 warnings. No blanket warning suppression was added.
- 707 built-in inventory entries and 0 loadable modules. The artifact's checksum manifest records CI absolute paths, so local `sha256sum -c` cannot resolve nine paths; the Image.gz hash and gzip test were independently verified. This is a manifest portability issue, not evidence of corrupt kernel output.
- One Beryllium board identity (board-id 45/0, MSM 141/20001) is built and passes the identity check; four ROM variants remain deferred. This is not proof of panel wiring or hardware boot.
- KGSL donor remains staged but disabled because its 5.10 ION/UAPI, DMA-BUF, SMMU and GMU dependencies are unresolved. DRM_MSM is not being mislabeled as KGSL.
- Full extracted outputs and audit logs are mirrored locally under `/mnt/data/SynThink-5.10-workspace/build-383/`; archive is `/mnt/data/SynThink-5.10-build-383-diagnostics.zip`.
- Still not produced: five-profile appended Image.gz-dtb, Android boot.img, recovery-flashable ZIP, runtime Magisk/BakaSU tests, physical touch/display/GPU/camera/thermal/USB/charging tests. No device boot guarantee is claimed.


## CI artifact checksum portability fix — 2026-12-17 02:54 UTC

Build #383's manifest hashes were correct, but each entry stored a CI absolute path. This made `sha256sum -c` fail when the artifact was extracted elsewhere. The manifest is now generated from inside `out/dist` using relative basenames, and the workflow verifies it from that same directory.

- Build framework commit: `a4d33a632f5f14bea71dc010fd69eef1a5ddb81e`.
- Workflow verification commit: `61e09bc9611a0bd62e7384ec66f2991d0a66474a`.
- Build #384: https://github.com/synarwars/SynThink-5.10/actions/runs/49962798727 (running at checkpoint).
- Patch Validation #152: https://github.com/synarwars/SynThink-5.10/actions/runs/49962791711 (running at checkpoint).
- The #383 archive's nine manifest entries were independently checked by basename against all nine local extracted files; all nine hashes match.


## Build #384 verified — 2026-12-17 03:01 UTC

- Build #384: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/49962798727
- Patch Validation #152: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/49962791711
- Build framework commit: `61e09bc9611a0bd62e7384ec66f2991d0a66474a`; pinned kernel source remains `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Artifact ID `17074378094`, archive SHA-256 `ffbe4f407d28501ebb16e46ad98236e4abfeada848a835e56ec6165e3bd81123`.
- Artifact mirrored and audited locally at `/mnt/data/build384-audit/`; checkpoint: `BUILD_384_CHECKPOINT_2026-12-17.md`.
- `Image.gz`: 15,084,198 bytes, SHA-256 `1483f4d4292b52d42e0ef2b0fbc8dc00df59480f797a40caacce7bb24581c1bf`; gzip decompression yields 60,293,632-byte ARM64 Image. All 9 relative-path SHA256SUMS entries pass locally.
- Warning inventory: 63 warnings, 0 errors, 0 high-attention bucket (55 unused-code, 7 OpenSSL host-tool deprecations, 1 KGSL intentionally-disabled notice). 707 built-in inventory entries; 0 loadable modules.
- One DTB identity passes (board-id 45/0, MSM 141/20001); four 4.9 ROM DTB variants still lack native 5.10 DTS targets. KGSL remains staged but disabled; LZ4 v1.10.0 remains audit-only.
- No appended five-profile `Image.gz-dtb`, Android `boot.img`, recovery ZIP, device boot, Magisk/BakaSU runtime test or hardware subsystem test is claimed.


## Build #384 config feature audit — 2026-12-17 03:12 UTC

The extracted Build #384 config and Kbuild inventory were inspected, not inferred from defconfig requests:

- BakaSU integration: `CONFIG_KSU=y`, `CONFIG_KPROBES=y`, `CONFIG_KALLSYMS=y`, `CONFIG_KALLSYMS_ALL=y`; `kernel/drivers/kernelsu/kernelsu.ko` is present in `modules.builtin`. This is compile-time integration only; root grant/revoke, SELinux enforcing, Magisk coexistence, module loading and physical boot remain untested.
- Graphics: `CONFIG_DRM_MSM=y`, but `CONFIG_QCOM_KGSL` is disabled. The ArrowOS vendor graphics HAL references KGSL sysfs, so this is a real vendor compatibility blocker, not a cosmetic missing feature.
- Touch: NVT `CONFIG_TOUCHSCREEN_NT36XXX=y` and generic EDT `CONFIG_TOUCHSCREEN_EDT_FT5X06=y` are built. Neither establishes the handset's active panel. Legacy ROM `focaltech,focal` is not evidence of FT5452 or FT8719; keep Tianma/NVT and EBBG/FT8719 profiles distinct.
- UFS crypto, zram writeback, USB DWC3 and thermal framework symbols are enabled in the compiled config; hardware/runtime tests for encryption, swap pressure, data transfer, charging and thermal throttling are still outstanding.
- Local config snapshot and this review are recorded in `/mnt/data/build384-audit/BUILD_384_CHECKPOINT_2026-12-17.md`.

## Upstream Poco F1 touchscreen DTS references reviewed

The Linux upstream series provides concrete device-tree architecture rather than a generic FTS alias: common QUPv3/GPI-DMA/pinctrl nodes, a Tianma+NT36672A profile, and a separate EBBG+FT8719 profile. The series was later applied upstream as commits `424246ed3e5d1d7b4a33e2b13a30c8d1b284fad5`, `2be670d00b4002f56b11a57a510540001ef1cacb`, and `a18226be95c7ae7c9ec22fd31a6124bef5675c64`. The 2024 patch also links the touch controller to the panel and uses the panel-specific power lifecycle. These are the preferred references for the next Linux 5.10 DTS port; they do not prove FT5452 is a Poco F1 panel variant.

Sources: https://patchew.org/linux/20241007-pocof1-touchscreen-support-v1-0-db31b21818c5%40joelselvaraj.com/ and https://lore-kernel.gnuweeb.org/lkml/20241007-pocof1-touchscreen-support-v1-3-db31b21818c5%40joelselvaraj.com/t/ .

