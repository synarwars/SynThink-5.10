# SynThink 5.10 bring-up status — POCO F1 / beryllium

Updated: 2026-12-15 UTC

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

The build baseline therefore gates EXT4, F2FS, VFAT, block/device-mapper, dm-verity/AVB, dm-crypt/default-key, fscrypt inline crypto, inline block encryption, OverlayFS, SELinux, Binder/Ashmem, USB and Qualcomm platform dependencies. The source config also contains UFS support, but POCO F1 uses the SDHCI/eMMC path; UFS presence is not proof of device use.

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
- The kernel therefore needs `CONFIG_ZRAM=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_SWAP=y`, `CONFIG_ZRAM_WRITEBACK=y` and `CONFIG_BLK_DEV_LOOP=y`. Beryllium also needs its MMC/SDHCI/eMMC host path (`CONFIG_MMC`, `CONFIG_MMC_SDHCI`, `CONFIG_MMC_SDHCI_PLTFM`, `CONFIG_MMC_SDHCI_MSM`).
- The build script now exposes Kconfig dependency states after `olddefconfig`, requires the backing interface and prints the resolved storage/root config. CI verifies the same symbols.
- Enabling `CONFIG_ZRAM_WRITEBACK` only exposes the backing-device/writeback interface. It does not start page writeback by itself. No automatic writeback policy is enabled. On eMMC, any runtime policy must be measured and bounded to avoid flash wear and foreground I/O latency.
- Linux 5.10 ZRAM reference: https://kernel.org/doc/html/v5.10/admin-guide/blockdev/zram.html
- Android 13 fs_mgr reference: https://android.googlesource.com/platform/system/core/%2B/refs/heads/android13-qpr3-s8-release/fs_mgr/fs_mgr.cpp

### Latest observed Actions runs

- Build #81, run `49664589018`: still compiling at the last check; this run was created from an earlier configuration revision and may not include all later loop/eMMC and touch prerequisite checks.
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

The current 5.10 Novatek driver OF match table has not yet been reconciled with the ROM compatible and its regulator/reset/IRQ properties. The current generic EDT FT5x06 driver is not a safe substitute for the Beryllium vendor FocalTech protocol. Candidate Beryllium 4.9 driver reference: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/input/touchscreen/focaltech_touch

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

## Next engineering stages

1. Obtain one non-cancelled green CI run from the latest source/framework revision, including Kconfig dependency checks, `vmlinux`, modules target, DTB, ELF/FDT validation and checksums.
2. Review audit #19 for system/vendor/odm DLKM modules, vermagic, firmware and init memory/storage policy.
3. Match all five Beryllium DTB board variants and the actual device board ID; preserve variant-specific P0 behavior.
4. Port and validate FocalTech/Novatek touch support and the Tianma display path.
5. Validate eMMC/loop/ZRAM backing, EXT4/F2FS, dm-verity/AVB, dm-crypt/default-key, ICE/fscrypt inline crypto, Binder/Ashmem, SELinux, USB, audio, Wi-Fi, Bluetooth, modem, camera and sensors.
6. Integrate KernelSU and test Magisk ramdisk compatibility.
7. Only after a clean device boot, proceed with performance backports (MGLRU/LMK if still appropriate) and runtime tuning.


### Root framework compatibility notes — 2026-12-15

- Magisk support is a boot/ramdisk and Android init integration task, not a kernel `CONFIG_MAGISK` toggle. Preserve the ArrowOS v1 boot header, ramdisk contents, fstab, first-stage init and SELinux behavior; validate Magisk-patched boot image only after a known-good 5.10 kernel boot image exists.
- The current `beryllium_defconfig` does not explicitly enable `CONFIG_KPROBES`. The official KernelSU non-GKI integration guide is archived and states that upstream non-GKI integration support ended at KernelSU v1.0; its documented last supported integration version is v0.9.5 and kprobe mode requires `CONFIG_KPROBES`, `CONFIG_HAVE_KPROBES` and `CONFIG_KPROBE_EVENTS`. Therefore do not blindly integrate the latest KernelSU mainline into this non-GKI POCO F1 kernel. Choose a pinned compatible implementation only after baseline boot, then test kprobe reliability or use a reviewed manual integration. See https://github.com/tiann/KernelSU/blob/main/website/docs/guide/how-to-integrate-for-non-gki.md and https://kernelsu.org/guide/faq.html.
- KernelSU and Magisk must be tested separately and together only after init, SELinux, overlayfs and module loading are verified. Root compatibility is not proven by compiling `vmlinux`.

## Explicitly deferred

- `Image.gz` generation.
- Boot image repacking and flashable ZIP packaging.
- Performance tuning claims until real-device testing.

## Truth status

The earlier core compile and DTB generation have succeeded, but the complete current baseline has not yet passed a non-cancelled end-to-end CI run. ROM system/vendor filesystems have passed e2fsck checks, but DLKM/firmware follow-up remains pending. Touchscreen, display, radio, storage/encryption runtime, root and physical boot are not yet verified. Do not flash an unverified image.


### Encrypted userdata / inline crypto note

- ArrowOS fstab requests `fileencryption=ice` for `/data`. This kernel branch's `drivers/mmc/core/Kconfig` does not expose `CONFIG_MMC_CRYPTO`, and its `sdhci-msm.c` does not currently provide a confirmed MMC crypto-engine integration. Do not add a nonexistent symbol to CI.
- The 5.10 config does provide `CONFIG_FS_ENCRYPTION`, `CONFIG_FS_ENCRYPTION_INLINE_CRYPT`, `CONFIG_BLK_INLINE_ENCRYPTION` and `CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK`. The fallback is a candidate path for encrypted userdata compatibility, but it must be validated with the ROM's actual fscrypt policy and a real encrypted `/data` mount.
- UFS crypto symbols in the generic defconfig are not evidence of hardware crypto on POCO F1; Beryllium's primary storage path is SDHCI/eMMC. Keep the MMC host/block and loop-device checks as the hardware path gates, and leave ICE hardware acceleration as an explicit unresolved item until a matching 5.10 SDHCI integration is found or fallback mount testing succeeds.
