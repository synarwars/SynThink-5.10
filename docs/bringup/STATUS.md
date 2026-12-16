> **Current continuation status — 2026-12-16 18:05 UTC:** See [CONTINUATION_STATUS_2026-12-16_1805.md](CONTINUATION_STATUS_2026-12-16_1805.md) for the authoritative subsystem matrix. Build #311 and patch validation #87 passed; this proves the base 5.10.3 compile and static source gates, not physical boot. The latest main adds an LZ4 call-site inventory to the build artifact; Builds #312–#314 and patch checks #88–#89 are running. Five board DTBs, KGSL/Adreno vendor ABI, full panel/camera/charging ports, LZ4 v1.11.1 backport, Magisk/BakaSU runtime, AVB and physical-device testing remain release gates. Image.gz and flash ZIP remain deferred.
# SynThink 5.10 bring-up status — POCO F1 / beryllium

Updated: 2026-12-16 UTC

## Objective

Build a device-specific Linux 5.10 kernel for POCO F1 (Qualcomm SDM845 / beryllium) to replace the Linux 4.9.337 kernel in the ArrowOS 13 ROM environment. The target is not merely a successful compile: preserve the ROM's first-stage mounts, encryption, Android init, vendor services, display, touch, radio, audio, sensors, root workflows and boot chain.

**Important:** a 5.10 kernel is not ABI-compatible with Linux 4.9 vendor kernel modules. The ROM's userspace and proprietary HALs may still depend on kernel interfaces and device nodes from the 4.9 implementation. Every critical path must be reconciled and tested.

## Source and baseline

- Build framework: https://github.com/synarwars/SynThink-5.10
- Kernel source: https://github.com/pundiramit/linux
- Source ref: `beryllium-android-5.10`
- Defconfig: `arch/arm64/configs/beryllium_defconfig`
- DTS: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`
- Toolchain: pinned Neutron Clang release `06092026`, with native GCC/GNU host tools and explicit target LLVM tools.
- `Image.gz` and flashable packaging remain intentionally deferred.

## ArrowOS 13 ROM facts verified from the supplied release

Release: https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13

ROM asset: `source-romarrow13.zip`
- SHA-256: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`
- Boot image: Android boot header v1, 4096-byte pages.
- Embedded kernel: `4.9.337-Etude-Op.13-No.2-g7c7048d2`.
- Ramdisk contains `fstab.qcom`; `vbmeta.img` is present.
- No separate `vendor_boot.img`, `dtbo.img` or `payload.bin` was present in the nine-entry ZIP inventory.
- The boot kernel contains 17 appended FDTs, including five Beryllium variants: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1.
- Current 5.10 DTS board ID `<69 0>` matches MP v2.1 only. It must not be treated as a universal DTB for every Beryllium board revision. Confirm the actual hardware board ID and preserve P0 v2-specific differences.

### Filesystem, encryption and boot requirements

The ramdisk fstab shows:
- `/system`, `/system_ext`, `/vendor`: EXT4, first-stage mounts.
- `/data`: EXT4 or F2FS, file-based encryption using ICE, quota.
- `/cache`: EXT4 or F2FS.
- `/vendor/dsp`, `/mnt/vendor/persist`: EXT4.
- `/vendor/firmware_mnt`, `/vendor/bt_firmware`: VFAT.
- ZRAM: 3 GiB logical size, 8 compression streams, 512 MiB backing-file request.

The build baseline therefore gates EXT4, F2FS, VFAT, block/device-mapper, dm-verity/AVB, dm-crypt/default-key, fscrypt inline crypto, inline block encryption, OverlayFS, SELinux, Binder/Ashmem, USB and Qualcomm platform dependencies. Xiaomi's POCO F1 specifications identify the 64/128 GB storage as UFS 2.1; the primary boot/data storage path must therefore be validated through the Qualcomm UFS host controller.

## Current CI state

### Previous build result

Run #43: https://github.com/synarwars/SynThink-5.10/actions/runs/49661218037
- Host toolchain, source checkout, kernel compile, final `vmlinux` link, modules target and Beryllium DTB generation completed.
- The overall job failed in the subsequent verifier because it used `test -s out/dist/modules.list`. The inventory existed but was empty; an empty list is valid when selected drivers are built-in.
- The verifier was corrected to require file existence (`test -f`), validate numeric `modules.count`, compare count to list lines, validate SHA256SUMS, check AArch64 ELF machine type and check DTB FDT magic/total size.
- Run #43 predates the current ZRAM configuration and does not prove the current full baseline.

### ZRAM dependency failure and corrected contract

Run #54: https://github.com/synarwars/SynThink-5.10/actions/runs/49664002371
- Failed before compilation because `CONFIG_ZRAM_WRITEBACK=y` was not retained by `olddefconfig`. This exposed missing dependency/configuration work; it was not a compiler failure.
- Android 13 `fs_mgr` source was checked: `PrepareZramBackingDevice()` creates `/data/per_boot/zram_swap`, attaches a loop device and writes its path to `/sys/block/zram0/backing_dev`.
- The kernel therefore needs `CONFIG_ZRAM=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_SWAP=y`, `CONFIG_ZRAM_WRITEBACK=y` and `CONFIG_BLK_DEV_LOOP=y`. Beryllium's primary storage path is Qualcomm UFS 2.1 (`CONFIG_SCSI_UFSHCD`, `CONFIG_SCSI_UFSHCD_PLATFORM`, `CONFIG_SCSI_UFS_QCOM`); MMC/SDHCI remains optional for removable-card/peripheral support.
- The build script now exposes Kconfig dependency states after `olddefconfig`, requires the backing interface and prints the resolved storage/root config. CI verifies the same symbols.
- Enabling `CONFIG_ZRAM_WRITEBACK` only exposes the backing-device/writeback interface. It does not start page writeback by itself. No automatic writeback policy is enabled. On UFS 2.1, any runtime policy must be measured and bounded to avoid flash wear and foreground I/O latency.
- Linux 5.10 ZRAM reference: https://kernel.org/doc/html/v5.10/admin-guide/blockdev/zram.html
- Android 13 fs_mgr reference: https://android.googlesource.com/platform/system/core/%2B/refs/heads/android13-qpr3-s8-release/fs_mgr/fs_mgr.cpp

### Latest observed Actions runs

- Build #81, run `49664589018`: still compiling at the last check; this run was created from an earlier configuration revision and may not include all later loop/UFS 2.1 and touch prerequisite checks.
- Build #83, run `49664636452`: toolchain setup passed and source checkout was in progress at the last check; this run includes the ZRAM writeback interface, but predates some later CI prerequisite expansion.
- Build #87, run `49664730709`: cancelled before compile.
- Build #98/#99, runs `49664989243` / `49665010622`: cancelled before useful build verification.
- A cancelled run is not a passing run. The current latest script/workflow revision still needs one non-cancelled run that reaches both compilation and final verification.
- No successful full current-baseline CI run is claimed yet.

## ROM partition audit

### Vendor partition

- Vendor EXT4 reconstruction and `e2fsck -fn` completed with exit 0.
- The prior recursive vendor scan found zero `.ko`, `.ko.xz`, `.ko.gz` or `.ko.zst` files in the vendor image's checked module/DLKM paths.
- This does not prove there are no modules elsewhere: the system image has separate `system_dlkm`, `vendor_dlkm` and `odm_dlkm` mount points.

### System partition audit #14

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49664120324
- Completed successfully.
- Reconstructed system EXT4 image: 3 GiB; `e2fsck -fn` exit 0; 3,589/193,536 files and 385,266/774,003 blocks used.
- Transfer-list header declares 393,672 blocks while `new` ranges reach 786,432 blocks. The resulting 3 GiB filesystem passes e2fsck, but the header/range discrepancy remains recorded for forensic validation.
- 91 init, VINTF and SELinux files were inventoried.
- Android init includes `lmkd.rc`, `llkd.rc`, `surfaceflinger.rc`, `vold.rc`, `wifi.rc` and audio service definitions.
- VINTF compatibility matrices/manifests and platform SELinux CIL/context files are present.
- The presence of Android userspace LMKD means we should preserve PSI/memcg integration and inspect actual LMKD policy before considering Simple LMK. Do not blindly introduce a competing legacy kernel killer.

### System DLKM and firmware follow-up

Audit #19: https://github.com/synarwars/SynThink-5.10/actions/runs/49664783173
- Updated workflow consolidates recursive scans of system-side DLKM and legacy module paths, collects module vermagic, inventories firmware directories and extracts init references to LMKD, PSI, ZRAM, loop, swap and writeback.
- This follow-up audit was in progress at the last check. Do not conclude the ROM has no modules or firmware dependencies until its artifact is reviewed.

## Hardware and driver compatibility blockers

### Touchscreen

The ROM DTB contains active nodes for:
- Novatek: `compatible = "novatek,NVT-ts"`
- FocalTech: `compatible = "focaltech,focal"`

The build framework now applies a minimal Beryllium patch that adds `novatek,nt36672a` to the NT36xxx OF match table and changes the selected DTS node to that compatible. This fixes the known match-table mismatch at compile time, but does not prove successful probe or touch operation: the current DTS reset/regulator properties, actual panel variant, IRQ behavior, firmware and suspend/resume still require device validation. The current generic EDT FT5x06 driver is not a safe substitute for the Beryllium vendor FocalTech protocol. Candidate Beryllium 4.9 driver reference: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/input/touchscreen/focaltech_touch

Upstream POCO F1 touch support reference covers Novatek NT36672A for Tianma and FocalTech FT8719 for EBBG, including QUPv3/GPI-DMA/pinctrl dependencies:
- https://lists.openwall.net/linux-kernel/2024/10/08/111
- https://lists.openwall.net/linux-kernel/2024/05/24/683

Do not enable both touch controllers indiscriminately. Confirm actual panel/controller variant, then port and test reset GPIO, IRQ, regulators, pinctrl, firmware loading, suspend/resume and wake gestures.

### Display

The 5.10 DTS selects Tianma NT36672A and the build config gates the Tianma DRM panel driver. Compare panel timing, DSI lane/clock settings, reset and regulator sequencing with the actual device panel and selected ArrowOS DTB. A config symbol alone does not prove display operation.

### Root and Android integration

- Magisk is primarily a boot/ramdisk, init and SELinux integration path; it is not a kernel config switch.
- KernelSU must be integrated specifically for this non-GKI device tree and exact 5.10 source revision. Android 13 does not make this source GKI.
- Neither Magisk nor KernelSU has been runtime-tested with this kernel. Test each separately first, then test any intended coexistence and module-mount behavior.

### Memory and performance

- Preserve PSI, memcg/cgroups, CPU frequency/idle, thermal and devfreq support.
- Android 13 userspace `lmkd` is present. Inspect its service policy and PSI triggers before adding kernel LMK replacements.
- The current source branch does not expose the required MGLRU option in its current Kconfig; MGLRU would need a deliberate compatible backport.
- Do not promise zero stutter from compile-time flags. Measure app launch/reload, memory pressure, thermal throttling, storage latency, sustained I/O and frame pacing on device.


## Android init scheduler and ZRAM compatibility — audit #19

- Audit #19 (`49664783173`) completed successfully. Its system-side module scan found 0 `.ko`, `.ko.xz`, `.ko.gz` or `.ko.zst` files in the inspected `system_dlkm`, `vendor_dlkm`, `odm_dlkm` and legacy system module paths. The earlier vendor partition scan also found 0 loadable modules. This strongly suggests the ROM's kernel drivers are built-in or supplied outside these scanned partition paths; it does not prove every driver is present in the 5.10 tree.
- System-image firmware paths were empty because firmware belongs in the vendor image. A new vendor-side firmware inventory is queued in the updated audit workflow; do not claim firmware coverage complete until that artifact is checked.
- The extracted ArrowOS `init.rc` explicitly creates memcg interfaces, exposes `memory.pressure_level` to system, starts userspace `lmkd`, and grants `system_server` access to `/sys/block/zram0/idle` and `/sys/block/zram0/writeback`. This confirms PSI/memcg and ZRAM writeback interfaces are part of the ROM contract. Keep `CONFIG_ZRAM_WRITEBACK=y`; it provides the interface but does not itself schedule page writes. Android system_server controls runtime policy.
- The same init tree creates `/dev/stune` groups and writes `schedtune.boost` / `schedtune.prefer_idle`. The selected Linux 5.10 source has no legacy `kernel/sched/tune.c` or schedtune cgroup implementation. UCLAMP is enabled and now CI-gated (`CONFIG_UCLAMP_TASK`, `CONFIG_UCLAMP_TASK_GROUP`), but it is not a drop-in guarantee for the old `/dev/stune` ABI. Port schedtune carefully from the Beryllium 4.9 reference or provide a verified init fallback; do not claim scheduler compatibility yet.
- Android init also uses CPU cgroups, cpusets, cgroup scheduling and uclamp. The build script and CI now explicitly gate `CONFIG_CPUSETS`, `CONFIG_CGROUP_SCHED`, `CONFIG_UCLAMP_TASK` and `CONFIG_UCLAMP_TASK_GROUP` alongside PSI/memcg.
- POCO F1 internal storage is UFS 2.1, confirmed by Xiaomi's specification and the ROM boot path `androidboot.boot_devices=soc/1d84000.ufshc`. MMC/SDHCI remains for removable microSD, not primary `/data`. The ZRAM backing loop file lives under `/data/per_boot` on UFS. Keep the writeback interface for fs_mgr and test runtime I/O latency/endurance on device.



## Per-board touch, panel and firmware audit — run #23

Audit run #23: https://github.com/synarwars/SynThink-5.10/actions/runs/49665453146 (all audit steps succeeded).

- All five Beryllium DTB variants contain both I2C touch nodes: Novatek at address `0x62` (`novatek,NVT-ts`, status `ok`) and FocalTech at `0x38` (`focaltech,focal`, status defaults to enabled).
- The raw DTB properties are more detailed than the first JSON inventory showed. Novatek includes `novatek,reset-gpio`, `novatek,reset-tddi`, `novatek,irq-gpio`, `vddio-supply`, `lab-supply`, `ibb-supply`, active/suspend pinctrl states, and two configuration children selecting `novatek_nt36672_e10_hw01.fw` or `...hw02.fw` by vendor/hardware revision. FocalTech includes `focaltech,reset-gpio`, `focaltech,irq-gpio`, 10-point touch, 1080x2246 coordinates, project `e10`, lockdown address `0x1fa0`, cutoff-power and the same three supply rails/pinctrl states.
- The Beryllium 4.9 reference Novatek driver matches `novatek,NVT-ts` and consumes those vendor-specific reset/IRQ/regulator/config/firmware properties. The current 5.10 patch only adds the `novatek,nt36672a` OF alias and changes the selected DTS string. It does **not** yet port the full Beryllium power/reset/pinctrl/firmware behavior. Do not mark NVT operational yet.
- The Beryllium 4.9 FocalTech driver matches `focaltech,focal` and consumes the exact DT properties listed above. It is a multi-file vendor driver with firmware/gesture/ESD/power and suspend/resume code; its early-suspend and Xiaomi-specific hooks need a deliberate Linux 5.10 port. The generic EDT FT5x06 driver is not a substitute.
- The five Beryllium DTBs describe four panel variants: Tianma NT36672A video (1080x2246), Tianma RM69299 command (1080x2248), EBBG FT8716 video (1080x2160), and EBBG FT8719 video (1080x2246). The 5.10 DTS currently selects Tianma NT36672A only. EBBG display paths and Tianma command-mode RM69299 remain unimplemented. The ROM's MDSS multi-panel descriptor database includes all four; panel selection still needs to be resolved from actual hardware/MDSS behavior, not guessed from the presence of descriptors.
- Vendor EXT4 contains 17 firmware files under `/firmware`: Adreno 630 GMU/SQE/ZAP, IPA, camera ICP and TAS2559 DSP firmware. The vendor module scan still finds zero `.ko` files in checked paths.
- The fstab's `/vendor/firmware_mnt`, `/vendor/bt_firmware`, `/vendor/dsp` and `/mnt/vendor/persist` are separate `modem`, `bluetooth`, `dsp` and `persist` partitions, not payloads inside the nine-entry ROM ZIP. Preserve these device firmware partitions; the next audit now hashes the 17 vendor-image firmware blobs. Runtime modem/BT/DSP firmware compatibility remains to be tested.


## Next engineering stages

1. Obtain one non-cancelled green CI run from the latest source/framework revision, including Kconfig dependency checks, `vmlinux`, modules target, DTB, ELF/FDT validation and checksums.
2. Review the vendor firmware inventory from the next audit run; system-side DLKM audit #19 found no loadable modules, and the vendor-side scan also found none in its checked module paths.
3. Match all five Beryllium DTB board variants and the actual device board ID; preserve variant-specific P0 behavior.
4. Port and validate FocalTech/Novatek touch support and the Tianma display path.
5. Validate UFS 2.1/loop/ZRAM backing, EXT4/F2FS, dm-verity/AVB, dm-crypt/default-key, ICE/fscrypt inline crypto, Binder/Ashmem, SELinux, USB, audio, Wi-Fi, Bluetooth, modem, camera and sensors.
6. Integrate KernelSU and test Magisk ramdisk compatibility.
7. Only after a clean device boot, proceed with performance backports (MGLRU/LMK if still appropriate) and runtime tuning.


### Root framework compatibility notes — 2026-12-15

- Magisk support is a boot/ramdisk and Android init integration task, not a kernel `CONFIG_MAGISK` toggle. Preserve the ArrowOS v1 boot header, ramdisk contents, fstab, first-stage init and SELinux behavior; validate Magisk-patched boot image only after a known-good 5.10 kernel boot image exists.
- The current `beryllium_defconfig` does not explicitly enable `CONFIG_KPROBES`. The official KernelSU non-GKI integration guide is archived and states that upstream non-GKI integration support ended at KernelSU v1.0; its documented last supported integration version is v0.9.5 and kprobe mode requires `CONFIG_KPROBES`, `CONFIG_HAVE_KPROBES` and `CONFIG_KPROBE_EVENTS`. Therefore do not blindly integrate the latest KernelSU mainline into this non-GKI POCO F1 kernel. Choose a pinned compatible implementation only after baseline boot, then test kprobe reliability or use a reviewed manual integration. See https://github.com/tiann/KernelSU/blob/main/website/docs/guide/how-to-integrate-for-non-gki.md and https://kernelsu.org/guide/faq.html.
- KernelSU and Magisk must be tested separately and together only after init, SELinux, overlayfs and module loading are verified. Root compatibility is not proven by compiling `vmlinux`.


## Scheduler and touch integration follow-up

- CI now requires the ROM-facing Android memory/scheduler interfaces already enabled in the defconfig: PSI, memcg, cpusets, cgroup scheduling, UCLAMP task and UCLAMP task groups.
- The ROM's legacy `/dev/stune` interface remains absent from this Linux 5.10 source. UCLAMP covers newer CPU utilization clamping, but does not automatically satisfy legacy schedtune sysfs/cgroup writes. Porting schedtune from 4.9 is a separate, high-risk scheduler change and is deferred until the baseline boots; a compatible init fallback may be safer if vendor behavior permits.
- The new NT36672A OF-match patch is only a binding correction. Before claiming touch support, compare the selected DTS's `reset-gpio`, `vdd-supply`, IRQ and pinctrl properties with the driver's gpiod/regulator expectations and the original ROM DTB. FocalTech FT8719 remains a separate driver port.


## Latest CI and hardware-port recheck — 2026-12-15

### Kernel build validation

- Run #92, ID 49664849624, completed with failure in the configuration gate before compilation: the workflow required CONFIG_MMC_CRYPTO=y. That symbol is not defined in the checked-out beryllium-android-5.10 branch's drivers/mmc/core/Kconfig. The failure is a bad requirement, not a compiler error.
- POCO F1 internal storage is UFS 2.1, confirmed by Xiaomi's official specifications and the ROM boot command line androidboot.boot_devices=soc/1d84000.ufshc. The correct ICE path to gate is SCSI_UFSHCD + SCSI_UFS_QCOM + SCSI_UFS_CRYPTO + block inline encryption; MMC/SDHCI is for removable-card/peripheral support. Do not re-add MMC_CRYPTO to this branch's requirements.
- Current build script/workflow use the UFS crypto path, zram writeback plus loop support, and check touchscreen prerequisites. Run #106, ID 49665200306, was later cancelled before a job was provisioned; it provides no validation.

### ROM system/DLKM audit #20

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49664875869 — all audit steps succeeded.
- System EXT4 is clean. /system_dlkm is empty; /vendor_dlkm and /odm_dlkm contain only etc symlinks and no lib/modules directories. The module inventories for system and vendor are empty; no .ko/.ko.xz/.ko.gz/.ko.zst files were found in the inspected system/vendor/odm module paths.
- This reinforces that the ROM's device drivers are expected to be built into its 4.9 kernel, so the 5.10 replacement must include required hardware drivers as built-ins or deliberately provide a tested replacement module path.

### Input/display and scheduler gaps

- Detailed ROM touchscreen properties and port order are now recorded in docs/bringup/INPUT_DISPLAY_PORTING.md. Each of the five Beryllium FDTs contains both the Novatek 0x62 and FocalTech 0x38 nodes, but their vendor-specific regulator/GPIO properties and opposite reset polarities must be translated correctly.
- The 5.10 NT36XXX driver contains NT36672A chip support, but its current OF match and generic reset/regulator consumers do not directly match the ROM's novatek,NVT-ts node. FocalTech FT8719 has no matching driver in the 5.10 tree. No compatible-only alias is considered a complete port.
- Android hw-init.rc writes both uclamp controls and legacy /dev/stune schedtune boost/prefer_idle groups. The defconfig enables UCLAMP_TASK/UCLAMP_TASK_GROUP, but the selected 5.10 source lacks the legacy schedtune cgroup implementation. UCLAMP is not a complete substitute for schedtune. This is a performance compatibility gap to port or resolve through a tested init fallback before claiming scheduler behavior matches the ROM.
- Android userspace LMKD is present and configured around PSI. Keep PSI/memcg/cgroups and the existing LMKD path; do not blindly replace it with Simple LMK.

### Current truth status

- Kernel compile: run #43 compiled vmlinux, modules target and one DTB; its old final verification failed on empty modules.list.
- Full green baseline: not yet proven. Runs #106, #123 and #124 were cancelled before a job completed. Latest run #127 (49666289116) is pending; no build result is claimed.
- ROM partition audit: system and vendor EXT4 checks pass; no loadable kernel modules found in the inspected DLKM paths.
- Touchscreen/display: prerequisites configured, actual controller bindings/drivers still need porting and device tests.
- Scheduler compatibility: uclamp available; legacy schedtune interface missing.
- Physical POCO F1 boot on ArrowOS 13: not tested. Image.gz remains deferred.


## Latest verified update — 2026-12-15 22:48 UTC

### ROM audit #20 complete

- Run #20: https://github.com/synarwars/SynThink-5.10/actions/runs/49664875869 — all steps succeeded.
- The system EXT4 image passes `e2fsck -fn` (exit 0). The reconstructed 3 GiB image has 3,589/193,536 files and 385,266/774,003 blocks used. The transfer-list header/range discrepancy remains recorded in the audit output; do not discard it.
- The system-side module inventory is empty: no `.ko`, `.ko.xz`, `.ko.gz` or `.ko.zst` files. `/system_dlkm` is empty; `/vendor_dlkm` and `/odm_dlkm` contain only `etc`; no `modules.load`, `modules.dep` or `modules.alias` files were found at the checked paths. Vendor module inventory is also empty.
- The system partition firmware scan found no firmware files. This is not proof that the device has no firmware dependencies: the ROM fstab mounts `/vendor/firmware_mnt` from a separate VFAT firmware partition, and the supplied ROM ZIP does not include that partition image. Firmware availability must be verified from the actual device/firmware package before boot.
- Android init scripts confirm `lmkd` is started as a userspace service, expose PSI/memcg and swap controls, and set permissions on ZRAM `idle` and `writeback` sysfs nodes. Preserve this interface. Do not replace LMKD with Simple LMK blindly.
- `hw-init.rc` also uses legacy `/dev/stune` cgroups and `schedtune.boost`/`schedtune.prefer_idle`. The checked-out 5.10 source does not include the old schedtune implementation; UCLAMP is not a guaranteed drop-in replacement. This is a real Android init compatibility gap to resolve by a reviewed schedtune backport or a tested userspace/init adaptation.

### Storage correction and latest build candidate

- POCO F1 internal storage is UFS 2.1, confirmed by Xiaomi's official specifications and the ROM boot command line `androidboot.boot_devices=soc/1d84000.ufshc`. MMC/SDHCI is retained for removable-card support; it is not the primary `/data` path.
- The build framework now requires the actual UFS path (`SCSI_UFSHCD`, `SCSI_UFSHCD_PLATFORM`, `SCSI_UFS_QCOM`, `SCSI_UFS_CRYPTO`) and does not require the nonexistent `MMC_CRYPTO` symbol. It retains loop/ZRAM writeback support for Android fs_mgr's `/data/per_boot/zram_swap` backing file.
- Build #120 (49665740414) was cancelled by a subsequent workflow update before it produced compile evidence.
- Build #121 (49665753152) is the latest candidate after restoring the UFS 2.1 requirements and removing `MMC_CRYPTO`; it was pending with no job allocated at the last check. Do not count it as a successful build until its job and final verification complete.
- The build script prints resolved Kconfig dependency states after `olddefconfig`. If `CONFIG_ZRAM_WRITEBACK` is pruned, it continues the core compile for diagnostics; the final workflow verification still fails the gate and prints dependency states. This is diagnostic behavior, not a relaxation of the required ROM backing-device interface.

### Remaining hardware/boot gates

- No modules in the ROM partitions means the 5.10 build must supply all needed device drivers built-in or through a separately verified module plan.
- Confirm the physical display variant: Tianma NT36672A has a candidate 5.10 panel driver; EBBG FT8716/FT8719 panel drivers are not present in the current panel directory. The ROM's DTB database lists both families.
- Port and validate the ROM's FocalTech `focaltech,focal` and Novatek `novatek,NVT-ts` touchscreen bindings, including regulator, reset, IRQ and PM behavior; compatible-string aliasing alone is insufficient.
- Preserve Android init's scheduler expectations (`schedtune` or an explicitly tested UCLAMP adaptation), PSI/LMKD, SELinux policy loading, VINTF, UFS/ICE encrypted userdata and firmware mounts.
- Magisk ramdisk integration and non-GKI KernelSU integration remain deferred until the first complete base boot. The official non-GKI KernelSU guide is archival and documents v0.9.5 as the last supported integration version; do not blindly add current mainline KernelSU.

`Image.gz` remains deferred. No physical-device boot, encrypted `/data` mount, panel/touch test, root test or runtime stutter measurement has been completed.


## Android scheduler and blkio config gate — 2026-12-15

- ROM hw-init.rc writes scheduler sysctls sched_tunable_scaling, sched_latency_ns, sched_wakeup_granularity_ns and sched_child_runs_first. In this 5.10 branch, the first three are registered only with CONFIG_SCHED_DEBUG; sched_child_runs_first is unconditional. The build script now enables DEBUG_KERNEL and SCHED_DEBUG, and CI verifies both.
- ROM hw-init.rc creates /dev/blkio/background and writes blkio.weight, blkio.bfq.weight and blkio.group_idle. The build script now enables and checks BLK_CGROUP, IOSCHED_BFQ and BFQ_GROUP_IOSCHED, plus CPUSETS, CGROUP_SCHED, CGROUP_FREEZER, CGROUP_CPUACCT, UCLAMP_TASK, UCLAMP_TASK_GROUP and SCHEDSTATS.
- Legacy /dev/stune remains a separate gap: the 5.10 tree does not contain schedtune.c/cgroup support. UCLAMP and scheduler debug sysctls do not implement schedtune.boost/prefer_idle. The port plan is in docs/bringup/SCHEDULER_COMPATIBILITY.md; do not claim complete scheduler compatibility until it is implemented or a tested init adaptation is available.
- Build runs #123 (49666088005) and #124 (49666113023) were cancelled before a job was provisioned; neither provides validation. Latest run #127, ID 49666289116, was cancelled before a job was provisioned: https://github.com/synarwars/SynThink-5.10/actions/runs/49666289116. No compile/config result exists for this run; the expanded baseline still needs a non-cancelled Actions execution.
- The latest workflow summary now reports cgroups/uclamp/scheduler sysctl checks and keeps Image.gz deferred.


## Camera and final ROM service inventory — 2026-12-15

- The checked-out 5.10 tree has no MSMB_CAMERA/camera_v2 vendor stack and no enabled SDM845 camera VFE path. Its generic CAMSS Makefile contains VFE 4.1/4.7 objects, not proof of SDM845 VFE 480 support. The Beryllium 4.9 reference has the downstream MSM camera_v2 tree (CCI, CSIPHY, CSID, ISP/VFE, CPP, JPEG, sensors, actuator/EEPROM/OIS/flash). Do not enable generic CAMSS blindly; map the vendor camera HAL, sensor graph, CSI lanes, clocks, regulators and firmware first.
- The expanded vendor metadata audit #33 (49666658601) completed successfully and extracted vendor VINTF, init rc, ueventd, SELinux contexts and HAL directories. The vendor manifest declares audio, Bluetooth, camera provider 2.4, GNSS, graphics composer, sensors, Goodix/fingerprint extensions, health, keymaster, gatekeeper, neural networks, radio/IMS and other QTI services.
- Camera is a feature-completeness gap rather than an immediate boot-to-system blocker. Keep camera porting after the base kernel, display/touch and storage paths are validated.
- The vendor audit found camera.qcom.so plus IMX363/OV7251/S5K3T1/S5K5E8YX sensor modules and device nodes /dev/msm_camera, /dev/video, /dev/media, /dev/v4l-subdev, /dev/jpeg and /dev/cvp. The current 5.10 branch has no MSMB_CAMERA/camera_v2 stack, so camera support is not present merely because generic V4L2 or CAMSS exists.
- Vendor fingerprint HALs include FPC and Goodix implementations; VINTF exposes Goodix fingerprint extensions and SELinux contexts for /dev/vfsspi and /dev/goodix_fp. The current 5.10 source has no matching FPC1020/Goodix/QBT1000 driver in the checked-out tree. Battery/charger/haptics also need specific driver inventory; only generic QCOM PON/regulator support is confirmed.
- Full HAL ↔ kernel mapping is documented in docs/bringup/VENDOR_HAL_DRIVER_MATRIX.md.


## Vendor HAL inventory #33 completed — 2026-12-15

- Audit #33 (49666658601) completed successfully. Artifact includes vendor VINTF manifest, vendor init rc files, ueventd rules, SELinux contexts, build.prop and HAL directory listings.
- The vendor manifest declares camera provider 2.4, audio 6.0, Bluetooth 1.0/2.1, GNSS 2.1, sensors 1.0, graphics composer 2.3, health 2.1, keymaster 3.0, gatekeeper 1.0, neural networks 1.3, radio/IMS, Goodix fingerprint extension and QTI power/sensor services.
- Vendor camera stack includes camera.qcom.so and sensor module descriptors for IMX363, OV7251, S5K3T1 and S5K5E8YX. Ueventd expects /dev/msm_camera, /dev/video, /dev/media, /dev/v4l-subdev, /dev/jpeg and /dev/cvp nodes. Current 5.10 source lacks MSMB_CAMERA/camera_v2 and a confirmed SDM845 VFE stack.
- Fingerprint vendor support includes FPC and Goodix HAL libraries, Goodix extension VINTF and SELinux labels for /dev/vfsspi and /dev/goodix_fp; the 5.10 tree currently has no matching FPC/Goodix/QBT1000 driver. Sensor and power/charger/haptics interfaces also need device-specific driver mapping.
- Full subsystem mapping and port order: docs/bringup/VENDOR_HAL_DRIVER_MATRIX.md.



## Reproducible DTB and firmware audit #32

- Audit #32: https://github.com/synarwars/SynThink-5.10/actions/runs/49666292466 — completed successfully.
- The workflow decompiles all 17 appended FDTs with `dtc` and stores the Novatek/FocalTech node blocks in the artifact. The five Beryllium variants consistently expose Novatek `novatek,NVT-ts` at I2C 0x62 and FocalTech `focaltech,focal` at I2C 0x38, with vendor-specific reset, IRQ, regulator, pinctrl and firmware-selection properties.
- Vendor firmware inventory contains 17 files and 17 SHA-256 entries. The separate modem and Bluetooth VFAT partitions are not in the ROM ZIP and must be preserved from the device.
- This audit validates the ROM inputs and their hashes; it does not prove the corresponding 5.10 drivers load or work.


## Latest CI and feature-parity checkpoint — 2026-12-15 22:51 UTC

### Verified green core build #83

- Run #83: https://github.com/synarwars/SynThink-5.10/actions/runs/49664636452 — all 9 build/verification steps passed.
- It produced `vmlinux`, the Beryllium DTB, module inventory, config and SHA256 checksums. Module count was 0; this is valid for an all-built-in driver configuration.
- Its generated config confirms `CONFIG_ZRAM=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_ZRAM_WRITEBACK=y`, `CONFIG_BLK_DEV_LOOP=y`, `CONFIG_SCSI_UFSHCD=y`, `CONFIG_SCSI_UFS_QCOM=y`, `CONFIG_SCSI_UFS_CRYPTO=y`, `CONFIG_BLK_INLINE_ENCRYPTION=y`, `CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y`, `CONFIG_DM_VERITY_AVB=y`, `CONFIG_UCLAMP_TASK=y`, `CONFIG_UCLAMP_TASK_GROUP=y`, and the Tianma/NT36XXX config gates.
- This run is a valid core compile/config milestone, but its source revision predates the current KernelSU KPROBES gates and the final NT36672A binding patch. Its artifact shows `CONFIG_KPROBES` disabled. Do not treat it as validation of the current root prerequisites or touchscreen port.

### Compile-success / verifier-failure build #102

- Run #102: https://github.com/synarwars/SynThink-5.10/actions/runs/49665048132.
- The compile step passed, including final `vmlinux` link, modules/modpost and DTB. The overall job failed only because the final verifier required nonexistent `CONFIG_MMC_CRYPTO=y`; Beryllium uses UFS 2.1 for internal storage, and the correct 5.10 interface is `CONFIG_SCSI_UFS_CRYPTO=y` with block inline encryption/fscrypt inline crypto.
- The unsupported MMC crypto requirement was removed. The verifier now checks UFS crypto, initrd/ramdisk, SELinux/Binder, PSI/memcg, cpusets/UCLAMP and KPROBE prerequisites.

### Current build #136

- Run #136: https://github.com/synarwars/SynThink-5.10/actions/runs/49667440739.
- Host dependencies and pinned Neutron Clang installation passed; source checkout completed. The build step failed before Kconfig/compilation because GNU `patch` misread the Git email-format NT36672A patch preamble as file-creation headers. No compiler or kernel source error occurred.
- The script now uses `git apply --check` followed by `git apply`, and CI runs `git apply --numstat` as a patch-format preflight before installing the toolchain. This prevents wasting a full build on malformed patch input.

### Vendor HAL audit #33

- Run #33: https://github.com/synarwars/SynThink-5.10/actions/runs/49666658601 — all audit stages passed.
- The ROM vendor VINTF and ueventd/SELinux inventory was expanded. The matrix is documented in `docs/bringup/VENDOR_HAL_DRIVER_MATRIX.md`.
- Current 5.10 tree has substantial feature gaps beyond the core kernel: no downstream SDM845 MSM camera_v2/VFE170 stack, no matching Goodix/FPC/QBT1000 fingerprint drivers, and incomplete sensor/context-hub and battery/charger/haptics support. These are not fixed by enabling generic CAMSS or compiling `vmlinux`.
- Audio, Wi-Fi, Bluetooth, USB and some display frameworks have config support, but firmware names, device nodes, HAL ABI and hardware operation remain unverified. Adreno 630 ZAP naming differs between current DTS and ROM firmware; preserve the legacy KGSL/PIL loading contract or map the firmware explicitly.

### Next safe order

1. Let build #136 finish without further build-workflow edits; resolve any exact Kconfig/patch failure from its logs.
2. Review the latest ROM audit artifact for per-board touch properties and firmware hashes.
3. Port NVT and FTS using the exact Beryllium vendor DT properties, regulators, firmware and PM semantics; the current NT36672A OF alias alone is not sufficient.
4. Resolve panel selection across Tianma NT36672A/RM69299 and EBBG FT8716/FT8719 variants.
5. After the base boot path is proven, port camera_v2, fingerprint, sensors, battery/charger/haptics and secure-world dependencies required by the vendor HAL.
6. Integrate KernelSU in the exact 5.10 source and test Magisk ramdisk separately. Config prerequisites are not root integration.



### Current build #142 after patch-format correction

- Run #142: https://github.com/synarwars/SynThink-5.10/actions/runs/49667899285.
- The new patch-format preflight passed. Host dependency installation was in progress at the latest check; source checkout, kernel compile and final verification are still pending.
- This run is the first candidate to test the NT36672A patch using `git apply` rather than GNU `patch`. It must still pass Kconfig gates (including KPROBES), compile `vmlinux`, modules and DTB, and pass the final artifact/checksum verification.


## Patch application and audit parser retry — 2026-12-15 22:55 UTC

- Build #142 (`49667899285`) passed the patch-format preflight but failed during source compilation because GNU `patch` misinterpreted the mail-format patch. The workflow now uses Git's `git apply --check`/ `git apply`; the patch was also corrected to include complete two-file unified-diff headers and accurate hunk counts.
- Build #150 (`49668265610`): current retry. Patch-format preflight passed; host dependency installation is in progress. This run tests the corrected patch content and application method. No kernel compile result yet.
- ROM audit #42 (`49667762572`) failed in the boot-image inventory parser with `TypeError: decode_fdt_value() takes 1 positional argument but 2 were given`. The decoder now accepts the property key so GPIO/supply cells can be decoded correctly, and a Python syntax preflight was added.
- ROM audit #46 (`49668271675`): all stages passed, including vendor, system and system_ext reconstruction. The system_ext image is 832 MiB and `e2fsck -fn` exited 0; its VINTF, init, permissions and SELinux policy inventory was extracted. No system_ext modules or firmware files were found.



## System_ext audit #46 completed — 2026-12-15

- Run #46: https://github.com/synarwars/SynThink-5.10/actions/runs/49668271675 — all 10 audit stages succeeded.
- system_ext reconstructed to 872,415,232 bytes (832 MiB); e2fsck exit 0, 97,119 of 209,612 blocks used. The transfer-list header/range discrepancy is retained in the audit report and the reconstructed EXT4 filesystem geometry checks clean.
- system_ext contains QTI telephony framework JARs, DPM, IMS service libraries, WFD service, init rc files, VINTF manifest, permissions and system_ext SELinux policy/context files. No system_ext kernel modules or firmware files were found.
- Combined with the earlier system/vendor audit, the supplied ROM ZIP has no loadable kernel modules in system, system_ext or vendor DLKM paths. Preserve the UFS/ICE, SELinux, Binder, QMI/IMS and VINTF dependencies in the 5.10 port.


## Build #151 live checkpoint — 2026-12-15

- Run #151 (49668267558) is now in the configure/compile step. Steps 1–6 (runner, framework checkout, patch-format preflight, host dependencies, Neutron Clang and 5.10 source checkout) all completed successfully.
- Run #150 (49668265610) failed before Kconfig because the intermediate Python replacement heredoc lacked its closing `PY`; this is a build-script syntax failure, not a compiler failure. The current script uses the corrected canonical `git apply --check` / `git apply` path.
- The build still needs to finish step 7 and pass step 8 output/config/checksum verification. No `vmlinux`/DTB result is claimed for #151 yet.
- ROM audit #46 (49668271675) completed successfully, including system_ext reconstruction and clean EXT4 check.

## Explicitly deferred

- `Image.gz` generation.
- Boot image repacking and flashable ZIP packaging.
- Performance tuning claims until real-device testing.

## Truth status

The earlier core compile and DTB generation have succeeded, but the complete current baseline has not yet passed a non-cancelled end-to-end CI run. ROM system/vendor filesystems have passed e2fsck checks, but DLKM/firmware follow-up remains pending. Touchscreen, display, radio, storage/encryption runtime, root and physical boot are not yet verified. Do not flash an unverified image.


### Encrypted userdata / inline crypto note

- ArrowOS fstab requests `fileencryption=ice` for `/data`. This kernel branch's `drivers/mmc/core/Kconfig` does not expose `CONFIG_MMC_CRYPTO`, and its `sdhci-msm.c` does not currently provide a confirmed MMC crypto-engine integration. Do not add a nonexistent symbol to CI.
- The 5.10 config does provide `CONFIG_FS_ENCRYPTION`, `CONFIG_FS_ENCRYPTION_INLINE_CRYPT`, `CONFIG_BLK_INLINE_ENCRYPTION` and `CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK`. The fallback is a candidate path for encrypted userdata compatibility, but it must be validated with the ROM's actual fscrypt policy and a real encrypted `/data` mount.
- Build run #92 (Actions ID `49664849624`) confirmed that `CONFIG_MMC_CRYPTO` is not a valid symbol in this source branch: `olddefconfig` completed, then the explicit requirement failed before compilation. Removed that unsupported gate and instead require the actual in-tree inline-crypto fallback symbol. This is a correction to the test contract, not a claim that ICE hardware acceleration is supported.
- UFS crypto symbols in the generic defconfig are not evidence of hardware crypto on POCO F1; Beryllium's primary storage path is UFS 2.1 via the Qualcomm UFS host driver. Keep the Qualcomm UFS host, UFS crypto, block inline-encryption fallback and loop-device checks as the primary storage gates. MMC/SDHCI remains optional for removable-card or peripheral paths; do not require MMC_CRYPTO.


## Authoritative status update — 2026-12-15 (latest recheck)

This section supersedes earlier conflicting notes below it. Always use the latest CI runs and config source, not older historical status statements.

### CI results and current runs

- Run #43, ID `49661218037`: the compile step successfully built and linked `vmlinux`, the modules target and the Beryllium DTB. The overall workflow failed afterward because its old verification step used `test -s out/dist/modules.list`; the inventory file was correctly present but empty. This is not proof of a fully green workflow, and the #43 config did not yet include the later ZRAM baseline.
- Run #71, ID `49664360967`: cancelled during source checkout before compilation.
- Run #83, ID `49664636452`: was observed in the compile/configure step. It was triggered before the unsupported `MMC_CRYPTO` symbol was removed from the 5.10 branch requirements; do not count it as final validation.
- Run #85, ID `49664651881`: cancelled during host dependency setup before compilation.
- Run #103, ID `49665073501`: queued/pending after the MMC symbol cleanup and CI checks update. This is the current clean validation candidate: https://github.com/synarwars/SynThink-5.10/actions/runs/49665073501
- No successful full green build of the expanded configuration is claimed yet. Check the exact step result and artifacts before advancing the compile gate.

### Current ZRAM and UFS 2.1 contract

- ArrowOS fstab entry is `/dev/block/zram0 none swap defaults zramsize=3221225472,max_comp_streams=8,zram_backingdev_size=512M`.
- Android 13 fs_mgr creates `/data/per_boot/zram_swap`, attaches a loop device, then writes its path to `/sys/block/zram0/backing_dev`. Therefore the kernel needs built-in `CONFIG_ZRAM_WRITEBACK=y` and `CONFIG_BLK_DEV_LOOP=y` for this fstab backing-device path. Merely compiling this interface does not initiate page writeback; userspace must request that operation.
- Current build script enables/checks `SWAP`, `ZSMALLOC`, `ZRAM`, `ZRAM_WRITEBACK`, `BLK_DEV_LOOP`, `MMC`, `MMC_BLOCK`, SDHCI MSM and the LZO/LZ4 crypto backends. MMC block/SDHCI options are retained for removable-card/peripheral compatibility; they are not the primary /data storage path.
- `MMC_CRYPTO` was removed from the required list because it is not defined in the checked-out `beryllium-android-5.10` branch's `drivers/mmc/core/Kconfig`. Do not add a symbol merely because it exists in another kernel tree. Inline encryption must be validated against this branch's actual Qualcomm UFS/ICE implementation and runtime fstab.
- On Beryllium UFS 2.1, do not enable any automatic/per-process ZRAM writeback policy without device-side latency and flash-write measurements.

### ROM boot, board and driver compatibility

- The ROM boot image is Linux `4.9.337-Etude-Op.13-No.2`; target remains Linux 5.10 on the same ArrowOS 13 userspace/vendor environment. This is a cross-kernel bring-up, not a claim that 4.9 vendor kernel modules can be loaded into 5.10.
- Vendor EXT4 reconstruction and `e2fsck` passed. No kernel modules were found in the audited vendor DLKM locations. The system image contains `system_dlkm` and `vendor_dlkm` directories; the downloaded combined audit artifact had ZIP local-header/CRC errors for some system-audit entries, so system-side module and init/VINTF/SELinux inventories must be rerun or read from a clean artifact before closing that audit.
- The ROM boot image contains five Beryllium board DTB variants (P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1). The current 5.10 DTS board ID maps to MP v2.1 only. Confirm the actual phone board ID before final DTB selection; P0 v2 has additional SoC-compatible/property differences and must not be cloned blindly.
- ROM DTBs include `novatek,NVT-ts` and `focaltech,focal` touchscreen compatibles. The current 5.10 DTS instead uses `novatek,nt36525`, which matches the in-tree NT36XXX driver's current OF table but is not the ROM compatible. The driver source has NT36525/NT36672A handling, but reset GPIO, regulator names, IRQ and suspend/resume behavior still need reconciliation.
- The current 5.10 defconfig does not enable a Beryllium FocalTech driver matching `focaltech,focal`. A reference FocalTech driver exists in the Beryllium 4.9 tree, but it has not yet been ported or runtime-tested. Do not add a compatible alias without confirming controller/protocol and board variant.
- The 5.10 DTS selects Tianma `tianma,nt36672a`; the physical panel and reset/power/DSI timing must be confirmed against the phone before treating display support as complete.

### Root, boot and performance gates

- Magisk is a boot/ramdisk/init integration, not a kernel config switch. KernelSU is not yet integrated and tested in this non-GKI Linux 5.10 tree. Root support is not claimed.
- Keep Android boot-critical paths enabled and checked: EXT4/F2FS/VFAT, DM verity/crypt/default-key, fscrypt inline encryption, Binder/BinderFS, ashmem, SELinux, USB/DWC3/Type-C, Qualcomm RPMh/LLCC/GENI/SMEM/SMP2P, I2C/GPI-DMA, regulators, touchscreen and DRM panel.
- MGLRU and Simple LMK are not yet ported into this source. Performance work must follow a successful base boot; no-stutter claims require actual device tests under memory pressure, thermal load and sustained storage I/O.
- `Image.gz` generation, boot image repacking and flashable packaging remain deferred by instruction. No physical-device boot has been tested. Do not flash an unverified build.


## Android init scheduler and LMKD findings — 2026-12-15

- System audit #15 (`49664569765`) completed successfully. Its artifact includes the ROM's `lmkd.rc`, `llkd.rc`, `hw-init.rc`, VINTF manifest, device compatibility matrix, platform SELinux CIL and file contexts. System EXT4 `e2fsck -fn` returned exit 0.
- `lmkd.rc` starts Android userspace `/system/bin/lmkd`; the ROM is not asking for a kernel Simple LMK replacement. It exposes PSI/memory-pressure-related LMKD properties. Preserve PSI, memcg and cgroup functionality and test the existing LMKD path first.
- `hw-init.rc` creates `/dev/cpuctl` groups and writes `cpu.uclamp.min` / `cpu.uclamp.latency_sensitive`; the 5.10 defconfig already enables `CONFIG_UCLAMP_TASK=y` and `CONFIG_UCLAMP_TASK_GROUP=y`.
- The same init script also creates `/dev/stune` groups and writes `schedtune.boost` / `schedtune.prefer_idle`. The selected 5.10 source does not contain `kernel/sched/tune.c` or the legacy schedtune cgroup implementation. UCLAMP is not a drop-in guarantee for the old `/dev/stune` interface. This remains a compatibility gap to port from the Beryllium 4.9 reference or resolve through a proven init fallback.
- `hw-init.rc` also writes scheduler sysctls (`sched_tunable_scaling`, `sched_latency_ns`, `sched_wakeup_granularity_ns`, `sched_child_runs_first`). These nodes must be verified in the built kernel and checked at runtime; this is separate from schedtune cgroups.
- Legacy source reference: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/kernel/sched.
- System-side `system_dlkm` / legacy module scan was added to the ROM audit workflow; run #20 (`49664875869`) is pending. Do not conclude there are no system modules until that report completes.


### Storage hardware correction — POCO F1 uses UFS 2.1

- Xiaomi's official POCO F1 specification lists 64/128 GB storage as UFS 2.1: https://www.mi.co.id/id/poco-f1/specs/ . Earlier notes describing the primary storage as eMMC/SDHCI were incorrect and are superseded by this correction.
- The 5.10 defconfig enables `CONFIG_SCSI_UFSHCD`, `CONFIG_SCSI_UFSHCD_PLATFORM`, `CONFIG_SCSI_UFS_QCOM`, `CONFIG_SCSI_UFS_CRYPTO`, `CONFIG_BLK_INLINE_ENCRYPTION` and `CONFIG_FS_ENCRYPTION_INLINE_CRYPT`. The build gate now checks the Qualcomm UFS host/crypto path and removes the unsupported `CONFIG_MMC_CRYPTO` symbol.
- `CONFIG_BLK_DEV_LOOP` and `CONFIG_ZRAM_WRITEBACK` remain required for ArrowOS's 512 MiB ZRAM backing file; this loop device is created on `/data` and does not change the underlying UFS requirement. Enabling the kernel interface alone does not initiate writeback; keep any automatic policy disabled until runtime measurements.


## Primary storage correction — 2026-12-15

- Corrected earlier eMMC assumption: the audited ArrowOS boot command line contains `androidboot.boot_devices=soc/1d84000.ufshc`, identifying the Qualcomm UFS host as the primary boot/userdata storage path.
- The ROM fstab separately exposes `/storage/sdcard1` through `/devices/platform/soc/8804000.sdhci/mmc_host*`; keep MMC/SDHCI enabled for removable SD, but do not treat it as the `/data` path.
- The Beryllium defconfig has `CONFIG_SCSI_UFSHCD=y`, `CONFIG_SCSI_UFSHCD_PLATFORM=y`, `CONFIG_SCSI_UFS_QCOM=y`, `CONFIG_SCSI_UFS_CRYPTO=y`, `CONFIG_BLK_INLINE_ENCRYPTION=y` and fallback support. This is the correct compile-time baseline for the ROM's `fileencryption=ice` request; actual ICE hardware behavior and encrypted userdata mount still require a device test.
- ZRAM's 512 MiB backing file resides under `/data/per_boot`, so its runtime I/O lands on UFS. Keep the kernel writeback interface available for fs_mgr compatibility, but do not schedule automatic writeback until UFS latency/endurance are measured.

- Official Xiaomi specification confirms POCO F1 64/128 GB storage is UFS 2.1: https://www.mi.co.id/id/poco-f1/specs/ . Do not treat SDHCI/MMC as the primary data-storage controller.


## Beryllium panel/touchscreen DTB cross-check — 2026-12-15

A local FDT structure parse of all five Beryllium DTBs from the successful ArrowOS audit #15 found the same device-node pattern in each:

- `/soc/i2c@a98000/novatek@62`: `compatible = "novatek,NVT-ts"`, `status = "ok"`, with `vddio`, `lab` and `ibb` regulator phandles.
- `/soc/i2c@a98000/focaltech@38`: `compatible = "focaltech,focal"`; no `status` property is present (DT default is enabled), and the same regulator phandles are referenced.
- The panel descriptor database in each Beryllium DTB includes `TIANMA FHD NT36672A VIDEO PANEL`, `TIANMA FHD RM69299 CMD PANEL`, `EBBG FHD FT8716 VIDEO PANEL`, and `EBBG FHD FT8719 VIDEO PANEL`.
- The current Linux 5.10 Beryllium DTS selects Tianma NT36672A only. The 5.10 DRM panel directory contains `panel-tianma-nt36672a.c` but no EBBG FT8716/FT8719 panel driver. Thus EBBG panel support is still a real gap; the FocalTech touchscreen alone is not sufficient to make an EBBG display work.
- Do not blindly mark both touch controllers and every panel descriptor active in the 5.10 DTS. The ROM 4.9 Qualcomm MDSS DTB carries a multi-panel descriptor database, while the 5.10 DRM model is panel-driver based. Add distinct Tianma/EBBG board variants or a verified runtime panel-selection path only after confirming the actual panel in the physical device.
- Audit tooling now records Novatek/FocalTech nodes and Tianma/EBBG panel descriptor properties for every appended DTB so later board comparisons are reproducible.


## Hardware-driver inventory from the checked-out Beryllium defconfig

### Present in the source configuration

- **Storage/security:** UFSHCD, Qualcomm UFS host, UFS crypto, block inline encryption and fallback, fscrypt inline crypto, EXT4, F2FS, VFAT, device-mapper, dm-verity/AVB, dm-crypt/default-key and OverlayFS.
- **Android core:** Binder IPC, BinderFS, ashmem, SELinux and securityfs.
- **Display/GPU:** MSM DRM, SDM845 GPU clock controller, Tianma NT36672A panel and backlight class.
- **Touch/input prerequisites:** input/evdev, NT36XXX, I2C QUP, Qualcomm GPI-DMA, SDM845 pinctrl and Qualcomm LAB/IBB regulators.
- **Wireless:** cfg80211, mac80211 and ath10k (PCI/AHB/SNOC); Bluetooth HCI UART/QCA and SDIO support.
- **Audio:** SDM845/QCOM ASoC, WCD9335, WCD934X, WSA881X and TAS2559.
- **Thermal/performance framework:** CPU frequency, CPUFreq statistics, thermal, devfreq and thermal governors; these are frameworks, not proof that device-specific cooling tables or policies are correct.

### Still unverified or missing

- **Camera:** no Beryllium-specific camera stack has been validated from this defconfig. The generic Qualcomm CAMSS driver exists in the source tree but is not enabled in the Beryllium defconfig; do not enable it as a substitute for the ROM's actual camera stack without matching sensor/CSIPHY/CSID/VFE nodes and userspace expectations.
- **FocalTech:** no enabled Beryllium FocalTech driver matches the ROM's `focaltech,focal` node. Port and test the correct FT controller implementation, not just an OF alias.
- **Novatek:** current DTS compatible and driver match `novatek,nt36525`; the ROM DTB uses `novatek,NVT-ts`. Compare the physical controller ID, regulator names, reset/IRQ GPIOs and PM callbacks before changing the binding.
- **Sensors, battery/charger, fingerprint and haptics:** the generic IIO/input frameworks are present, but each Beryllium-specific driver and DT binding still needs an inventory against the ROM DTBs and Android HAL/VINTF declarations.
- **Wi-Fi, Bluetooth, audio and display:** compile-time drivers are present; firmware paths, board-specific calibration, audio routing, panel reset timing and runtime services still need testing on the phone.

These findings define the next framework: complete the ROM system/init/VINTF/firmware inventory, map each declared hardware service to its kernel driver and DT node, then port only the missing device-specific pieces. Do not enable unrelated drivers or claim feature support from generic framework symbols alone.


## System/vendor module inventory — audit #20

- Audit run #20 (`49664875869`) completed successfully and uploaded `ArrowOS13-beryllium-ROM-vendor-audit`.
- Recursive scan of the reconstructed system image found zero `.ko`, `.ko.xz`, `.ko.gz` or `.ko.zst` files in `/system_dlkm`, `/lib/modules`, `/system/lib/modules`, `/vendor_dlkm` or `/odm_dlkm`. `/system_dlkm` is empty; `/vendor_dlkm` and `/odm_dlkm` contain only `etc` directories and no `lib/modules` tree.
- The earlier vendor-image scan also found zero loadable kernel modules in `/lib/modules`, `/vendor/lib/modules`, `/vendor_dlkm` or `/odm_dlkm`.
- System image firmware scan found zero files under `/lib/firmware`, `/etc/firmware`, `/vendor/firmware` and `/odm/firmware`. The ROM fstab instead mounts firmware from separate `modem` and `bluetooth` partitions as VFAT (`/vendor/firmware_mnt` and `/vendor/bt_firmware`); those raw partition images are not present in the supplied ROM ZIP, so their contents still need device/partition-level audit.
- Current implication: the ROM appears to rely on built-in kernel drivers rather than vendor/system loadable modules. This is a strong inventory finding, not proof that every driver is built-in or that firmware loading succeeds. The new 5.10 kernel must retain the required built-in hardware drivers and mount/firmware paths.


### Storage-path correction

The earlier note describing SDHCI/eMMC as the primary ZRAM backing path was incorrect. The ROM boot command line explicitly sets `androidboot.boot_devices=soc/1d84000.ufshc`, and the primary userdata path is UFS 2.1. The current CI now checks the Qualcomm UFS host and UFS crypto symbols. MMC/SDHCI remains enabled only for the removable microSD card mount. Do not add or require an MMC inline-crypto symbol for `/data`; the encryption path is UFS crypto + blk-crypto + fscrypt.


## Detailed panel DTB audit #23 — 2026-12-15

- Audit run #23 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/49665453146. The new artifact confirms that every Beryllium DTB variant carries both touch-controller nodes and all four panel descriptors.
- Novatek NVT node: I2C address `0x62`, compatible `novatek,NVT-ts`, explicit `status = "ok"`, vddio/lab/ibb regulator phandles and `pmx_ts_active`/`pmx_ts_suspend` pinctrl states.
- FocalTech node: I2C address `0x38`, compatible `focaltech,focal`, IRQ cells `<31 0>`, the same vddio/lab/ibb regulators and active/suspend pinctrl states; status is implicit (DT default enabled).
- Panel descriptors: Tianma NT36672A video (reset sequence `0,10,1,10`); Tianma RM69299 command mode (`1,1,0,1,1,10`); EBBG FT8716 video (`1,5,0,2,1,6`); EBBG FT8719 video (`1,4,0,1,1,15`). EBBG FT8719 has a distinct panel-supply entry and reset GPIO reference.
- The ROM DTB carries a Qualcomm MDSS multi-panel descriptor database. Presence of all descriptors does not prove which panel is selected at runtime. The boot cmdline contains no obvious `mdss_dsi` panel override, so selection still needs to be resolved from the MDSS driver path or actual device panel ID before final 5.10 DTS selection.
- The 5.10 DTS currently targets Tianma NT36672A. EBBG display support remains unimplemented; both touchscreen drivers and at least two distinct display variants must be covered if the project is to support both hardware revisions.


### Android userspace ZRAM writeback confirmation

The extracted ArrowOS `hw-init.rc` explicitly grants the `system` user write access to `/sys/block/zram0/idle` and `/sys/block/zram0/writeback` and states that System Server manages ZRAM writeback. This confirms the kernel must expose the `ZRAM_WRITEBACK` sysfs interface. `CONFIG_ZRAM_WRITEBACK=y` provides that interface; it does not force a writeback policy at boot. Android userspace controls when idle pages are written back. Kernel 5.10's `ZRAM_WRITEBACK` Kconfig description explicitly documents `/sys/block/zramX/{idle,writeback}` and backing-device setup.


## Panel and touchscreen matrix — ROM DTB audit #23

- Audit run #23 (`49665453146`) completed successfully after inspecting every appended FDT in the ArrowOS boot kernel.
- All five Beryllium FDTs (P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1) contain both touch nodes: Novatek `novatek,NVT-ts` at I2C 0x62 with status `ok`, and FocalTech `focaltech,focal` at I2C 0x38 with no explicit status (DT default is enabled).
- Every Beryllium FDT also carries four panel descriptions: Tianma RM69299 command mode 1080x2248; Tianma NT36672A video 1080x2246; EBBG FT8716 video 1080x2160; EBBG FT8719 video 1080x2246. The audit cannot infer which panel the bootloader/MDSS selects at runtime.
- Current 5.10 DTS only describes the Tianma NT36672A video panel and one board ID (MP v2.1). This is not yet a complete replacement for the ROM's panel matrix. The next display/touch task must determine the selection mechanism and preserve matching controller, regulator, reset, IRQ, timing and backlight configuration for the actual panel.
- Do not assume the upstream NT36672A/FT8719 pair covers RM69299/FT8716. Keep the four panel variants as explicit compatibility targets until the device's panel ID is known.


## Latest kernel build observation — 2026-12-15 22:50 UTC

- Build run #80: https://github.com/synarwars/SynThink-5.10/actions/runs/49664557062 completed the full `vmlinux` link, modules target and Beryllium DTB build. The build step itself passed.
- The diagnostic artifact confirms: `vmlinux` reached final LLD link + sorttable + System.map; Beryllium DTB is 87,814 bytes; `modules.list` and `modules.count` are valid (0 loadable modules, all selected drivers built-in); config and DTB SHA256 checks passed.
- The overall job failed only because the subsequent verifier still asserted `# CONFIG_ZRAM_WRITEBACK is not set`, while the built config correctly had `CONFIG_ZRAM_WRITEBACK=y`. This is a stale CI assertion from the old policy; the ROM fstab and Android 13 fs_mgr audit now justify the backing-device interface. It is not a compiler or linker failure.
- Non-fatal warnings remain in the legacy kernel sources (Clang `-Wdefault-const-init-var-unsafe`, unused variables and DTC prerequisite warnings); no fatal compiler/linker error occurred in run #80.
- The current build validation #129 (Actions ID `49666565706`) includes the corrected ZRAM check plus UFS crypto, BFQ/cgroups, ramdisk and KernelSU kprobe prerequisite gates. It is pending/queued; do not claim its success yet.


## Android init scheduler / blkio compatibility follow-up — 2026-12-15

- Audit #20 extracted the actual system hw-init.rc. It creates /dev/blkio groups and writes blkio.weight, blkio.group_idle and blkio.bfq.weight for the background group.
- The selected 5.10 source has BLK_CGROUP and the BFQ scheduler implementation, but the Beryllium defconfig did not enable BFQ. The build script now enables and verifies CONFIG_BLK_CGROUP=y, CONFIG_IOSCHED_BFQ=y and CONFIG_BFQ_GROUP_IOSCHED=y so the vendor BFQ cgroup interface is compiled. This does not force BFQ as the active UFS scheduler; scheduler selection and runtime latency remain separate tests.
- The same init tree creates /dev/stune groups and writes schedtune.boost and schedtune.prefer_idle. This 5.10 source has no legacy schedtune implementation. UCLAMP_TASK/UCLAMP_TASK_GROUP are enabled but are not a guaranteed ABI replacement. Keep this as an explicit performance compatibility gap; do not claim the ROM's scheduler tuning is fully supported.
- The updated build workflow now checks the BFQ symbols. Existing build runs #78 and #81 were started before this BFQ change and cannot validate it. A fresh CI run is required for the BFQ-enabled baseline.


## Block I/O and scheduler init contract — 2026-12-15

- The extracted ArrowOS `hw-init.rc` creates `/dev/blkio` and `/dev/blkio/background`, then writes `blkio.weight`, `blkio.bfq.weight` and `blkio.group_idle`. It also sets `cpu.uclamp.min`, `cpu.uclamp.latency_sensitive`, `schedtune.boost` and `schedtune.prefer_idle` for NNAPI/camera groups.
- This means the kernel needs Android cgroup interfaces plus BFQ group scheduling, not just a generic I/O scheduler. The current build script explicitly enables `CONFIG_BLK_CGROUP=y`, `CONFIG_IOSCHED_BFQ=y`, and `CONFIG_BFQ_GROUP_IOSCHED=y`, and verifies the corresponding symbols. It also checks cpuset/cgroup scheduler/uclamp/PSI/memcg features.
- This is a compatibility requirement for Android init and a relevant stutter/latency baseline. It does not prove BFQ is the best runtime scheduler for all workloads; keep runtime scheduler policy measurable and configurable after first boot.


## Vendor firmware inventory — audit #25

- Audit run #25 (`49665747315`) completed successfully and produced SHA256 hashes for 17 firmware/program files under the vendor image's `/firmware` tree.
- Identified payloads include Adreno 630 GMU/SQE/ZAP (`a630_*`), IPA firmware (`ipa_fws.*`), camera ICP (`CAMERA_ICP.elf`), audio amplifier DSP (`tas2559_uCDSP.bin`) and the `bu64748gwz.prog` actuator/program payload. Keep the corresponding GPU/GMU, IPA, camera, audio and firmware-loader/remoteproc dependencies intact.
- `/firmware_mnt`, `/bt_firmware` and `/dsp` are mount points in the vendor image. The ROM fstab maps `/vendor/firmware_mnt` to the separate `modem` VFAT partition, `/vendor/bt_firmware` to the separate `bluetooth` VFAT partition, and `/vendor/dsp` to the separate `dsp` EXT4 partition. Those partition images are not included in the supplied ZIP, so Wi-Fi/BT/modem/DSP payload inventories still require device-side partition extraction.
- System image firmware scan remains empty; vendor `/firmware` is the source of the 17 audited blobs. Do not remove firmware-class support or change firmware search paths during the 5.10 port.


## Latest CI checkpoint — 2026-12-15 22:47 UTC

- Kernel build #102 (`49665048132`) has passed runner setup, host dependencies, Neutron Clang installation and source checkout. Its `vmlinux/modules/dtbs` compile step is still running. The latest available log tail shows ongoing AArch64 object compilation and Beryllium DTB generation with warnings but no fatal error at that snapshot. This is not yet a completed build and has not passed final config/artifact verification.
- Build #121 (`49665753152`) was superseded/cancelled by later pushes before execution. The current scheduler/cgroup validation build #127 (`49666289116`) is pending: https://github.com/synarwars/SynThink-5.10/actions/runs/49666289116. Build #102 remains in its compile step; neither is a completed green result yet.
- ROM audit #20 (`49664875869`) completed successfully: no loadable modules were found in the scanned system/vendor DLKM paths. Firmware audit #25 (`49665747315`) completed successfully and hashes 17 vendor firmware/program payloads. Panel/DTB audit #23 (`49665453146`) completed successfully and inventories five Beryllium DTBs, both touchscreen nodes and four panel descriptions.
- The next code integration gates remain: port/validate all four ROM panel variants and the matching Novatek/FocalTech drivers; preserve UFS ICE and firmware-loader paths; resolve legacy `/dev/stune` schedtune compatibility; then validate LMKD/PSI, Magisk/KernelSU and runtime suspend/performance behavior.
- `Image.gz` and flashable packaging remain deferred. A successful compile is not a physical boot test.


## Touchscreen binding audit — details from ROM FDT and upstream drivers

- ROM FDT audit #23 provides the exact active controller nodes on all five Beryllium DTBs: Novatek `novatek,NVT-ts` at I2C `0x62` (status `ok`) and FocalTech `focaltech,focal` at `0x38` (status omitted, therefore enabled by DT rules). Both use TLMM GPIO 31 for IRQ and GPIO 32 for reset, with vddio/LAB/IBB regulator references and `pmx_ts_active`/`pmx_ts_suspend` pinctrl states.
- Current Linux 5.10 `nt36xxx.c` is not a direct match for the ROM vendor binding: it matches `novatek,nt36525`, expects `reset-gpios` through gpiod, requests supplies named `vdd` and `vio`, and requires `client->irq`. The ROM node uses `novatek,NVT-ts`, `novatek,reset-gpio`, `novatek,irq-gpio`, `vddio-supply`, `lab-supply`, `ibb-supply`. The simple `novatek,nt36672a` alias patch is only an OF/DTS compile correction; it does not by itself prove runtime touch functionality.
- Upstream Linux has a reviewed NT36672A path (`novatek,nt36672a-ts`) using `interrupts-extended`, `reset-gpios`, `vcc-supply`, `iovcc-supply`, and the shared GPIO31/GPIO32 pinctrl states. Its upstream touchscreen series also enables `qupv3_id_1` and `gpi_dma1`. Reference: https://lists.openwall.net/linux-kernel/2024/05/24/683 and the POCO F1 DTS series applied upstream in May 2025: https://lists.openwall.net/linux-kernel/2024/10/08/111 .
- Current Linux 5.10 `edt-ft5x06.c` does not include the upstream `focaltech,ft8719` match. Mainline adds `edt_ft8719_data` with 10 touch points, an I2C ID and OF match; this is a small, targeted backport candidate. Do not alias `focaltech,focal` to an unrelated FT5x06 profile without verifying the controller ID/protocol.
- Next touch stage after the baseline build: port the compatible/power/reset/IRQ/pinctrl contract, add FT8719 chip data, then compile all DTBs and verify FDT. Runtime touch, suspend/resume and gesture tests still require the actual device. Keep the four ROM panel descriptors (Tianma NT36672A/RM69299, EBBG FT8716/FT8719) distinct; the ROM FDT contains all of them and does not by itself reveal the currently selected physical panel.


## Queue correction — 2026-12-15 22:48 UTC

- Build #121 (`49665753152`) did not run; it was cancelled by a later source/config push. It is not a validation result.
- Build #127 (`49666289116`) is now pending and includes scheduler/cgroup compatibility checks for the ROM init contract. Build #102 (`49665048132`) remains in `vmlinux/modules/dtbs` compilation; the last accessible log tail was still compiling filesystem objects with no fatal error, but no final link or verification result is available yet.
- ROM audit #32 (`49666292466`) is in progress, comparing both supplied boot images and their appended DTB sets. Its ROM checksum, image inventory and vendor reconstruction steps have passed; system partition inspection is still running.


## Root / ramdisk compatibility baseline — 2026-12-15

- Magisk is a boot/ramdisk userspace patch, not a kernel config switch. The baseline now explicitly enables/verifies `BLK_DEV_INITRD`, `RD_GZIP` (the supplied ROM ramdisk is gzip), `DEVTMPFS`, `TMPFS`, `OVERLAY_FS`, SELinux and seccomp prerequisites. This prepares the kernel side but does not replace testing the ROM's init/ramdisk and AVB chain.
- POCO F1's 5.10 tree is a non-GKI vendor kernel. KernelSU's official non-GKI integration guide is archival and states v0.9.5 was the last version supporting non-GKI integration; it recommends `KPROBES`, `HAVE_KPROBES`, and `KPROBE_EVENTS`. The build script now enables/verifies those hooks and KALLSYMS, but does not yet integrate KernelSU source. Current KernelSU releases should not be assumed compatible with this non-GKI tree.
- KernelSU v0.9.5 integration remains a separate stage after a clean base build and a proven device boot. We must test kprobe reliability before enabling KSU init hooks; an enabled config alone is not proof of working root.
- Magisk and KernelSU can coexist only with care: KernelSU's module system conflicts with Magisk's magic mount when modules are enabled. Root strategy and module manager behavior need separate runtime validation.
- References: KernelSU FAQ https://kernelsu.org/guide/faq.html and archived non-GKI integration guide https://kernelsu.org/guide/how-to-integrate-for-non-gki.html .


## Latest verified audit and scheduler ABI update — 2026-12-15

### System audit #20

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49664875869
- System EXT4 reconstruction passed `e2fsck -fn` with exit 0.
- System-side `system_dlkm`, `vendor_dlkm`, `odm_dlkm` and legacy module paths produced an empty `.ko` inventory. The vendor partition scan also found zero kernel modules in its DLKM/module paths. The current ROM package therefore provides no discovered vendor/system loadable kernel modules; critical device drivers need to be built into the 5.10 kernel or supplied by external partitions.
- System image firmware scan returned zero firmware files. Vendor root has `firmware`, `firmware_mnt`, `bt_firmware` and `dsp` mountpoints; fstab maps modem and Bluetooth firmware to separate named partitions not included in the nine-file ROM ZIP. Firmware inventory from the vendor filesystem and those external partitions remains open.
- The system init script requires PSI/memcg, cpusets, blkio/BFQ, schedtune, BinderFS and scheduler sysctl interfaces. Native Android `lmkd` is present; this is not a ROM that should receive a competing legacy kernel LMK without further evidence.

### Cgroup/scheduler compatibility

- `hw-init.rc` writes `blkio.weight`, `blkio.bfq.weight` and `blkio.group_idle`; the build script and CI now explicitly enable/check BFQ and BFQ group scheduling.
- It also writes `/dev/stune/*/schedtune.boost` and `schedtune.prefer_idle`. The checked-out 5.10 source has UCLAMP task-group support but no `SCHED_TUNE` or `CGROUP_SCHEDTUNE` implementation. UCLAMP does not provide the legacy schedtune cgroup ABI. This is an optional legacy tuning gap, not a proven boot blocker: ROM cgroups.json does not mount a schedtune controller and the 5.10 CPU cgroup supports UCLAMP. Check runtime init logs before deciding whether a full schedtune port is needed.
- Detailed mapping and upstream references: [ANDROID_CGROUP_COMPAT.md](ANDROID_CGROUP_COMPAT.md).

### Current compile observation

- Build #83, run `49664636452`: configure completed and the compile step is actively compiling kernel objects. At the latest log inspection it had produced approximately 4.2 MB of build log, with 149 warnings and no kernel compiler errors; the only lines matching `error` were four host `ldd` broken-pipe diagnostics from toolchain inspection. This run predates later BFQ/UFS and final verifier changes, so it is useful compile evidence but not the current full-baseline pass.
- Build #113, run `49665392444`: cancelled before useful build verification after subsequent repository updates.
- Do not mark the current framework green until a non-cancelled run of the latest script/workflow passes Kconfig checks, `vmlinux`, modules target, DTB validation and artifact verification.


## Vendor HAL / graphics ABI inventory — 2026-12-15

- Vendor VINTF manifest declares HIDL graphics allocator 2.0, composer 2.3, mapper 2.1, plus vendor.display.color 1.2, display.config 2.0 and display.postproc 1.0. Vendor build.prop sets ro.hardware.egl=adreno and ro.hardware.vulkan=adreno.
- The selected 5.10 source has DRM_MSM and the Tianma NT36672A DRM panel driver, but no drivers/gpu/msm KGSL tree. That is not proof of incompatibility by itself, but it means the Qualcomm Android graphics HAL ABI must be checked before claiming display/GPU support.
- New audit run #29 extracts vendor init/VINTF/SELinux files and scans the vendor graphics HAL libraries for /dev/kgsl-3d0, /dev/dri, KGSL_IOC and DRM ioctl references. Until that result is available, the HWC/Adreno userspace-to-kernel interface remains an explicit blocker.
- Vendor VINTF also declares camera provider 2.4, audio 6.0, Bluetooth HCI 1.0, GNSS 2.1, sensors 1.0, fingerprint 2.3, vibrator, Wi-Fi and power HALs. Generic kernel framework flags alone do not establish these hardware services; map each service to the actual Beryllium driver, DT node, firmware partition and userspace interface.


## Major vendor-driver ABI gap found — 2026-12-15

The successful vendor audit #28 exposes a major distinction between “kernel compiles” and “ArrowOS vendor stack works”:

- Vendor `ueventd.rc` explicitly expects `/dev/kgsl`, `/dev/kgsl-3d0`, `/dev/kgsl-2d0`, `/dev/ipa`, `/dev/adsprpc-smd`, `/dev/msm_vidc_*`, `/dev/msm_camera/*`, `/dev/gemini0`, `/dev/jpeg*`, `/dev/wcd_dsp0_control`, `/dev/wcd-dsp-glink`, `/dev/audio_slimslave`, `/dev/sensors`, and many Qualcomm sysfs interfaces.
- The selected Linux 5.10 source tree has `drivers/gpu/drm/msm` and `CONFIG_DRM_MSM=y`, but **does not contain `drivers/gpu/msm` or a `QCOM_KGSL` Kconfig option**. DRM MSM is not the KGSL character-device ABI expected by this ROM's proprietary Adreno EGL/Vulkan userspace. The vendor `ro.hardware.egl=adreno` and `/dev/kgsl-3d0` permissions confirm this is a real graphics compatibility blocker.
- The selected 5.10 source root also has no downstream `techpack` directory. The ArrowOS vendor stack expects Qualcomm camera/VIDC/audio/DSP/IPA interfaces. Mainline equivalents such as DRM MSM or upstream Venus do not automatically provide legacy `/dev/msm_vidc_*`, `/dev/msm_camera/*`, `/dev/msm_audio*` and FastRPC ABI.
- The vendor image contains firmware payloads including `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.*`, `CAMERA_ICP.elf`, `ipa_fws.*`, and `tas2559_uCDSP.bin`. The boot fstab mounts the separate modem partition at `/vendor/firmware_mnt`; the ROM ZIP does not include that modem partition, so the device's existing firmware partition must remain intact and the final kernel must request firmware from the correct search paths.

### Donor source for the required Qualcomm ABI

The known Beryllium donor tree `LineageOS/android_kernel_xiaomi_sdm845` branch `lineage-22.2` is Linux `4.9.337` and contains the downstream driver stacks used by this device:

- [KGSL / Adreno 630](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/lineage-22.2/drivers/gpu/msm) (`CONFIG_QCOM_KGSL`)
- [Camera v2 / Spectra](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/lineage-22.2/drivers/media/platform/msm/camera_v2)
- [MSM VIDC](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/lineage-22.2/drivers/media/platform/msm/vidc)
- [Qualcomm audio techpack](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/lineage-22.2/techpack/audio)
- [ADSPRPC / FastRPC](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/lineage-22.2/drivers/char/adsprpc.c)
- [IPA](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/lineage-22.2/drivers/platform/msm/ipa)
- Qualcomm's separate [KGSL driver repository](https://github.com/qualcomm-linux/kgsl) is another reference, but it is not a drop-in Android 5.10 integration.

### Required implementation sequence before claiming full ArrowOS compatibility

1. Port KGSL and its SDM845/A630 GMU, IOMMU, SMMU, SCM, devfreq and firmware dependencies to 5.10; verify the expected KGSL device nodes and ioctls.
2. Port the minimum camera/Spectra, VIDC and FastRPC stacks needed by the vendor HALs; preserve firmware request paths and reserved-memory/SMEM/GLINK dependencies.
3. Port the Qualcomm audio DSP/codec techpack and IPA/WLAN/BT dependencies, then validate every expected vendor device node against the resulting kernel.
4. Keep the current mainline DRM MSM, V4L2/DRM and generic ASoC paths only where they are compatible or useful; do not count them as replacements for missing vendor ABI.

Until these ports are present, the current build is only a 5.10 core/DTB build milestone. It is **not** a full-functionality ArrowOS kernel and may lack GPU acceleration, camera, hardware video, audio DSP or connectivity features even if Linux reaches userspace. The build pipeline must not mark device bring-up complete based solely on `vmlinux` and DTB success.


## Vendor ABI and firmware inventory — audit #28 — 2026-12-15

- ROM audit #28 completed successfully: https://github.com/synarwars/SynThink-5.10/actions/runs/49666043513. It now captures vendor VINTF manifest, vendor `ueventd.rc`, vendor build properties, firmware inventory, system cgroups/init references, and system/vendor module path inventories.
- Vendor VINTF exposes audio 6.0/effects 6.0, Bluetooth HCI/audio, camera provider 2.4, graphics allocator/composer/mapper, memtrack, sensors, GNSS, fingerprint extensions, Qualcomm radio/IMS, VPP and vendor display color/config/postproc services. These HALs rely on the kernel device nodes and interfaces from the vendor image.
- Vendor firmware payloads found include Adreno A630 GMU/SQE/ZAP (`a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.*`), camera ICP (`CAMERA_ICP.elf`), IPA (`ipa_fws.*`) and TAS2559 DSP (`tas2559_uCDSP.bin`). The `ueventd.rc` firmware search path includes `/vendor/firmware_mnt/image/`, which is mounted from the device's separate modem partition by `fstab.qcom`; the ROM ZIP does not carry that modem image. Preserve the device's modem/firmware partitions and validate firmware request names/search paths during driver porting.
- The vendor image contains no kernel `.ko` files; system `/system_dlkm` is empty and system/vendor/odm module metadata paths are absent. The legacy vendor stack is therefore expected to rely primarily on built-in kernel drivers plus firmware blobs. A 5.10 kernel with missing vendor ABI cannot be rescued by expecting modules from this ROM.


### Correction to build #80 status

Build #80 (run 49664557062) completed compilation successfully but failed the final verifier at a stale assertion that expected `CONFIG_ZRAM_WRITEBACK` to be disabled. The diagnostic artifact proves the actual config had `CONFIG_ZRAM_WRITEBACK=y`; the verifier stopped before its later ELF/FDT checks. It predates the current UFS/BFQ/ramdisk/KernelSU prerequisite gates, so it is a core compile milestone, not the final ROM-compatible baseline.


## Corrected build #102 result and next validation — 2026-12-15 22:52 UTC

- Run #102 (Actions ID 49665048132) completed the compile step successfully. The build log confirms the final vmlinux link, modules/modpost stage and DTB build completed. The diagnostic artifact contains the Beryllium DTB, kernel.config, checksums and an empty modules.list (0 loadable .ko; selected drivers are built-in).
- Its overall job failed in the config verification step because the workflow required CONFIG_MMC_CRYPTO=y. That symbol is not defined in the checked-out beryllium-android-5.10 branch. The actual config artifact confirms CONFIG_SCSI_UFSHCD=y, CONFIG_SCSI_UFS_QCOM=y, CONFIG_SCSI_UFS_CRYPTO=y, CONFIG_BLK_INLINE_ENCRYPTION=y, CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK=y, CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y and CONFIG_ZRAM_WRITEBACK=y.
- Do not describe run #102 as a compiler failure. It is a compile-success / verification-failure result. The unsupported MMC_CRYPTO gate has since been removed; UFS crypto is the correct storage path for Beryllium.
- The whitespace-sensitive readelf AArch64 check was also made robust (Machine:[[:space:]]+AArch64) so it cannot fail on harmless spacing differences.
- Current build #130 (Actions ID 49666936547) has started after the MMC_CRYPTO and readelf corrections. It is still in host dependency setup at the latest check; source checkout and compilation have not yet been reached.
- BFQ group scheduling was added to the current build script and workflow after run #102 started. Build #102 does not validate BFQ; build #130 is the first candidate with the BFQ config gates.
- The SDM845 camera port plan is now tracked in docs/bringup/CAMERA-BACKPORT-PLAN.md. It documents why generic CAMSS does not provide the downstream SDM845 v170 MSM_CAMERA ABI.


### Adreno firmware-name compatibility detail

- The current 5.10 Beryllium DTS sets `firmware-name = "qcom/sdm845/a630_zap.mbn"` under the mainline `&gpu` node.
- The ArrowOS vendor image inventory instead contains `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.mdt`, `a630_zap.elf`, and split `a630_zap.b00/.b01/.b02` under `/firmware`. The known Beryllium 4.9.337 KGSL donor's `adreno-gpulist.h` uses `a630_zap`, `a630_gmu.bin`, and `a630_sqe.fw`, matching the ROM naming.
- Do not assume the mainline `a630_zap.mbn` request will resolve against these blobs. The KGSL port must preserve the donor's PIL/subsystem firmware loading contract or explicitly map the ROM firmware paths and verify all blobs are found at runtime.


## Build milestone: Run #83 fully green — 2026-12-15

Run #83: https://github.com/synarwars/SynThink-5.10/actions/runs/49664636452

- All nine build job steps completed successfully, including configuration, compile/link, DTB generation, final verification and artifact upload.
- The kernel linker produced `vmlinux`; `make modules` and `make dtbs` completed; the Beryllium DTB was 87,814 bytes and passed the FDT header/total-size check.
- The verification step confirmed AArch64 ELF machine type, output files, SHA256 checksums and the module inventory.
- Artifact: `SynThink-5.10-beryllium-build-diagnostics`, artifact ID `16939935772`. It contains the generated kernel config, Beryllium DTB, module inventory/count, source commit and build log. The artifact ZIP itself passed `unzip -t`.
- Exact kernel source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- `modules.count=0` and `modules.list` is empty. This is valid: selected drivers are built-in, and the CI verifier now correctly accepts an empty module inventory. It also means no loadable modules were produced by this build.
- The artifact config confirms `CONFIG_ZRAM=y`, `CONFIG_ZRAM_WRITEBACK=y`, `CONFIG_BLK_DEV_LOOP=y`, UFSHCD/Qualcomm UFS/UFS crypto, NT36XXX, MSM DRM, BinderFS, ashmem, SELinux and fscrypt inline crypto.
- This run predates the later BFQ group scheduling, the NT36672A binding patch and the final scheduler/driver checks. It is a real green compile baseline, not the final device-compatibility build.

### Current full-baseline candidate

- Run #134, ID `49667222675`: https://github.com/synarwars/SynThink-5.10/actions/runs/49667222675
- This run is triggered from the newer script/patch revision. It includes the Beryllium NT36672A binding patch, BFQ group I/O support, UFS crypto checks, ZRAM backing support and Android init prerequisites.
- At the last status check it was still installing host dependencies; compile and final verification had not started. Do not call this run passed until all job steps finish successfully.
- The NT36672A patch is deliberately only an OF/DTS binding correction. Vendor NVT firmware/config handling and FocalTech support remain separate port tasks; see [TOUCHSCREEN_PORT_PLAN.md](TOUCHSCREEN_PORT_PLAN.md).


## Build #130 failure analysis and patch-path correction — 2026-12-15 22:50 UTC

- Run #130: https://github.com/synarwars/SynThink-5.10/actions/runs/49666936547
- Host toolchain setup and source checkout succeeded. The kernel source revision checked out was `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- The build stopped before Kconfig or compilation. The NT36xxx driver hunk applied, but the DTS patch parser reported `malformed patch at line 29`.
- Root cause: `.github/scripts/build-beryllium.sh` referenced the duplicate root-level `patches/beryllium` file, whose DTS hunk header claimed one context line while carrying multiple context lines. A separate, correctly counted patch already existed under `.github/patches/beryllium`, but the build script was not using it.
- Corrective commit: `519488395ee2a19f456ebdd39f468f23f1dcc39d`. The script now uses the canonical `.github/patches/beryllium` file and runs `patch --dry-run` before the actual apply.
- Follow-up commit: `2b5b134c8f3ffe0568fd5f1d630f3a1e78d920b2` synchronizes the root-level duplicate patch to the corrected hunk counts.
- Candidate verification run #138: https://github.com/synarwars/SynThink-5.10/actions/runs/49667520691 (script-fix commit). At this checkpoint it had completed runner setup and was installing host dependencies; patch dry-run, Kconfig, compile and artifact verification were still pending.
- Runs #134/#135 and #136 are older snapshots and must not be treated as validation of the corrected script. Do not claim a green build until a run containing commit #138 or later passes the patch stage, Kconfig gates, vmlinux/modules/DTB build and final artifact verification.
- No Image.gz or flashable packaging has been generated.


### Touchscreen power-sequence ABI gap

- The current 5.10 generic `nt36xxx.c` driver requests regulator supplies named `vdd` and `vio` and obtains a generic `reset` GPIO. The ArrowOS NVT DT node instead declares `novatek,vddio-reg-name = "vddio"`, `novatek,lab-reg-name = "lab"`, `novatek,ibb-reg-name = "ibb"`, `novatek,reset-gpio`, `novatek,irq-gpio`, and `pmx_ts_active`/`pmx_ts_suspend` pinctrl states.
- Therefore the NT36672A compatible-string patch alone is only a compile/bind-name correction; it does not make the NVT controller power up correctly on the ROM's electrical sequence. Do not mark NVT touch functional until the 4.9 vendor regulator/pinctrl sequence is ported or the 5.10 driver is adapted and runtime-tested.
- The 4.9.337 Beryllium donor contains the full NVT implementation at [drivers/input/touchscreen/nt36xxx](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/lineage-22.2/drivers/input/touchscreen/nt36xxx), including separate vddio/LAB/IBB regulators, GPIOs, pinctrl states and firmware/config selection. The same donor has [FocalTech driver source](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/lineage-22.2/drivers/input/touchscreen/focaltech_touch) for the other panel family.


## ROM system-init and firmware audit #32 — 2026-12-15

- Audit run #32 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/49666292466. The artifact contains both boot-image inventories, all extracted DTBs, system init files, `cgroups.json`, VINTF, SELinux policy metadata and vendor firmware/module inventories.
- `boot.img` cmdline explicitly sets `androidboot.boot_devices=soc/1d84000.ufshc`; Beryllium's internal storage path is Qualcomm UFS (`ufshc`), not eMMC. Keep UFSHCD + QCOM UFS + UFS crypto as required boot gates. MMC/SDHCI is peripheral/removable-card support, not the primary userdata path.
- System `cgroups.json` mounts `blkio`, `cpu`, `cpuset`, and optional `memory`; cgroups2 only mounts freezer. It does not define a `stune` controller mount. `hw-init.rc` contains legacy `/dev/stune` writes, but this is not evidence that a schedtune controller is actually mounted by this ROM. The active CPU cgroup path uses `cpu.uclamp.min` and `cpu.uclamp.latency_sensitive`; the 5.10 source has `UCLAMP_TASK` and `UCLAMP_TASK_GROUP` support. Do not add a high-risk schedtune backport solely from the stale writes; verify vendor init mount behavior first.
- The ROM also uses `/dev/blkio` and writes `blkio.weight`, `blkio.bfq.weight`, `blkio.group_idle`; keep `BLK_CGROUP`, `IOSCHED_BFQ` and `BFQ_GROUP_IOSCHED` enabled. It exposes PSI/memcg to userspace `lmkd`; do not replace it with Simple LMK without evidence. It gives system_server access to ZRAM `idle`/`writeback`, so `ZRAM_WRITEBACK=y` is required.
- Touch firmware filenames in the NVT DTB are `novatek_nt36672_e10_hw01.fw` and `novatek_nt36672_e10_hw02.fw`. They were not found in the supplied vendor EXT4 image or system image. The ROM fstab mounts `/vendor/firmware_mnt` from the separate `modem` partition, which is not included in the supplied ZIP. Preserve the device's existing firmware/modem partition and audit those firmware files before relying on runtime NVT firmware updates.
- The ROM's NVT and FocalTech nodes use GPIO31 IRQ/GPIO32 reset and vddio/LAB/IBB regulator references; the actual 5.10 driver binding/power sequence still requires the separate touch compatibility work documented above.


## NT36XXX patch validation note — 2026-12-15

- Build run #130 (49666936547) failed before Kconfig/build because the second hunk in `.github/patches/beryllium/0001-nt36xxx-add-nt36672a-compatible.patch` was malformed. The source driver hunk applied; the DTS hunk did not parse. This is a patch-format failure, not a kernel compile failure.
- The patch has been rewritten with minimal one-line hunks and passed a local `patch --dry-run` against the exact upstream source lines. Runs #134 and #135 are now validating the corrected patch. See the active Actions list: https://github.com/synarwars/SynThink-5.10/actions.
- Even if the OF-match patch compiles, it does not solve the NVT vddio/LAB/IBB regulator, reset GPIO, pinctrl and firmware contract described above. The vendor NVT driver port remains required for real touch functionality.


## Latest validation queue — 2026-12-15 22:50 UTC

- Build #80 (49664557062): kernel compile, `vmlinux` link, modules target and Beryllium DTB completed successfully. Final verifier failed at the stale `CONFIG_ZRAM_WRITEBACK`-disabled assertion; the artifact config actually has `CONFIG_ZRAM_WRITEBACK=y`. No compiler/linker failure occurred. The run predates the final UFS/BFQ/ramdisk/KernelSU gates.
- Build #130 (49666936547): stopped before Kconfig/compile because the NT36XXX patch's DTS hunk was malformed. The patch has been rewritten with minimal one-line hunks and passed local `patch --dry-run` against the exact source lines.
- Build #134 (49667222675) and #135 (49667274231): active; #135 has completed host dependencies/toolchain and is checking out the 5.10 source. These are testing the corrected patch and latest config/verification flow. Do not call them successful until the final step completes.
- Current build script enables and checks ZRAM writeback, loop backing, Qualcomm UFS host/crypto, BFQ blkio groups, Android cgroups/uclamp/PSI, overlayfs, and KernelSU kprobe/kallsyms prerequisites. This only validates prerequisites; KGSL and the Qualcomm vendor techpacks remain unported as documented above.


## Final unified-diff count correction — 2026-12-15 22:51 UTC

A second exact line-count review caught an off-by-one in the canonical patch's driver hunk after the earlier copy/path correction:
- The driver hunk contains four old lines and five new lines, so its header must be `@@ -869,4 +869,5 @@`, not `@@ -869,5 +869,6 @@`.
- Commit `ec0f7e0570757d4cd8dc8aefd09a911f7f7050f6` fixes the canonical `.github/patches/beryllium` patch header.
- Commit `ecab7146b9b0bdc3cdc4a03aff29cdd81e49b14a` synchronizes the duplicate root-level patch.
- Builds #138 and #140 started before this final hunk correction and do not validate the final patch. The first eligible build is a run triggered from commit `ecab7146b9b0bdc3cdc4a03aff29cdd81e49b14a` or later.
- The build script now uses `git apply --check` as the first acceptance gate, followed by `git apply`. Do not proceed to Kconfig/compile conclusions until it passes.


## BakaSU / ReSukiSU v4.2.0-rc3 root compatibility — 2026-12-15

- Requested release pinned: `Baka-SU/BakaSU v4.2.0-rc3`, commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- This POCO F1 kernel is non-GKI. Candidate mode is `CONFIG_KSU=y` + `CONFIG_KSU_MANUAL_HOOK=y`; do not select the GKI2 Tracepoint hook. SUSFS is deferred and requires a separate non-GKI backport.
- BakaSU's tagged Kbuild checks manual hook markers. The selected 5.10 source is missing the required execveat, faccessat, stat and sys_reboot hook sites. These must be ported and reviewed before enabling BakaSU Kconfig.
- The BakaSU source is not linked into the kernel, no BakaSU compile has passed, and no manager/root/SELinux runtime test has been performed.
- Magisk remains a separate boot/ramdisk integration. Initial validation should test Magisk and BakaSU root separately; do not promise their module managers can be used together.
- Full pin, source audit and acceptance gates: [BAKASU_INTEGRATION.md](../BAKASU_INTEGRATION.md) and [ROOT_COMPATIBILITY.md](../ROOT_COMPATIBILITY.md).


### NT36672A binding application follow-up — 2026-12-15

- Build #142 (49667899285) passed patch-format preflight and toolchain setup, then failed at the old `git apply` application step because the one-line hunks lacked enough context. This run used the pre-replacement script and is not a compiler failure.
- The current `build-beryllium.sh` has replaced fragile hunk application with exact, idempotent Python string replacements that require exactly one expected old binding and verify both new strings afterward. The review patch remains in the repository and currently passes `git apply --numstat` format validation.
- The new validation run after this change is queued in Actions; do not claim the patch or build passed until that run reaches the compile and final verification steps.


## Build #146 failure and source-edit correction — 2026-12-15 22:55 UTC

- Run #146: https://github.com/synarwars/SynThink-5.10/actions/runs/49668017868
- Toolchain setup and source checkout succeeded. The new workflow patch-format step also passed `git apply --numstat`.
- The build stopped before Kconfig/compilation because the Python source-replacement code searched for a literal backslash-`t` sequence while the kernel source contains an actual tab. The source line was present; the scripted match was incorrectly escaped.
- Corrective commit: `ca074ccca3378861e58d88808c31d16981a0c465`. The fragile Python replacement was removed. The build script now verifies the expected old driver/DTS strings, runs `git apply --check` against the canonical patch, applies it with `git apply`, and verifies both resulting compatible strings.
- This is a build-script/source-patch integration failure, not a compiler failure. No Kconfig or kernel compile was reached.
- Next candidate run is the workflow triggered by commit `ca074ccca3378861e58d88808c31d16981a0c465` or later. It must pass actual source `git apply --check`, apply the patch, then proceed through Kconfig, `vmlinux`, modules, DTB and final checksums before the base build can be called successful.


## Current run state — 2026-12-15 22:57 UTC

- Build run #151: https://github.com/synarwars/SynThink-5.10/actions/runs/49668267558. Patch-format preflight passed, host dependencies passed, pinned Neutron toolchain installation is in progress. Source checkout and compile have not started yet.
- The current main build script uses `git apply --check` followed by `git apply` against the canonical NT36672A patch with sufficient context, then verifies both resulting compatible strings. Run #148 (49668049281) failed before Kconfig because an intermediate Python replacement block was missing its heredoc terminator; no compile ran.
- ROM audit run #46: https://github.com/synarwars/SynThink-5.10/actions/runs/49668271675. Parser preflight passed; ROM download/inventory is in progress, with system_ext reconstruction/metadata inspection queued.


## Git patch application follow-up — 2026-12-15 22:56 UTC

A local synthetic fixture test exposed one more issue before the next kernel run: Git rejects zero-context unified hunks by default even when their line numbers and old text are correct. The patch parser can count them, but `git apply --check` will not apply them without `--unidiff-zero`. We are keeping the safer default and adding surrounding source context instead.

- Canonical patch commit: `19d03021511838e743b805f7100809e7c4c52fc6` adds context lines around both the NT36xxx OF-table insertion and DTS compatible replacement.
- Root mirror commit: `ba29b254d5b2db6b46fd90877315add32498e33c`.
- A synthetic fixture containing the exact source lines passed both `git apply --check` and `git apply`; the expected NT36672A strings appeared at the expected lines afterward.
- This is a local patch-mechanics check only. The actual kernel source checkout must still pass the build script's `git apply --check`.
- Run #152 uses the previous zero-context patch snapshot and is not the final candidate. The next run triggered from commit `ba29b254d5b2db6b46fd90877315add32498e33c` or later is the first candidate with context-safe hunks.


## Full reference config and system_ext audit — 2026-12-15

- ROM audit run #43 (`49668037304`) completed the substantive inventory/reconstruction steps and uploaded the full report artifact. System, vendor and system_ext EXT4 images all passed `e2fsck -fn` with exit 0. System_ext contains framework/app/lib trees but no loadable kernel modules or firmware files.
- The corrected boot-image parser now reports five Beryllium DTBs in `boot.img` and the same five in `boot-4.9-gua.img`, with numeric board/MSM IDs. Both images have matching ramdisk fstab. `boot.img` additionally carries 12 generic Qualcomm reference DTBs.
- The audit now extracts embedded IKCONFIG from both kernels: official `boot.img` config is 143,446 bytes (SHA256 `8f211835f6b8bc8b6c6140e5e96f9659670fba0ace1fe53709146844b68c6e23`); GUA config is 139,787 bytes (SHA256 `8974e8870cfce44b4ec971e281b6e81d6b0b76a56f05fdceab5a667c55f540b1`). The GUA banner says 4.9.337-SynThink while its embedded config header says 4.9.230; use official boot.img config as the primary reference.
- Detailed feature-by-feature gaps are recorded in [REFERENCE-KERNEL-4.9.md](REFERENCE-KERNEL-4.9.md). Critical missing 5.10 components include KGSL, legacy WALT/SchedTune, FTS, Spectra camera and QCA CLD/WCN3990 support. These are not fixed by the current compile-only NT36672A OF alias.
- Build #151 (`49668267558`) passed patch-format preflight, host dependencies, pinned toolchain setup and source checkout. Its configure/compile step is now in progress: https://github.com/synarwars/SynThink-5.10/actions/runs/49668267558. The exact-replacement heredoc is closed correctly and the NT36672A patch passed a local `git apply --check` smoke test against the exact source lines. Wait for CI logs and final verification before calling the build successful.


## Current candidate after context-safe patch — 2026-12-15 22:56 UTC

- Build #155: https://github.com/synarwars/SynThink-5.10/actions/runs/49668538969
- Source framework commit: `ba29b254d5b2db6b46fd90877315add32498e33c`.
- The workflow's `git apply --numstat` patch-format check passed. Host dependency installation is in progress; the actual kernel source `git apply --check` has not run yet.
- This is the first candidate with the context-bearing patch plus the corrected Git-based application script. The earlier #146 and #152 runs use older snapshots and do not validate this candidate.
- Continue to treat the base kernel as unbuilt until the actual patch application, defconfig gates, vmlinux/modules/DTB compile and final checksum/ELF/FDT verification all pass.


## GPU ABI blocker discovered from ArrowOS vendor ueventd

- The ArrowOS vendor ueventd rules expect /dev/kgsl-3d0 and sysfs nodes under /sys/class/kgsl/kgsl-3d0. These are Qualcomm KGSL interfaces used by the vendor graphics/power stack.
- The current pundiramit 5.10 source has DRM_MSM but no drivers/gpu/msm KGSL subtree or CONFIG_QCOM_KGSL. DRM_MSM compile success does not provide the KGSL ioctl/sysfs ABI. Do not claim hardware-accelerated graphics is supported.
- Reference: the Linux 5.4.302 Qualcomm KGSL tree in umrsrn1318/akedore-neo (commit 435c610eeec8938f69134a63e7723fdb9c8fe6ed), plus the Beryllium Linux 4.9 tree in ethan-halsall/Simple-Kernel (commit 785c41b88bc46ca1aa4661d8a0ea678e4b42171f).
- A coherent Adreno 630/A6xx KGSL port, with GMU, IOMMU, clocks, regulators, interconnect, firmware, power control and vendor ioctl ABI, is a major next framework. Do not bind both KGSL and DRM_MSM to the same hardware.
- Detailed plan: [GPU_KGSL_PORT_PLAN.md](GPU_KGSL_PORT_PLAN.md).


## Latest Actions state — 2026-12-15 23:00 UTC

- Full ROM audit #43 (`49668037304`) is fully successful, including boot-image comparison, embedded IKCONFIG extraction, vendor/system/system_ext reconstruction and all three EXT4 integrity checks. Artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49668037304.
- Build #151 (`49668267558`) remains in the configure/compile step. Host setup, patch-format preflight, toolchain install and source checkout have passed; final `vmlinux`, modules, DTB and checksum verification are still pending.
- New validation work is running for the build-script syntax gate (#157, `49668790538`), Android 13 eBPF loader/JIT prerequisites (#156, `49668557227`), and NT36672A patch context (#155, `49668538969`). These are not green build results yet.
- The current source still has major Android vendor ABI gaps listed in `REFERENCE-KERNEL-4.9.md`; the current NT36672A alias is only an OF binding correction, not a full touch port. KGSL, FTS, Spectra camera, QCA CLD/WCN3990 and legacy scheduler compatibility remain staged work.


## Build queue update — 2026-12-15 23:02 UTC

- Build #151 (`49668267558`) remains in `Configure and compile kernel core, modules and beryllium DTB`; all preflight, host/toolchain setup and source checkout steps passed. No final build artifacts or verification result are available yet.
- Builds #155 (`49668538969`) and #156 (`49668557227`) are also in the compile step with the later NT36672A patch-context and Android 13 eBPF/JIT config changes.
- Latest build #157 (`49668790538`) has passed framework checkout, patch-format validation, host dependencies, Neutron Clang installation and source checkout. Its configure/compile step is now in progress. This is the newest candidate and includes the current build-script syntax changes. Treat no run as green until `vmlinux`, required DTB, modules inventory, config assertions, hashes and artifact upload all succeed.


## Vendor ABI matrix completed from ROM audit #43

- System, vendor and system_ext EXT4 images all passed `e2fsck -fn` with exit 0. No `.ko` modules or firmware files were found in system_ext; no vendor/system DLKM modules were found.
- Vendor firmware inventory found 17 files, including Adreno 630 GMU/SQE/ZAP, CAMERA_ICP, IPA firmware and TAS2559 DSP firmware. The vendor image's `firmware_mnt`, `bt_firmware` and `dsp` paths are mountpoints; modem and Bluetooth firmware are separate partitions not included in the ROM ZIP.
- Vendor ueventd confirms the ROM expects `/dev/kgsl-3d0`, `/dev/kgsl`, `/dev/ion`, `/dev/ipa`, `/dev/rmnet_ctrl`, FastRPC/SMD devices, camera V4L2/CVP/JPEG/MSM camera nodes, audio DSP devices and Goodix/FPC fingerprint interfaces.
- Current 5.10 defconfig has ION system heap, Qualcomm FastRPC/Q6V5/SMEM/SMD/QRTR, ath10k and SDM845 audio support. However KGSL, downstream camera, IPA/RMNET device ABI and the correct fingerprint driver are not yet validated. DRM_MSM alone does not satisfy KGSL vendor ioctls.
- Detailed inventory and port order: [VENDOR_KERNEL_ABI.md](VENDOR_KERNEL_ABI.md). This is a major compatibility gate beyond successful compilation.


## Five-variant Beryllium DTB scope — 2026-12-15

User explicitly requested DTBs for all POCO F1 Beryllium revisions, not only the MP v2.1 DTS currently used by the build.

- New detailed plan: [BERYLLIUM_DTB_MATRIX.md](BERYLLIUM_DTB_MATRIX.md).
- Confirmed Qualcomm board identity tuples from the downstream Beryllium DTS references:
  - P0 v2: board-id 60, msm-id 321/0x20000.
  - P0 v2.1: board-id 60, msm-id 321/0x20001.
  - P1 v2.1: board-id 61, msm-id 321/0x20001.
  - P2 v2.1: board-id 62, msm-id 321/0x20001.
  - MP v2.1: board-id 69, msm-id 321/0x20001.
- Important correction: P0 v2 and P0 v2.1 share board-id 60; selecting by board-id alone is unsafe. The full board/MSM tuple must be retained.
- The five board-revision DTBs and four panel alternatives are separate dimensions. ROM audit identified Tianma RM69299 and NT36672A, plus EBBG FT8716 and FT8719; both Novatek and FocalTech touchscreen node contracts also appear in the ROM DTBs.
- Qualcomm downstream references also expose P0/P1/P2/MP pinctrl overlays and vendor SoC/panel dependencies. These are not drop-in compatible with the selected upstream-style 5.10 DTS. Do not blindly copy them or create five wrappers that all point to the same MP v2.1 hardware description.
- Current 5.10 build still compiles only `sdm845-xiaomi-beryllium.dtb` (MP v2.1 identity). The five board-specific DTS wrappers, pinctrl/reserved-memory port, Makefile targets and CI checks remain TODO.
- No claim that all five DTBs are built or boot-tested. Existing MP v2.1 DTB must not be treated as safe for P0/P1/P2 devices.
- Acceptance criteria: compile all five DTBs; assert exact board-id + msm-id for each; compare reserved-memory, PMIC/pinctrl, touch/panel/regulator properties against ROM golden DTBs; then validate bootloader selection on physical hardware.


## Android 13 BPF/network baseline update

- The audited ArrowOS init tree includes the Android 13 BPF loader and creates /dev/net/tun. The checked-in Beryllium defconfig has TUN, VETH, netfilter/conntrack and the main network filtering stack.
- Run #83's older config had BPF_JIT disabled. The current build script explicitly enables and checks BPF, BPF_SYSCALL, BPF_JIT, HAVE_EBPF_JIT, CGROUP_BPF and NET_CLS_BPF; the workflow now verifies the same symbols.
- Build #157 (Actions ID 49668790538) is the first current candidate with the BPF_JIT gate and latest touchscreen patch/script checks. Its compile step is in progress; the log currently shows normal kernel compilation with no kernel compiler errors (the only error-pattern lines are host ldd broken-pipe diagnostics). Final vmlinux/DTB/config/checksum verification is still pending.
- Do not mark Android 13 BPF support complete until bpfloader starts and loads the ROM's BPF programs on the physical device.


## Verified baseline checkpoint — Build #155

Updated: 2026-12-15 UTC

- Workflow: [Build #155](https://github.com/synarwars/SynThink-5.10/actions/runs/49668538969)
- Run ID: `49668538969`
- Commit: `ba29b254d5b2db6b46fd90877315add32498e33c`
- Job ID: `152986111485`
- Result: **success**; job completed all 10 build/verification steps.
- Confirmed steps: patch-format preflight, host dependencies, pinned Neutron toolchain, source checkout, kernel configuration, `vmlinux` + modules target + current Beryllium DTB build, config/output/checksum verification, diagnostic collection and artifact upload.
- This run verifies the current build-script path, including the context-safe NT36672A OF-match patch. It is the first successful run after the earlier patch-application failures in this sequence.
- Scope limitation: it built the one existing `sdm845-xiaomi-beryllium.dtb` (MP v2.1 identity), not the five-revision matrix. It did not produce `Image.gz`, flash a boot image, or test hardware.

### Corrected current gate state

- [x] Expanded baseline compile + module target + current MP v2.1 DTB + output/checksum verification (Build #155).
- [x] NT36672A OF-compatible patch application/build path passed in Build #155.
- [ ] Port and compile P0 v2, P0 v2.1, P1 v2.1 and P2 v2.1 DTBs; retain MP v2.1 as its own target.
- [ ] Complete semantic comparison against the five ROM golden FDTs.
- [ ] Port EBBG/FT8719 driver, panel coupling and power sequencing; validate Tianma/NVT as well.
- [ ] Port and compile BakaSU Manual Hook; source audit currently shows missing required hook call sites.
- [ ] Validate Magisk ramdisk preservation and root modes separately.
- [ ] Validate UFS/ICE, display, GPU/KGSL, camera, USB data/OTG, charging, thermal, CPU frequency/idle, memory pressure and suspend/resume.
- [ ] Physical boot and soak testing on the target phone.

Older run-state notes below are historical snapshots. Build #155 supersedes the prior statement that no successful current baseline build was available.


## DTB source-layer audit — 2026-12-15

- Inspected all five downstream Beryllium wrapper DTS files and their board/pinctrl include inheritance.
- Confirmed that P1, P2 and MP inherit the P0 board DTSI and progressively inherit the P0 pinctrl definitions; P0 v2 is the only variant using the separate v2 SoC include, while all later revisions use v2.1.
- Confirmed that the selected 5.10 branch does not contain downstream `sdm845-v2.dtsi` or `sdm845-v2.1.dtsi` at the expected paths. The downstream vendor PMIC/pinctrl/display/audio/camera overlay files cannot be copied as-is into the selected upstream-style 5.10 tree.
- Decision: no placeholder DTB wrappers will be added. Port the SoC and pinctrl deltas first, preserving current reserved-memory and UFS/ICE configuration, then build and validate the five board variants.
- Build #155 log additionally confirms `modules.list` is empty with count 0. The modules target completed successfully; the current selected configuration built all selected drivers in-kernel rather than producing loadable `.ko` files. Do not claim loadable module coverage from this run.



## Latest verified build and next-stage gate — 2026-12-15 23:10 UTC

- Build #155 / run `49668538969` completed successfully. Job `152986111485` reports every step completed with conclusion `success`.
- The log confirms Linux 5.10 source checkout, Neutron Clang setup, NT36672A patch preflight/application, `olddefconfig`, `vmlinux`, `modules` target, one MP v2.1 DTB, config assertions, FDT header/size validation, SHA-256 checks and artifact upload.
- Verified output: `vmlinux` is AArch64 ELF; the generated DTB is a valid FDT (87,818 bytes); config and artifact checksums pass.
- **Important correction:** `out/dist/modules.list` is empty and `modules.count=0`. The modules target passed, but this build produced no loadable `.ko` files. This is consistent with selected drivers being built-in, but it means no loadable-module coverage has been demonstrated. A later module policy must be deliberate: keep boot-critical drivers built-in and only modularize drivers with proven early-boot/load-order safety.
- Build #155 config assertions prove symbols survived Kconfig; they do not prove those drivers are functionally integrated or that the vendor HAL ABI is satisfied.
- Current output still contains only `sdm845-xiaomi-beryllium.dtb` (MP v2.1), not the five board-revision DTBs. No `Image.gz` was generated.
- Diagnostic artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49668538969/artifacts/16939898007

### Corrected implementation state

- [x] Base Linux 5.10.3 core compile and AArch64 `vmlinux` verification.
- [x] Current MP v2.1 DTB compile and FDT header/size validation.
- [x] Required config assertions for UFS/ICE, EXT4/F2FS/VFAT, ZRAM/writeback interface, Binder/Ashmem, SELinux, PSI/memcg/cgroups/UCLAMP, USB DWC3/Type-C, I2C/QUP/GPI-DMA, NT36xxx and thermal/CPU-frequency framework symbols.
- [x] NT36672A OF-match correction applied in the CI build path.
- [x] SHA-256 verification and diagnostic artifact upload.
- [ ] Produce and inspect a non-empty module inventory only if selected driver policy requires loadable modules; current count is zero.
- [ ] Build the five board-revision DTBs with real SoC/pinctrl/reserved-memory deltas.
- [ ] Port and validate EBBG/FT8719 FocalTech and all ROM panel variants; NT36672A OF alias alone is insufficient.
- [ ] Integrate BakaSU v4.2.0-rc3 Manual Hook after porting and checking all required hooks.
- [ ] Validate Magisk ramdisk preservation and BakaSU root separately.
- [ ] Complete KGSL/Adreno 630, camera/Spectra, IPA/RMNET, audio DSP, Wi-Fi/Bluetooth, fingerprint and remaining vendor ABI drivers.
- [ ] Validate USB data/OTG, charging/charger detection, thermal zones/cooling, CPUFreq/idle, memory pressure/LMKD, suspend/resume and long-run stability.
- [ ] Perform physical POCO F1 boot testing against ArrowOS 13 vendor 4.9.337 with recovery/fastboot rollback available.

### Next work order

1. Build a machine-readable ROM-vs-5.10 driver/ABI gap matrix from the audited vendor nodes, firmware inventory and init/VINTF references.
2. Complete board/panel golden-DTB extraction and port the common DTS plus revision-specific deltas before enabling all five DTB targets.
3. Port one high-priority subsystem at a time (starting with touch/display and storage/boot-critical interfaces), compile, and record exact evidence.
4. Add BakaSU Manual Hook only as a separately pinned and independently validated stage; do not enable SUSFS or competing KSU trees in this first pass.

The CI result is a successful **build baseline**, not a bootable/release-ready kernel claim.


## Build #155 verified baseline — 2026-12-15 23:05 UTC

- GitHub Actions run #155 (`49668538969`), commit `ba29b254d5b2db6b46fd90877315add32498e33c`, job `152986111485`: **SUCCESS**. All 10 job steps completed, including source checkout, kernel configure/compile, output/config/checksum verification and artifact upload.
- Confirmed outputs: `vmlinux` (AArch64 ELF), `sdm845-xiaomi-beryllium.dtb` (FDT v17, 87,818 bytes), resolved `kernel.config`, `modules.list`, `modules.count` and `SHA256SUMS`. Artifact: `SynThink-5.10-beryllium-build-diagnostics` (ID `16939898007`).
- Important finding: `modules.count = 0` and `modules.list` is empty. The modules target succeeded, but the selected configuration produced no loadable `.ko` modules; selected drivers are built into the kernel. Do not claim external module coverage.
- Config gates verified include Android binder/binderfs, SELinux, EXT4/F2FS, UFS/ICE, USB DWC3/configfs/Type-C, QUP I2C/GPI DMA, NT36xxx, Tianma NT36672A panel, thermal, CPUFreq, PSI, memcg/cgroups, UCLAMP and Qualcomm SDM845 core support.
- This is a single MP v2.1 DTB build. It does not include the four other Beryllium board revisions, EBBG/FTS, KGSL, camera vendor ABI, root integration or physical boot tests.
- Host tooling emitted Node.js 20 deprecation warnings during artifact upload; these are workflow maintenance warnings, not kernel compile failures.
- Next priority remains boot-critical DTB/source compatibility and hardware driver ABI mapping, then staged root and performance integration. `Image.gz` packaging remains deferred.

### Current status after #155

- [x] Linux 5.10.3 baseline `vmlinux` and current MP v2.1 DTB compile.
- [x] Current NT36672A OF compatible patch application and verification.
- [x] Required configuration/output/checksum assertions pass.
- [ ] Five Beryllium board-revision DTS/DTB source port and compile.
- [ ] ROM-golden FDT semantic comparison (reserved memory, PMIC, pinctrl, touch/panel and regulators).
- [ ] NVT vendor-contract and FTS/EBBG driver/panel port.
- [ ] KGSL/GMU, camera/Spectra, IPA/RMNET, WLAN/BT, audio and fingerprint vendor ABI closure.
- [ ] USB host/device/OTG, charging/charger, thermal trips/cooling and CPU idle/frequency runtime validation.
- [ ] Magisk ramdisk-preservation and BakaSU Manual Hook integration/build/runtime tests.
- [ ] LMKD/PSI/zram/cgroup behavior and stutter benchmarking.
- [ ] Physical boot, recovery rollback, suspend/resume, charging, camera, display and soak tests.


## Verified baseline update — Build #157 and ROM audit #48

Updated: 2026-12-15 UTC

- [x] Build #157 passed completely: https://github.com/synarwars/SynThink-5.10/actions/runs/49668790538
- Build commit: `5d9c3819fad84bc1d0f5694ffc769d22d2185f7f`.
- Kernel source commit recorded by the job: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`, branch `beryllium-android-5.10`.
- Verified: patch-format and shell syntax preflight, host/toolchain setup, source checkout, Kconfig resolution, `vmlinux`, current MP v2.1 DTB, required config assertions, FDT header/total-size validation, SHA256 verification and diagnostic artifact upload.
- Current DTB size: 87,818 bytes. The build still produces only `sdm845-xiaomi-beryllium.dtb` (MP v2.1).
- `CONFIG_MODULES=y`; modules target succeeds, but `modules.count=0` and `modules.list` is empty. The selected drivers are built-in; there are no loadable .ko outputs in this build.
- Build artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49668790538/artifacts/16940648694 (expires 2026-12-29).
- [x] ROM audit #48 completed: https://github.com/synarwars/SynThink-5.10/actions/runs/49669703894. It uploaded artifact 16940603745. Its system_ext graphics scan found zero graphics binaries in the searched directories; this is not evidence that DRM is the vendor ABI and does not supersede the vendor KGSL evidence.
- [ ] Five-revision DTB port/compile/semantic comparison remains outstanding.
- [ ] No physical boot, Magisk, BakaSU, panel, camera, GPU, USB/charging, thermal or sustained-performance test has been performed.
- `Image.gz` remains intentionally deferred.

The consolidated per-subsystem implementation and acceptance status is now tracked in [SYSTEM_BRINGUP_MATRIX.md](SYSTEM_BRINGUP_MATRIX.md). This section supersedes earlier historical notes that Build #157 was still running or that no post-fix green build existed.


## Continued verification update — 2026-12-15 UTC

### CI runs after the baseline

- Build #156, run `49668557227`, commit `404f891e55f58f57db794159c7adca7142ed0155`: **SUCCESS**. All build steps completed, including source checkout, Kconfig, `vmlinux`/modules/DTB compilation, output verification, checksums and artifact upload. Its scope adds the Android 13 eBPF loader prerequisites; this is still the existing single MP v2.1 DTB baseline.
- Build #157, run `49668790538`, commit `5d9c3819fad84bc1d0f5694ffc769d22d2185f7f`: **SUCCESS**, but this was a syntax/preflight-only workflow run. It is not a fresh full kernel compile.
- Build #158, run `49671448896`, commit `ae53ce71b4136a6d5ceb2d9ca12275715278b5ae`: **IN PROGRESS at this update**. Patch-format validation passed; host dependency installation was still running. It has not yet reached toolchain install, kernel source checkout, compile or final output verification. Do not mark this run green until all build and verifier steps finish.

### Root integration recheck — BakaSU v4.2.0-rc3

- Official release page resolves v4.2.0-rc3 to signed commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. The official project describes Manual Hook as its non-GKI route (kernel 3.4–6.18), while Tracepoint Syscall Redirect is restricted to GKI 2.0. The 5.10 version number does not make this Beryllium tree GKI.
- The official integration guide says non-GKI integration is manual and that SUSFS is not supported out-of-the-box for non-GKI; SUSFS must be separately backported. Keep SUSFS disabled for the initial bring-up.
- BakaSU remains unintegrated. Missing call sites documented in `docs/BAKASU_INTEGRATION.md` must be ported and pass BakaSU's own Manual Hook checker before enabling `CONFIG_KSU`. No root grant, manager detection, SELinux, Magisk coexistence or runtime test has passed yet.
- Magisk remains a boot/ramdisk compatibility gate, not a kernel config option. Preserve the ArrowOS boot header/ramdisk/fstab and test Magisk-patched boot separately after a known-good 5.10 boot image exists.

### Current subsystem completion ledger

| Subsystem | Implemented / verified now | Still open; no success claim |
|---|---|---|
| Kernel core | Linux 5.10.3 `vmlinux`, modules target, one MP v2.1 DTB and output hashes passed in #155/#156. | Physical boot, long-run stability, kernel ABI and all five board DTBs. |
| Boot / ROM 4.9 environment | ArrowOS boot v1, ramdisk, fstab, AVB marker, partitions, UFS boot path and five Beryllium FDT identities audited. | Bootloader selection, AVB/vbmeta behavior, first-stage mounts, encryption and vendor HAL runtime on 5.10. |
| DTB / board | MP v2.1 tuple is compiled and validated. | P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 source ports; real SoC/pinctrl/reserved-memory deltas; semantic golden comparison. |
| Touch / display | NT36xxx build prerequisite and minimal NT36672A OF patch pass the current build path. | ROM's `novatek,NVT-ts` contract, firmware path, full regulator/reset/IRQ/pinctrl/suspend behavior; FocalTech `focaltech,focal`; RM69299 and EBBG FT8716/FT8719 panels. |
| GPU / display acceleration | DRM/MSM and Tianma panel compile gates pass. | Adreno 630 KGSL/GMU vendor ABI, firmware names, power/frequency controls and Android graphics HAL. DRM_MSM is not a KGSL substitute. |
| Memory / stutter | PSI, memcg, cgroups, UCLAMP, BPF/eBPF and ZRAM writeback interface config gates pass. | Legacy `/dev/stune` ABI, LMKD pressure behavior, MGLRU backport, reclaim tuning, frame pacing and real stutter benchmarks. No Simple LMK replacement enabled. |
| Thermal / CPU | Generic thermal, CPUFreq and SDM845 platform prerequisites pass config checks. | DTS thermal zones/trips, TSENS/PMIC sensors, cooling maps, GPU thermal throttling, governors/idle and sustained thermal soak. |
| Storage / filesystem | UFS QCOM/crypto, ICE/inline-crypto, EXT4/F2FS/VFAT, dm-crypt/verity and ZRAM loop/writeback prerequisites are gated. | Real UFS enumeration, key programming, userdata decrypt/mount, recovery, fsck/data-integrity and flash-wear tests. |
| USB / charging | DWC3, configfs, Type-C, regulator and thermal framework prerequisites are present. | USB PHY/role switch, ADB/MTP/PTP/OTG transfer, charger/PD, battery gauge, charge current, cable negotiation and thermal safety. |
| Camera | ROM camera_v2 topology and vendor firmware audited; 4.9 reference pinned. | Qualcomm MSM camera_v2/Spectra and sensor/CCI/CSIPHY/CSID/VFE/ICP/EEPROM/actuator/flash ABI port; preview/capture/video tests. |
| Audio / radio / sensors | Core Qualcomm IPC/SMEM/GENI config gates and ROM firmware paths audited. | Audio DSP/codec routing, WCN3990 Wi-Fi/BT, IPA/RMNET/modem, fingerprint and sensor driver ABI/runtime. |
| Root | Magisk ramdisk requirements and BakaSU tag/manual-hook source audited. | BakaSU source link, hook ports/checker, build/runtime; Magisk patched boot; coexistence/module-manager tests. |

### Next engineering order (do not skip gates)

1. Finish #158 and record its actual result/logs; if it fails, fix only the failing validator/build stage and rerun.
2. Keep the existing MP v2.1 output as a known-good compile baseline; do not relabel it universal.
3. Port and compile board-specific DTS layers only after SoC revision, pinctrl, PMIC and reserved-memory deltas are reconciled against the five ROM goldens.
4. Close the boot-critical storage/boot path (UFS + ICE + fstab + AVB + reserved memory) before feature drivers.
5. Port the correct panel/touch pair, then KGSL/GMU, thermal/power/charging, USB, camera and the remaining vendor ABI stack one subsystem at a time.
6. Integrate BakaSU Manual Hook only after its source-level checker passes; preserve and separately test Magisk ramdisk compatibility.
7. Run physical boot and subsystem tests with a recovery/fastboot rollback image. Only then optimize memory/scheduler/stutter and revisit `Image.gz` packaging.

No claim is made that all requested hardware/features are currently working. This ledger records the exact gap between successful compile checks and the required physical-device validation.


## Whole-kernel integration audit update — 2026-12-15

- Added [SYSTEM_INTEGRATION_MASTER_AUDIT.md](SYSTEM_INTEGRATION_MASTER_AUDIT.md) as the central evidence/gap register for boot chain, all five DTB revisions, panel/touch, GPU/KGSL, camera, VIDC, CPU/scheduler, memory/LMKD, storage/ICE, thermal, battery/charging, USB, audio, Wi-Fi/BT, modem/GNSS, fingerprint/sensors, secure world, Magisk and BakaSU.
- The audit explicitly distinguishes compile/config evidence from runtime behavior. Major known gaps include KGSL/Adreno 630, MSM camera_v2, MSM VIDC, EBBG/FTS, ROM NVT firmware contract, charger/fuel gauge, exact sensor/fingerprint SKU and secure-world ABI.
- Added a CI FDT parser that checks the current MP v2.1 DTB root properties: `qcom,board-id = <69 0>` and `qcom,msm-id = <321 0x20001>`. This prevents a valid-looking but wrong-board DTB from passing the baseline identity check.
- The new CI parser is pending its own Actions run; do not count it as passed until that run finishes green.
- BakaSU v4.2.0-rc3 remains pinned and source-audited. Manual Hook is the selected mode for this non-GKI kernel, but source integration, missing hook ports, checker, compile and runtime tests remain open.
- `Image.gz` remains deferred. No physical boot or bug-free claim is made.


## BakaSU Manual Hook source map — 2026-12-15

- Added [BAKASU_5_10_HOOK_MAP.md](BAKASU_5_10_HOOK_MAP.md) with exact Linux 5.10.3 call sites for execve, faccessat, stat, fstat return handling and reboot.
- Confirmed the tagged checker requirements against BakaSU v4.2.0-rc3. The current kernel source lacks the required markers; no KSU config has been enabled.
- This is the next root-integration preparation stage only. Actual hooks remain deferred until the exact handler signatures, compat behavior and error-path semantics are reviewed and the base boot path is established.


### DTB identity-check refinement — 2026-12-16

- Build #159 (run `49671511631`, commit `fc20c59f6d31c8f3d2042e38808ce7c95b4d78cc`) is the next full build validation. It strengthens the inline FDT parser to check structure/string block bounds and assert the currently built MP v2.1 root identity tuple `board-id = <69 0>`, `msm-id = <321 0x20001>`. At the latest poll, source checkout was in progress; compilation and verifier results are still pending.
- The separate five-tuple shell validator added in #158 checks P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1 **only when those five DTB files exist**. It is not wired as a passing CI gate yet, because four source targets have not been ported. The inline workflow parser in #159 still validates the single MP v2.1 DTB only.
- Build #160 (run `49671658711`) was queued after a comment-only clarification in the build script. It should compile the same current source/config; the comment change does not integrate BakaSU or alter kernel behavior.


### SoC-revision DTS source comparison — 2026-12-15

- Inspected downstream sdm845-v2.dtsi (685 lines) and sdm845-v2.1.dtsi directly. The v2 include contains real hardware deltas: TLMM compatible/PDC changes, SDHC2 workaround, memshare, GPU GX syscon, CPU clock, PCIe PHY sequence and modem offset. The v2.1 layer changes SPMI workaround, GCC compatible and apps-SMMU ASID-retention behavior.
- Inspected the five board wrappers plus P0 board/pinctrl include chain. P0 includes substantial PMIC/pinctrl, camera, Bluetooth, fingerprint, regulators, display and board-peripheral data; P1/P2/MP inherit through separate board and pinctrl layers.
- This confirms why changing only board/MSM IDs would be unsafe. These deltas are now recorded in BERYLLIUM_DTB_MATRIX.md; no additional board DTB is claimed built.
- Next DTB implementation gate: map v2/v2.1 semantics to the selected 5.10 SDM845 bindings, then port common P0 board and per-revision pinctrl/board deltas. Keep the existing MP baseline intact until semantic comparisons pass.

## Thermal/CPU/memory source audit — 2026-12-15

- Found a concrete thermal gap: SDM845 DTSI defines TSENS0/TSENS1 and thermal zones, but the original Beryllium defconfig did not enable `QCOM_TSENS`.
- Updated `.github/scripts/build-beryllium.sh` to enable and require `QCOM_TSENS`, `QCOM_QFPROM`, `THERMAL_OF`, user-space thermal governor, CPU thermal and devfreq thermal. Added source guards for the DTS TSENS nodes and thermal zones.
- The defconfig already has `ARM_QCOM_CPUFREQ_HW`, and the shared DTSI assigns both CPU domains to `cpufreq_hw`; the build script now requires this symbol explicitly.
- This change has **not yet passed CI**. Run the updated build and confirm `olddefconfig` retains the symbols before marking the thermal/CPU config gate complete.
- Source scan found no MGLRU option in the selected branch's `mm/Kconfig`; MGLRU remains a backport task. Simple LMK is not integrated; keep Android userspace LMKD/PSI/memcg as the initial baseline. Charging and USB power-path driver binding still need a dedicated PMIC/DT audit.
- Detailed findings and remaining checks: [THERMAL_CPU_MEMORY_AUDIT.md](THERMAL_CPU_MEMORY_AUDIT.md).


## Current CI/DTB gate snapshot — 2026-12-15 23:16 UTC

- The current build script invokes `.github/scripts/verify-beryllium-dtb.sh mp-v2.1 <built-dtb>` immediately after DTB compilation. It verifies the built DTB model, root compatible, exact MP v2.1 board-id and msm-id.
- The build workflow installs `device-tree-compiler`, which provides `fdtget` required by that verifier.
- This remains a **single-DTB MP v2.1 gate**. The five-variant identity script is not yet a passing CI gate because four real hardware descriptions have not been ported and compiled. Cosmetic wrappers that only change board/MSM IDs are explicitly rejected.
- At this snapshot, overlapping Actions runs #158–#164 were still in progress. #158/#159 had reached kernel configure/compile; #160 was at source checkout; #161/#162 were installing the toolchain; #163/#164 were installing host dependencies. These are successive push-triggered runs, not independent hardware-variant tests. Do not mark any successful until the complete job and output verification finish.
- Completed green baselines remain #155 and #156. Judge the newest source changes by the latest completed run, not by an older green run.
- Next gate: map v2/v2.1 SoC semantics, P0/P1/P2/MP board and pinctrl overlays, reserved-memory, PMIC and panel/touch contracts to the selected 5.10 bindings; then add all five Makefile targets and semantic ROM-golden comparisons.
- No physical boot, bug-free, root, touch, display, GPU, camera, USB/charging or thermal runtime success is claimed. `Image.gz` and flash packaging remain deferred.


## Compiled DTB identity gate — pending CI

- Added reusable `.github/scripts/verify-beryllium-dtb.sh` with expected tuples for P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1.
- Current build invokes only the MP v2.1 case and verifies model, root compatible, board-id and msm-id via `fdtget`. Four additional variants remain unbuilt because their actual board/SoC/pinctrl deltas are not ported.
- Added `device-tree-compiler` to CI host dependencies to provide `fdtget`.
- Latest combined validation is [Build #164](https://github.com/synarwars/SynThink-5.10/actions/runs/49671857413), which also adds required SDM845 TSENS and CPUFreq hardware config checks. At this checkpoint, dependency installation passed and pinned toolchain installation was running; no final result is claimed.
- The complete expected five-tuple map and limitations are in [BERYLLIUM_DTB_MATRIX.md](BERYLLIUM_DTB_MATRIX.md).

## Consolidated CI poll — 2026-12-15

- Build #155 (run 49668538969) remains the last confirmed green full compile baseline: all 12 steps passed. It compiled only the existing MP v2.1 DTB and produced zero loadable modules. Physical boot remains untested.
- Build #161 (run 49671824061) adds the reusable five-variant DTB identity validator. Build #162 (run 49671837908) wires a single MP v2.1 identity check into the build script. Build #163 (run 49671855463) installs device-tree-compiler tools. Build #164 (run 49671857413) adds explicit TSENS and Qualcomm CPUFreq HW config checks.
- At this poll, runs #161–#164 were still in progress; source checkout had not completed. Do not mark the validator or TSENS/CPU config changes passed until final Actions conclusions and resolved-config checks are green.
- Source review independently confirms the target sdm845.dtsi contains two TSENS controllers, CPU/GPU/AOSS thermal zones and cpufreq_hw domains. QCOM_TSENS depends on QCOM_QFPROM and ARCH_QCOM; the target defconfig already provides QCOM_QFPROM. The updated build enables QCOM_TSENS and checks ARM_QCOM_CPUFREQ_HW, but compile/runtime confirmation is pending.
- Memory/stutter remains conservative: preserve Android lmkd + PSI + memcg + cgroups + ZRAM. MGLRU is not present in this branch's mm/Kconfig scan; Simple LMK and schedtune are not integrated. Do not add a competing killer or claim stutter improvements without device benchmarks.
- Five real board DTS variants remain unported. The five-tuple script is an identity checker only; no synthetic wrappers or MP hardware reuse are accepted as all-board support.

Next gate: complete the in-flight CI checks, then continue the real DTS/SoC/pinctrl port and boot-critical UFS/ICE/reserved-memory audit. Image.gz remains deferred; no physical boot or bug-free claim is made.


## USB/charging source audit — 2026-12-15

- Compared the selected 5.10 branch against Aozora Beryllium Linux 4.9.337 commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.
- The 4.9 reference includes PMIC `pmi8998_charger`, SMB1355 charger instances, QPNP FG Gen3, QPNP SMB2/QNOVO, Beryllium battery-data profiles, USB VBUS/extcon wiring and charger thermal cooling links.
- The selected 5.10 power-supply Kconfig/Makefile scan does not expose the matching QPNP SMB2, FG Gen3, SMB1355 slave charger or QNOVO symbols; its Beryllium DTS only includes the PMIC base description, not the complete charger/battery overlay.
- Current USB DWC3/configfs/Type-C config assertions are not sufficient to claim charging or battery support. The matching vendor charger stack and DTS are a major open port.
- Detailed reference and safe port order: [USB_CHARGING_PORT_AUDIT.md](USB_CHARGING_PORT_AUDIT.md).


## SDM845 thermal / CPUFreq hardware wiring audit

- Confirmed source nodes in the selected `sdm845.dtsi`: TSENS compatibles, `cpufreq_hw@17d43000`, and thermal-zones.
- Confirmed driver/config relationships: `QCOM_TSENS` depends on `QCOM_QFPROM`; `ARM_QCOM_CPUFREQ_HW` builds `qcom-cpufreq-hw.o`.
- The build script now checks these source nodes and config symbols rather than relying on `THERMAL=y` / `CPU_FREQ=y` alone.
- CI result is pending in [Build #164](https://github.com/synarwars/SynThink-5.10/actions/runs/49671857413). Even if it passes, sensor values, policy operation, thermal limits and cooling behavior still require device testing.


## Thermal/CPU power source audit — 2026-12-15 23:20 UTC

- Added [THERMAL_CPU_MEMORY_AUDIT.md](THERMAL_CPU_MEMORY_AUDIT.md) and linked it from the bring-up index, subsystem matrix and master audit.
- Confirmed from the exact 5.10 source that CPU0–CPU3 and CPU4–CPU7 use two `cpufreq_hw` domains; the shared SDM845 DTSI contains TSENS0/TSENS1, CPU thermal zones/cooling maps and GPU top/bottom thermal sensors. The build script now explicitly requires the TSENS and Qualcomm CPUFreq HW drivers.
- Found an additional PMIC thermal gap: `pm8998.dtsi` references `qcom,spmi-temp-alarm` and the PM8998 ADC5 die-temperature channel, but the SynThink build script does not yet require `CONFIG_QCOM_SPMI_TEMP_ALARM` or `CONFIG_QCOM_SPMI_VADC`. These drivers are the next isolated config correction after the active build queue completes; no thermal thresholds are being changed.
- At this poll, runs #158–#164 had all reached the kernel configure/compile step with no failed steps reported yet. None had completed its final output/checksum gate; no new green result is claimed.
- The thermal audit also records that GPU thermal cooling cannot be considered complete until the vendor KGSL/Adreno path is ported and linked to the cooling-device model. Charger/fuel-gauge/SMB2 support remains a separate open driver family.


## Golden DTB and SDM845 revision audit — 2026-12-15

- Added [ROM_GOLDEN_DTB_COMPARISON.md](ROM_GOLDEN_DTB_COMPARISON.md) using ROM audit #48 and Build #157 artifacts. The four v2.1 board FDTs differ only in root model/board identity; P0 v2 has three additional SoC properties. The current MP v2.1 build matches board/MSM IDs but has a critical reserved-memory mismatch, including XBL region placement/size and missing dynamic pools/ramoops/splash reservations.
- Added [SDM845_REVISION_DRIVER_MATCH_AUDIT.md](SDM845_REVISION_DRIVER_MATCH_AUDIT.md). Selected 5.10 GCC, SPMI, TLMM, PDC and SMMU drivers do not all match the vendor v2/v2.1 compatibles or consume the P0 v2 properties. Port driver quirks only after checking the exact 4.9 implementation.
- These findings supersede any assumption that a green single-DTB build is already boot-safe. Do not flash until the reserved-memory and driver-match gaps are resolved.


## Charging/USB-PD vendor ABI audit — 2026-12-15 UTC

- Compared the pinned Aozora Beryllium 4.9.337 source at `49ad7e7fe816d44bc99f6cacd21c142e79e04e66` with the selected 5.10 branch. The ROM-era defconfig selects `QPNP_FG_GEN3`, `QPNP_SMB2`, `QPNP_QNOVO`, `QPNP_USB_PDPHY`, QPNP ADC thermal support and QPNP regulators.
- The selected 5.10 source tree has no `drivers/power/supply/qcom/` subtree and lacks the matching FG Gen3/SMB2/Qnovo/PMIC-voter/batterydata/smb-lib source family. Generic `qcom_smbb` is not an equivalent replacement for the actual SMB2 peripheral.
- The generic DWC3, configfs and Type-C symbols already in the build do not prove the vendor USB-PD PHY, charger negotiation, battery BMS properties or OTG VBUS/VCONN regulator contract.
- Recorded the source comparison and port requirements in [THERMAL_CPU_MEMORY_AUDIT.md](THERMAL_CPU_MEMORY_AUDIT.md), and corrected the master/subsystem matrices to name SMB2 (not SMB5) as the actual ROM target.
- **Not implemented:** no charger/fuel-gauge source port, no QPNP USB-PD PHY port, no charge-current or battery-HAL runtime validation. This must be a coherent driver-family backport, not a config-only enablement.


## Verified base-build checkpoint — Build #165 (2026-12-15 UTC)

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226

- [x] GitHub Actions job completed successfully; all build, config/output verification, diagnostic collection and artifact upload steps passed.
- [x] The FDT parser NUL-terminator correction on main commit `70c68bc71be2badfa5e4bcc01ac9a342b9af376b` is verified by this run.
- [x] Linux 5.10 source configured and compiled; `vmlinux` linked as AArch64 ELF.
- [x] Beryllium DTB compiled and FDT header/size plus MP v2.1 board identity passed: `qcom,board-id=(69,0)`, `qcom,msm-id=(321,131073)`.
- [x] Resolved config assertions passed for the currently gated storage/encryption, EXT4/F2FS/VFAT, Binder/Ashmem, SELinux, USB DWC3/Type-C, I2C/QUP/GPI-DMA, Novatek NT36XXX, Tianma NT36672A panel, thermal, CPUFreq, PSI, memcg/cgroups/uclamp, QCOM LLCC/RPMh/GENI/SMEM/SMP2P options.
- [x] Output and SHA256 checks passed; diagnostic artifact uploaded: https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226/artifacts/16942089491
- [!] The artifact/log reports `modules.count=0`. This is accepted by the workflow because selected drivers are built-in; it does not mean every required hardware driver exists or that vendor modules are supported.
- [!] Only the MP v2.1 Beryllium DTB is built and checked. Other Beryllium board revisions/panel combinations are not established by this run.
- [!] This is a kernel-core/DTB compile gate only. No Android boot image was generated in this run, no device boot was attempted, and no GPU/display HAL, camera, charger, touchscreen runtime or root runtime success is claimed.

## Staging branch Image.gz deferral correction

Branch: `work/full-source-bootstrap`.

- The earlier staging run #166 (run `49674140979`) failed after `vmlinux` linked because that older workflow revision still asserted that `Image.gz` must exist. The log explicitly ends with `ERROR: Image.gz was not produced`; this is an obsolete workflow expectation and not a compiler failure.
- The staging branch was then corrected: compile target is `vmlinux dtbs`, the build script has no `Image.gz` references, artifact collection is for `vmlinux` + DTB + config, and the workflow is manual-dispatch only.
- The corrected staging branch head at this checkpoint is recorded in the repository's branch history. It has not yet been manually dispatched and revalidated after the correction. Do not treat the earlier #166 failure as a failure of Build #165 or as evidence against the current corrected staging script.
- The main branch already builds `vmlinux modules dtbs` and records `Image.gz` as deferred. Keep this distinction clear when reporting Actions results.


## Boot-critical XBL reservation correction — 2026-12-15

A direct comparison of the pinned Beryllium Linux 4.9.337 `sdm845.dtsi` and selected Linux 5.10.3 source found one exact fixed-range mismatch:
- Vendor 4.9 XBL: `0x85d00000 + 0x200000`.
- Unpatched 5.10 base: `0x85e00000 + 0x100000`.
- The 5.10 hyp reservation ends at `0x85d00000`; vendor XBL begins exactly there and ends at `0x85f00000`.

Added `patches/beryllium/0002-match-xbl-reservation-to-vendor-dtb.patch` and wired the build script to apply it idempotently and verify both node name and exact `reg` range. The patch's hunk syntax/context passed a synthetic `git apply --check` test. It still requires a full pinned-source Actions run and compiled-DTB inspection before marking the fix verified.

Reserved-memory arithmetic was also corrected in the audit: the vendor `removed_region` is `0x85fc0000 + 0x4b40000`; current 5.10 split AOP/CMD-DB/SMEM/TZ spans sum to the same total. This fixes an audit-text typo, not a kernel code change.

Main Actions runs #167–#169 were triggered by successive patch/script commits. Their final conclusions must be checked individually; only a completed green run containing the XBL patch application and DTB verification can close this gate. No Image.gz is built, and no physical boot is claimed.


### XBL patch path correction

The first XBL build-script revision referenced `.github/patches/beryllium`, while the new patch was committed under the repository-root `patches/beryllium` directory. This path mismatch was caught before claiming success and corrected in main commit `6af10b2f56df5d29d79aea16f34b6841f979d646` to use `$SCRIPT_DIR/../../patches/beryllium`.

Runs #167–#169 were cancelled as successive commits superseded them. Main Build #170 (run `49677326785`) is queued on the corrected commit. Its compile and DTB result is still pending. Do not count the earlier cancelled runs as validation.

---

## Current checkpoint — 2026-12-16 (supersedes the older CI history above)

**Build #301 PASS** on framework commit `26cf590a532265c5bd9ac4cefe5c855415cf4f1d`: https://github.com/synarwars/SynThink-5.10/actions/runs/49825914214. **Patch validation #80 PASS:** https://github.com/synarwars/SynThink-5.10/actions/runs/49825914212.

CI checked out Linux source revision `8675b51ec28a3feafed4e230dd9f62f11b3d8903` and built AArch64 `vmlinux`, the modules target and MP v2.1 DTB. FDT v17, 87,848 bytes, board-id `(69,0)`, msm-id `(321,0x20001)`. Config, output, checksum, FDT header/bounds and identity gates passed. Artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49825914214/artifacts/17014041745.

BakaSU v4.2.0-rc3 Manual Hook source is now linked and compiled in Build #301. This proves compile integration only; runtime root grant/revoke, SELinux, reboot and suspend/resume remain untested. Magisk boot-v1 ramdisk/AVB testing is separate and untested.

Build #301 reported zero loadable `.ko` files. This is not treated as proof of missing drivers or proof of complete coverage. The subsequent build framework now exports and checks Kbuild `modules.builtin` for the NVT and EDT touch drivers, stages it in the artifact and validates its checksum.

Build #301 also exposed a DTC warning for the Beryllium DSI `panel@0:reg` cell format. The exact `sdm845.dtsi` was inspected; a targeted one-address-cell/zero-size-cell declaration was added to the `&dsi0` overlay. The workflow now fails if the exact panel warning remains. Patch validation #81, #82 and #83 passed the transformation/patch checks.

Follow-up full builds #302–#306 are running or queued at this audit; their final results must be checked before the DSI warning or built-in inventory is marked verified:
- #302: https://github.com/synarwars/SynThink-5.10/actions/runs/49828853396
- #303: https://github.com/synarwars/SynThink-5.10/actions/runs/49829191767
- #304: https://github.com/synarwars/SynThink-5.10/actions/runs/49829249812
- #305: https://github.com/synarwars/SynThink-5.10/actions/runs/49829691497
- #306: https://github.com/synarwars/SynThink-5.10/actions/runs/49829756120

Detailed audits: [Build #301 verification](BUILD_301_VERIFICATION_AND_NEXT_STAGE_2026-12-16.md), [DSI panel and built-in inventory follow-up](DSI_PANEL_ADDRESS_CELLS_AND_DRIVER_INVENTORY_2026-12-16.md).

**Still not boot-ready:** only MP v2.1 DTB is built; the other four board revisions and full golden-DTB semantic comparison remain open. Linux 4.9 vendor module ABI is not compatible by assumption. KGSL/GMU, camera/VIDC, PMIC charging/USB-PD, panel firmware and touch hardware, remaining peripherals, physical boot, encrypted `/data`, root runtime and stability/performance tests remain open. `Image.gz` remains deferred.

Local clone refresh was attempted but this runtime could not resolve `github.com`; the GitHub repository is updated, but the local `/mnt/data/SynThink-5.10` directory is not synchronized.

---

## Latest superseding checkpoint — 2026-12-16 (Build #306)

**Build #306 PASS:** https://github.com/synarwars/SynThink-5.10/actions/runs/49829756120 — framework SHA `7784ca57b85796b834de30438dd809720c36adef`, kernel source SHA `8675b51ec28a3feafed4e230dd9f62f11b3d8903`. All 12 steps passed, including core, modules target, MP v2.1 DTB, resolved config, output and checksum gates. Artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49829756120/artifacts/17014289313.

Build #306 has 704 built-in entries. NVT `nt36xxx` and EDT `edt-ft5x06` are present. `.ko` count remains zero. The targeted DSI panel `reg_format` / `avoid_default_addr_size` DTC warning gate passed and the warning is absent. Compiler warnings remain (including NVT `finger_cnt`, `of_touchscreen.c` boolean bitwise OR, and existing warnings in multiple subsystems); they are not globally suppressed.

New source/config stage: exact PM8998 DTSI has active SPMI ADC5 and PMIC temperature-alarm nodes, and Beryllium enables SDM845 DWC3 USB1. Framework commits `0ae3489` and `7ff23d9` enable `QCOM_SPMI_ADC5`, `QCOM_SPMI_TEMP_ALARM`, and `USB_DWC3_QCOM`, then gate config and built-in inventory. Build #307 (`49833492829`) and #308 (`49833537555`) plus patch validation #84 (`49833492777`) are running/queued at this point; these additions are not yet validated.

LZ4 v1.11.1 remains deferred: its userspace library/CLI release is not a drop-in kernel implementation. Do not replace in-tree Linux 5.10 `lib/lz4` wholesale; a selective kernel API port and zram/filesystem round-trip tests are required.

Source-tree gaps: no legacy KGSL `drivers/gpu/msm`; no SDM845 vendor `camera_v2`; no gadget `f_mtp.c`. DRM MSM/CAMSS/Venus/FunctionFS alone do not prove ArrowOS vendor HAL or MTP/ADB compatibility. Full charger/USB-PD and battery/fuel-gauge stack remains open.

Still not boot-ready: four other board DTB variants, reserved-memory semantic parity, vendor 4.9 ABI ports, GPU/camera/charger/touch firmware and hardware validation, Magisk/BakaSU runtime tests, encrypted `/data`, physical boot and stutter/thermal/charging/camera/suspend tests. `Image.gz` remains deferred.

Detailed evidence: [Build #306 verification and next hardware stage](BUILD_306_VERIFICATION_AND_NEXT_STAGE_2026-12-16.md). Local `/mnt/data/SynThink-5.10` is not synchronized because this runtime cannot resolve `github.com`.

## Touchscreen compatibility correction

Build #306 confirms generic NVT NT36XXX and EDT FT5x06 objects compile as built-ins. It does not establish vendor panel compatibility. The target's NVT compatible/property contract still differs from ROM `novatek,NVT-ts`; generic EDT FT5452/FT8719 match data is not the Xiaomi `focaltech,focal` vendor protocol. The Akedore FTS reference depends on Xiaomi DRM notifier/display callbacks, `tp_common.h`, charger hook and firmware/pramboot assets. DT2W is not hardware-verified; DT2S remains a userspace/display policy unless the ROM defines a kernel input contract. Details: [touch/display reference](AKEDORE-TOUCH-DISPLAY-REFERENCE.md).

## Build #307 result

**Build #307 PASS:** https://github.com/synarwars/SynThink-5.10/actions/runs/49833492829. All 12 steps passed. The resolved config and compile log confirm `CONFIG_QCOM_SPMI_ADC5=y`, `CONFIG_QCOM_SPMI_TEMP_ALARM=y`, and `CONFIG_USB_DWC3_QCOM=y`; the ADC5, PMIC thermal alarm and Qualcomm DWC3 glue objects compile built-in. Inventory: 707 built-in entries, 0 loadable `.ko` files. Artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49833492829/artifacts/17017572036.

Build #308 (`49833537555`) is still in progress to validate workflow-level config/inventory/checksum assertions. Build #307 does not prove physical USB/charging/thermal behavior.

## Exact 4.9.337 vendor reference found

Inspected `LineageOS/android_kernel_xiaomi_sdm845:lineage-22.2` commit `b6fde6a2f450b5bac9a3db05b3cae3aa835be608`; Makefile confirms Linux 4.9.337. It provides concrete Beryllium reference sources for KGSL/Adreno A6xx, camera_v2, QPNP SMB2/FG/QNovo, ADC-TM/BCL thermal, DWC3 MSM/DBM, MTP/PTP gadget functions, NVT/FTS touch and all five Beryllium board DTS variants. It is a reference, not yet proven identical to the exact ArrowOS vendor commit.

The pinned 5.10 tree lacks legacy KGSL, camera_v2, SMB2/FG/QNovo, DWC3 MSM/DBM and MTP sources. Build #307's upstream PMIC ADC/thermal alarm and DWC3-QCOM drivers are useful foundations but do not close these vendor stacks. Port matrix: [VENDOR_4_9_337_PORT_REFERENCE_MATRIX_2026-12-16.md](VENDOR_4_9_337_PORT_REFERENCE_MATRIX_2026-12-16.md).

Scheduler/stutter audit: the 4.9.337 reference contains WALT and schedtune (`kernel/sched/walt.c`, `tune.c`, headers); the pinned 5.10 target has neither. PSI/memcg/UCLAMP/ZRAM/BFQ are enabled, but that is not proof of equivalent ROM scheduler policy or reduced stutter. WALT/schedtune port or ROM perf-HAL/cgroup replacement must be validated before performance claims. MGLRU is absent from this pinned 5.10 tree; no guessed symbol has been enabled.

**Security baseline warning:** pinned source is Linux 5.10.3 (`SUBLEVEL=3`, 2020-era source commit), while upstream `gregkh/linux:linux-5.10.y` is Linux 5.10.276 at commit `07cb8213d114e4f92a680fdc0c8466a7f4cb23e7` (2026-12-01). Current green builds are not a current-stable/security baseline. The 5.10.3→5.10.276 delta must be audited and rebased/backported without losing Qualcomm/Android changes before release; no bulk merge has been attempted. See the vendor port matrix.

Non-destructive 5.10.3→5.10.276 stable merge-base/conflict audit has been added as a separate workflow. Run #1 (`49838240412`) is in progress. It fetches the pinned device source and upstream stable history, reports the true merge base and conflict set, and does not apply a merge. Build #309 and patch validation #85 were also triggered by the new script commit; Build #308 remains in progress.


---

## Superseding live checkpoint — Build #309 and raw Image priority (2026-12-16)

**Build #309 PASS:** [run 49838207464](https://github.com/synarwars/SynThink-5.10/actions/runs/49838207464), framework SHA `33645323920f456fc09f39cff04e14860cc42430`. All 12 steps passed. Diagnostic artifact [17018823337](https://github.com/synarwars/SynThink-5.10/actions/runs/49838207464/artifacts/17018823337), 160,057,319 bytes. It is not a flashable boot image.

The next build-framework change now compiles and exports uncompressed ARM64 `Image` while continuing to defer `Image.gz`. CI checks the raw Image, stages it under `out/dist/Image`, and includes it in the checksum and diagnostic upload. This is the fastest safe route toward a device test, but raw Image still requires integration into the exact ROM boot image with the correct board DTB and preserved ramdisk/header metadata. Do not flash the diagnostics archive or raw Image directly.

Previously verified configuration includes BakaSU v4.2.0-rc3 Manual Hook compile prerequisites, NVT/EDT generic drivers, PM8998 ADC5/thermal alarm, Qualcomm DWC3 glue, UFS/ICE, Android Binder/SELinux and ZRAM backing interface. These are build/config gates only, not runtime proof.

Critical blockers remain: exact Beryllium board variant and all five DTB semantics; Linux 4.9 vendor ABI replacements; KGSL/Adreno 630/GMU; camera_v2/VIDC; QPNP fuel gauge/charger/USB-PD/MTP; correct vendor NVT/FTS panel firmware and DT2W; FT5452 gesture backport; DT2S userspace policy; BakaSU runtime and Magisk ramdisk validation; LZ4 selective backport; WALT/schedtune and stutter benchmarks; encrypted /data, thermal, charging, USB, camera and physical stability tests.

The local `/mnt/data/SynThink-5.10` directory is not claimed synchronized until a local checkout is confirmed. GitHub remains the source of truth.

## Superseding checkpoint — Build #311 (2026-12-16 16:22 UTC)

**Build #311 PASS:** https://github.com/synarwars/SynThink-5.10/actions/runs/49842839718, framework SHA 84a13b6ec7b7d22a6c44b5cf9c06a553202e06df. All 12 job steps passed. This run verifies the uncompressed ARM64 Image output, current MP v2.1 DTB identity/FDT, required config, output inventory and SHA256 manifest. Artifact 17020883006 (175,719,643 bytes; SHA-256 2af5fe84454c5afab63b2e8687ab295ca48db4ceef383db8ee17ec0c6e6ba102) is diagnostics only, not a flashable boot image. Build #310 also passed.

Current verified state: AArch64 Image, vmlinux, one MP v2.1 Beryllium DTB, resolved config and checksums. Loadable .ko inventory remains zero. The current DTB does not cover P0/P1/P2 board revisions. No physical boot, ROM 4.9 vendor ABI validation, Magisk runtime test, BakaSU/ReSukiSU root grant test, or camera/charging/USB/touch/thermal soak test has been completed.

**Packaging decision:** one All-in-One recovery ZIP for both TWRP and OrangeFox; no separate module ZIP. The existing AnyKernel3 script is still a scaffold. A safe test ZIP cannot yet be assembled because the exact ArrowOS boot image/boot metadata and matching device board revision/panel tuple are not confirmed in the build context. Do not flash the diagnostics artifact or treat the MP v2.1 DTB as universal.

Immediate blockers: Linux 5.10.3 to current 5.10.y stable audit; five-variant DTB port; vendor 4.9 KGSL/GMU, camera_v2/VIDC, charger/fuel gauge/USB-PD/MTP and touch protocol ports; FT5452 gesture adaptation; Magisk/BakaSU runtime tests; LZ4 1.11.1 selective backport/regression tests; WALT/schedtune or ROM perf-HAL compatibility; physical boot and stability matrix. The ordered list is in PROGRESS_2026-12-16.md.
## Boot image references received — 2026-12-16

Both boot image references have been supplied by the user. Stock ROM image: boot.img (67,092,480 bytes; SHA-256 40aa0fc9aa015793eddc6153b32794bdc88004ea3b2507cfe40971d68c7c8682). Currently working image: boot-working.img (67,108,864 bytes; SHA-256 bd84ae7f6386f6cfc18e47e00372d9398cfd71b9227c536a950e04ebfcddc2df). Both have Android boot header v1 and 4096-byte page size; kernel and ramdisk sizes differ. Header dtb_size and recovery_dtbo_size are zero. These observations do not establish appended DTB, board/panel variant, AVB state or ramdisk equivalence.

Do not ask for these files again. Next work: unpack and compare both images, inspect ramdisk/cmdline/boot metadata/AVB/DTB placement, identify board variant and compare stock/working kernels. Then match SynThink Image and correct DTB before building the single TWRP/OrangeFox All-in-One ZIP. Binary boot images are intentionally not uploaded into the public repo. Full record: docs/bringup/BOOT_IMAGE_INPUTS_2026-12-16.md.

## 2026-12-16 follow-up: user boot image comparison and stable audit

The supplied `boot-working.img` kernel is confirmed by its embedded banner to be Linux `4.9.337-SynThink`, not 5.10. Its appended kernel FDT table contains five Beryllium board variants (P0 v2, P0 v2.1, P1 v2.1, P2 v2.1, MP v2.1); the stock boot contains those five plus 12 generic SDM845 FDTs. The current 5.10 CI output's MP v2.1-only DTB is therefore not yet an equivalent board matrix. The working ramdisk also carries additional `init.tuna.rc` / `fstab.tuna` entries absent from stock; do not discard them until their purpose is traced. Full boot footer/AVB/cmdline validation remains open. Details: [boot image input and comparison record](BOOT_IMAGE_INPUTS_2026-12-16.md).

The Linux 5.10.276 stable merge-tree audit reports 63 conflicts and no merge was applied. Wholesale merge is deferred; see [stable merge audit](STABLE_MERGE_AUDIT_2026-12-16.md).

Patch-check workflow parity fix committed as `8795db9604e949369c2cf3c62aa662a3c1f5ae05`: validator now applies the same DSI child address/size-cell transformation as the build script. Validation run #87 (`49852915511`) was still running at the last check; it is not yet marked passed. No new kernel build on this HEAD is claimed.


## Boot-image metadata re-check — 2026-12-16

- Both supplied boot images have identical Android v1 kernel command lines; the command line identifies the UFS boot device at `soc/1d84000.ufshc` and DWC3 controller `a600000.dwc3`.
- Stock boot image has AVB footer `AVBf` v1.0 at byte offset 67,092,416, with 24,154,112-byte original image, vbmeta at offset 24,154,112 and 704-byte vbmeta blob beginning `AVB0`.
- Working boot image has no detected AVB footer/vbmeta magic. This is an image-level difference only; actual bootloader verification state must be checked against ROM `vbmeta.img` and device state.
- Patch validator #87 passed on framework commit `8795db9604e949369c2cf3c62aa662a3c1f5ae05` (run https://github.com/synarwars/SynThink-5.10/actions/runs/49852915511). This is patch validation, not a full compile.
- Updated boot image evidence and checklist: [BOOT_IMAGE_INPUTS_2026-12-16.md](BOOT_IMAGE_INPUTS_2026-12-16.md). Do not build a test boot image or recovery ZIP until avbtool verification, actual board ID and exact DTB/panel selection are established.


## Reconciliation check — latest verified state (2026-12-16)

- Patch validation run #87 (49852915511) completed with conclusion SUCCESS on commit 8795db9604e949369c2cf3c62aa662a3c1f5ae05. All six steps passed. This is patch validation only, not a kernel compile or device boot test.
- The current build script calls .github/scripts/verify-beryllium-dtb-matrix.sh. That verifier checks DTBs that exist and reports missing variants as DEFERRED; it does not create or compile missing P0/P1/P2 DTBs. The current build path exports one compiled Beryllium DTB: MP v2.1. The five-variant board matrix remains incomplete.
- The matrix lists P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1. Missing targets must not be fabricated. Port real DTS variants and their panel/touch/memory differences from the working 4.9 tree, then compile and compare complete FDT semantics—not only root IDs.
- Latest successful full build remains run #311 (49842839718) on older commit 84a13b6ec7b7d22a6c44b5cf9c06a553202e06df. It predates validator #87 and is not a build of current HEAD. Its artifact is diagnostic, not a flashable ZIP.
- Working boot image is Linux 4.9.337-SynThink, not 5.10. Stock image has AVB footer/vbmeta metadata; working image has no detected AVB footer magic. Both command lines are identical. Validate against ROM vbmeta.img before packaging.
- Do not claim the 5.10 kernel is complete, bootable, stable-5.10.276, or root-manager compatible based on patch-validation success. Physical tests remain absent.
