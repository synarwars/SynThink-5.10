# POCO F1 ROM Linux 4.9 Compatibility Plan

## Goal

Boot the SynThink Linux 5.10 kernel on POCO F1 (beryllium) ROMs whose current
kernel is Linux 4.9. The first target is a ROM whose system partition is ext4.
This document is a per-ROM validation framework, not a blanket compatibility
claim.

## Gate 0 — Kernel build — PASS (2026-12-15)

Required evidence before device integration:
- [x] Pinned Linux 5.10 source and beryllium defconfig verified.
- [x] KVM relocation backport applies cleanly.
- [x] `beryllium_defconfig` completes with `CONFIG_EXT4_FS=y`.
- [x] `Image.gz` and `sdm845-xiaomi-beryllium.dtb` are generated and hashed.
- [x] No unverified tuning, filesystem, or memory-management feature is mixed in.

## Gate 1 — Identify the target ROM

For each ROM, record:
- ROM name, version/build date, Android version and security patch.
- Current kernel release (`uname -a`) and source provenance if known.
- Boot image layout, header version, page size, base/offset/cmdline fields.
- Whether the device uses A/B slots.
- Whether system is physical or logical/dynamic.
- Exact system filesystem type and mount options from the active fstab.

Do not assume all ROMs using Linux 4.9 have the same vendor interface or boot
image layout.

## Gate 2 — ext4 system baseline

Confirm from the actual ROM image/device:
- The active fstab entry for system points to the expected block/logical device.
- Filesystem type is ext4 and required ext4 features are supported by this
  kernel configuration.
- ext4 is built in (`CONFIG_EXT4_FS=y`), not a module unavailable at first mount.
- Required block, device-mapper (if applicable), crypto and fs dependencies
  needed by that ROM are available before first-stage mount.
- First-stage init can discover and mount the system partition with this kernel.
- Vendor modules and symbols are compatible with the 5.10 kernel ABI; do not
  assume 4.9 vendor modules can be loaded unchanged.

## Gate 3 — Boot chain and device tree

Compare and validate:
- Boot image header and ramdisk preservation/repacking.
- DTB placement and format; DTBO overlay requirements.
- Kernel command line and bootconfig arguments.
- Vendor ramdisk / first-stage init expectations.
- Recovery installation path and a tested rollback to the original boot image.

Do not flash until a recoverable backup and restore path are confirmed.

## Gate 4 — First boot evidence

Capture:
- Full serial/logcat or recovery/kernel logs from boot attempt.
- `dmesg` from successful boot.
- Mount table proving system mounted as ext4.
- Android userspace startup, storage, touch, display, audio, Wi-Fi, modem,
  sensors, charging and thermal behavior.
- Suspend/resume and reboot behavior.

A build artifact is not a boot pass. A boot pass is specific to the exact ROM
version and device tested.

## Status template

| ROM / build | Current kernel | system FS | Build | Boot | Evidence |
|---|---|---|---|---|---|
| Not selected | Linux 4.9 target | ext4 target | BUILD PASS (#26) | NOT TESTED | Awaiting exact ROM/build and boot/fstab evidence |

## Later stages

Only after ext4 first-stage mount and a stable boot pass:
1. Evaluate EROFS as a separate filesystem configuration.
2. Audit logical/dynamic partition metadata and required device-mapper targets.
3. Validate each ROM independently.
4. Add optional tuning/features only after kernel interfaces and thermal safety
   are validated.


### Gate 0 CI record

- Source audit #23: `49617678215` — SUCCESS.
- Build #26: `49617678203` — SUCCESS, commit `26040e473efb18c7c635b990f8a4dfa6be2d9fac`.
- Artifact ID: `16917322539`; Image.gz and beryllium DTB checksums verified.
- Generated config confirms `CONFIG_EXT4_FS=y`; EROFS remains disabled.

Gate 0 is a build pass only. Gates 1–4 remain pending until a specific Linux
4.9 ROM is identified and tested on physical POCO F1. The target is per-ROM
compatibility, not a blanket claim for all ROMs.

## Gate 0.1 — Generated ext4 baseline config audit

The Build #26 artifact's generated kernel.config was inspected directly. The following relevant options are built in:

- ext4/journal: CONFIG_EXT4_FS=y, CONFIG_JBD2=y, CONFIG_EXT4_FS_POSIX_ACL=y, CONFIG_EXT4_FS_SECURITY=y.
- Android and block foundation: CONFIG_ANDROID=y, CONFIG_MMC=y, CONFIG_BLK_DEV_DM=y.
- Configured device-mapper/verification pieces: CONFIG_DM_BUFIO=y, CONFIG_DM_CRYPT=y, CONFIG_DM_VERITY=y, CONFIG_DM_SNAPSHOT=y.
- Filesystem encryption/verification and crypto: CONFIG_FS_ENCRYPTION=y, CONFIG_FS_VERITY=y, CONFIG_CRYPTO_AES=y, CONFIG_CRYPTO_XTS=y, CONFIG_CRYPTO_SHA256=y, CONFIG_CRYPTO_SHA512=y.
- CONFIG_EROFS_FS is not set, as intended for the ext4-first baseline.

This is a useful kernel-side baseline, but it does not prove that every possible logical-partition target, ROM fstab, LP metadata reader, vendor module, or first-stage init path is supported. In particular, CONFIG_BLK_DEV_DM=y is not a blanket dynamic-partition compatibility result.

Next required input: one exact POCO F1 ROM ZIP/build (or its extracted boot.img, dtbo.img, vendor_boot.img if present, and vendor/system contents). Create a separate profile under roms/ only after its identity is known. Until then, keep Gate 1 as NOT STARTED and do not generate a flashable installer.


## Gate 1 candidate — ArrowOS Extended Android 13 (user-supplied reference)

The user supplied the [SynThink-5.15 SourceArrow release](https://github.com/synarwars/SynThink-5.15/releases/tag/SourceArrow) as ROM material for reference. The related SynThink-5.15 project README identifies ArrowOS Extended Android 13 on POCO F1, updated 22 June 2025, and notes that its release instructions require a System-Ext recovery. GitHub lists the attached `arrowos.zip` as 34,681,579 bytes with SHA-256 `679d3f6f860628d770bc15411174af0baebaf7922aa0c9a2f3a02ce7848da77d`.

Profile: [roms/arrowos-extended-android13-2025-06-22/README.md](../roms/arrowos-extended-android13-2025-06-22/README.md).

**Important limits:** the asset manifest has not been inspected, and the release README does not prove the active `/system` filesystem, block mapping, boot header, fstab, DTBO or vendor module ABI. System-Ext recovery requirement is not the same as proof that `/system` is ext4. Keep the first kernel target system ext4, but derive its actual mount path and dependencies from the exact ROM image/device. The reference project says its current ROM environment uses Linux 4.9; confirm the installed build and `uname -a` before assigning this profile as the definitive active-ROM target. No flashable package is authorized by this reference alone.


## New candidate source ROM — Arrosos13 release

On 2026-12-15 the user supplied [SynThink-5.10 release Arrosos13](https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13) as the source ROM. GitHub metadata identifies `source-romarrow13.zip`, asset ID `886683222`, size 1,166,800,305 bytes, SHA-256 `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`. Detailed evidence is tracked in [roms/arrowos13-release-2026-12-15/README.md](../roms/arrowos13-release-2026-12-15/README.md).

The ZIP itself has not yet been opened or integrity-tested. Release metadata alone cannot establish its contents or whether it is a complete installer. Consequently Gate 1 remains incomplete: exact ROM build/kernel, boot image and ramdisk, active fstab, first-stage init, DTB/DTBO, logical/physical partition mapping, vendor modules and actual system filesystem are all pending direct inspection.

Do not mark system ext4 confirmed until image/fstab/device evidence proves it. Do not generate a ROM-specific flashable package or start optional thermal/CPU/GPU tuning based only on this release metadata. The first required outcome remains a Linux 5.10 boot on this Linux 4.9 ROM environment with system ext4 mounted, validated on the physical POCO F1.


## Arrosos13 uploaded ZIP — evidence update

The user-uploaded `arrowos.zip` passed ZIP integrity testing. The archive contains `boot.img`, `boot-4.9-gua.img`, `vbmeta.img`, and transfer lists for system, system_ext and vendor; it does not contain corresponding system/vendor data payloads or partition images. See `roms/arrowos13-release-2026-12-15/UPLOAD_AUDIT.md`.

The `boot.img` ramdisk `fstab.qcom` explicitly declares system, system_ext and vendor as ext4 with `first_stage_mount`. Both supplied boot images contain Linux 4.9.337. The DTB embedded in `boot-4.9-gua.img` identifies Beryllium P2 v2.1; the DTB in `boot.img` identifies generic SDM845 QRD. Use the device-specific Beryllium DTB as the reference and compare it to the pinned 5.10 DTS/DTB; do not blindly carry over the generic QRD DTB.

The fstab proves the declared mount configuration, not actual device partition mapping or runtime mount success. Vendor modules, firmware and ABI are not included, so this gate remains partially blocked. No flashable ROM-specific package or physical BOOT PASS is claimed.


## Arrosos13 release evidence update — 2026-12-15

The complete Arrosos13 release ZIP has now been downloaded and verified by ROM Release Audit #4 (`49628484810`): SHA-256 matches GitHub metadata and ZIP CRC passes. The two boot images were unpacked far enough to inspect their gzip CPIO ramdisks. Both `fstab.qcom` files declare `/system`, `/system_ext` and `/vendor` as ext4 with `wait,first_stage_mount`; block paths are `/dev/block/by-name/system`, `/dev/block/by-name/cust`, and `/dev/block/by-name/vendor`, respectively. Thus the declared system_ext backing path is `cust`, not a presumed logical partition.

The release also includes system/system_ext/vendor `.new.dat.br` payloads and version-4 transfer lists. A reconstruction audit is in progress. A key format correction is now applied: Android Recovery defines transfer-list header line 2 as the total number of blocks expected to be written, not the target image's block extent; target ranges determine image extent. Erase commands mark old/don't-care blocks and are not copied as new payload. The auditor now validates new/zero ranges, total write count, and decoded new-data byte count before probing filesystem metadata. See Android AOSP recovery implementation: https://android.googlesource.com/platform/bootable/recovery/+/2f6ed0524eabdad3daaa1c4ff08a4f7889696f1f/updater/blockimg.cpp.

No filesystem-image reconstruction pass is claimed yet. Actual ext4 superblocks, filesystem sizes, vendor contents/modules, active device partition geometry and first-stage runtime behavior remain pending. Keep the first boot target on the existing ext4 fstab path. Do not enable EROFS or dynamic-partition changes from this evidence alone. Physical POCO F1 boot remains NOT TESTED.


## Latest Arrosos13 evidence and boot-chain gate — 2026-12-15

The full release audit is complete: [ROM Release Audit #5](https://github.com/synarwars/SynThink-5.10/actions/runs/49630401848) passed and published the reconstructed partition/boot audit. Both boot candidates use Android boot header v1, 4096-byte pages and gzip CPIO ramdisks. Both fstab files declare ext4 first-stage mounts for system, system_ext and vendor using physical by-name paths `system`, `cust` and `vendor`.

The reconstructed static ext4 image extents are 3 GiB (system), 832 MiB (system_ext) and 1 GiB (vendor). These values do not establish the actual device partition table or free capacity. Vendor has `lib`, `lib64`, `odm_dlkm` and `vendor_dlkm` directories; a complete module/ABI inventory is still required.

Firmware audit [#3](https://github.com/synarwars/SynThink-5.10/actions/runs/49632485367) passed for both firmware ZIPs. The V12.0.3.0 and V12.0.1.0 packages both target Beryllium but differ in every shared firmware payload hash. Do not combine or flash either until the current device firmware baseline, ROM requirement and slot behavior are established.

The current Build #26 output is a successful `Image.gz` plus standalone Beryllium DTB, not a repacked Android boot image. The next gate is to compare the full release boot candidates' kernel/ramdisk/DTB placement and generated DTB compatibility, inventory vendor modules and ABI, and establish actual boot partition geometry. Only then may a reversible kernel-only test package be built.

See [BOOT_CHAIN_BRINGUP.md](BOOT_CHAIN_BRINGUP.md) for the exact next-stage acceptance criteria. The first target remains the existing ext4 boot path; no EROFS/dynamic-partition redesign or optional feature integration should delay it. Physical POCO F1 boot is still NOT TESTED.


## Boot DTB and Android vendor ABI comparison — 2026-12-15

Boot Compatibility Audit #1 ([run 49634564809](https://github.com/synarwars/SynThink-5.10/actions/runs/49634564809)) parsed both full-release boot headers and extracted the original kernel and ramdisk regions. The `boot-4.9-gua.img` kernel region contains five Beryllium FDTs. Build #26's board-id 0x45 matches the stock MP v2.1 candidate; P2/P1/P0 use different board IDs. The actual board ID of the user's POCO F1 is still unknown.

Build #26's DTB is much smaller (87,814 bytes, 808 nodes) than the stock vendor DTB (about 446 KB, 2,881 nodes). This requires semantic comparison; it is not a direct completeness percentage. More importantly, the stock vendor DTB advertises KGSL/SDE Android interfaces, while Build #26 uses Adreno DRM/DPU. The generated kernel config enables `CONFIG_DRM_MSM=y` but has no `CONFIG_QCOM_KGSL` entry. Do not assume Android vendor graphics HAL compatibility.

The boot compatibility workflow is being extended with an automated compatible-string and board-ID comparison. The next gates are the full semantic DTB diff, vendor module/ABI inventory, actual device board ID and boot partition geometry. Keep the system ext4 first-stage paths unchanged. No boot image has been repacked or flashed.


## Firmware baseline and GPU firmware inventory

The Arrosos13 vendor image identifies itself as `Xiaomi/beryllium/beryllium:10/QKQ1.190828.002/V12.0.3.0.QEJMIXM:user/release-keys` while exposing Android 13 / SDK 33 vendor properties. The separately audited POCO F1 firmware package targeting V12.0.3.0.QEJMIXM is the matching baseline; the `moded.mi.8.firmware.zip` package targets older V12.0.1.0 and is not interchangeable.

The vendor partition contains `/firmware/a630_gmu.bin`, `/firmware/a630_sqe.fw`, and `a630_zap.mdt` with `.b00`, `.b01`, `.b02` segments (plus `a630_zap.elf`). These are the GPU firmware files relevant to the KGSL/A6xx path; they are distinct from the separate bootloader/modem firmware ZIPs. All inspection was read-only.


## Arrosos13 vendor GPU/display ABI audit — 2026-12-15

ROM Release Audit [run 49645277855](https://github.com/synarwars/SynThink-5.10/actions/runs/49645277855), artifact `16928739841`, inspected vendor ELF binaries and Adreno firmware. It confirms 32-bit ARM and 64-bit AArch64 `libgsl.so`, GLES/Vulkan, hwcomposer and gralloc. Both libgsl variants export legacy sharedmem phys/virt allocation, bind, GPU command and GPUOBJ import routines; strings include sparse ioctl identifiers. This is a strong warning that the donor's six disabled sparse ioctl paths cannot be assumed unused. Static symbols/strings do not prove runtime calls, so inspect call sites and validate before deciding.

The vendor hwcomposer depends on SDM/SDE user libraries. The current baseline uses upstream DRM/MSM DPU, not the vendor SDE/MDSS ABI. A separate SDE/MDSS dependency audit is required for full display boot. Details: `docs/KGSL_VENDOR_GPU_ABI.md`.

The refreshed audit now parses raw ELF32 MDT program-header flags to identify `QCOM_MDT_RELOCATABLE` and compute the loader's page-aligned size. The resulting ROM audit run is pending; do not size or add the reserved-memory node until that evidence is available.
