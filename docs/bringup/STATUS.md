# SynThink 5.10 bring-up status — beryllium

Updated: 2026-12-15

## Objective

Build a Linux 5.10 kernel for POCO F1 (Qualcomm SDM845 / beryllium) intended to boot with the Android 13 ArrowOS ROM environment whose existing kernel baseline is Linux 4.9. The exact ROM image and vendor contents must be audited before asserting compatibility.

## Kernel source and device

- Kernel source: https://github.com/pundiramit/linux
- Source ref: `beryllium-android-5.10`
- Last observed source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Defconfig: `arch/arm64/configs/beryllium_defconfig`
- Device tree: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`
- The source defconfig includes Qualcomm, Android, MSM DRM, SDM845 GPU clock, EXT4, EXT4 security, F2FS, device mapper, dm-verity, dm-crypt, filesystem encryption, filesystem verity, SELinux, Binder, Ashmem, ION, USB gadget/configfs, Type-C, sound, Bluetooth and Qualcomm IPC options.
- The device tree identifies Xiaomi Pocophone F1 / beryllium.

## ArrowOS 13 ROM audit — first pass successful

Release: https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13

Asset: `source-romarrow13.zip`
- Size: 1,166,800,305 bytes
- SHA-256: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`
- ZIP integrity check: passed
- Audit run: https://github.com/synarwars/SynThink-5.10/actions/runs/49656927482
- Artifact: `ArrowOS13-beryllium-ROM-audit`

Extracted boot facts:
- `boot.img` magic: ANDROID!
- Android boot header version: 1
- Page size: 4096 bytes
- Embedded kernel version: `4.9.337-Etude-Op.13-No.2-g7c7048d2`
- Kernel and ramdisk are gzip compressed.
- Ramdisk contains `fstab.qcom`.
- `vbmeta.img` is present and starts with `AVB0`.
- No top-level `dtbo.img`, `vendor_boot.img` or `payload.bin` found in the archive's nine entries.
- The compressed kernel has 17 appended FDT/DTB blobs; five contain Beryllium board markers with labels including P2 v2.1, P1 v2.1, MP v2.1, P0 v2 and P0 v2.1. The second-pass audit script now extracts each appended DTB with offset, size and hash.

Ramdisk fstab findings:
- `/system`, `/system_ext`, `/vendor`: EXT4, first-stage mounts.
- `/data`: EXT4 or F2FS, `fileencryption=ice`, quota.
- `/cache`: EXT4 or F2FS.
- `/mnt/vendor/persist` and `/vendor/dsp`: EXT4.
- `/vendor/firmware_mnt` and `/vendor/bt_firmware`: VFAT.
- ZRAM: configured with 3 GiB size and 512 MiB backing device in the ROM fstab.

These are ROM baseline facts, not proof that the new kernel supports every path. The Linux 5.10 build must preserve the matching filesystems, block/crypto/ICE paths, Qualcomm storage, DTB variants, firmware and vendor driver support. The vendor partition's actual module contents still need separate inspection.

## Build failure diagnosis and remediation

### Run #31

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49656162543

Toolchain install and source checkout passed. Build failed at `HOSTCC scripts/basic/fixdep` with segmentation fault / exit 139.

### Run after host compiler override

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49656910469

The native GCC smoke test and source checkout passed, but Kbuild passed the Clang-only option `--rtlib=compiler-rt` to GCC. Exact failure:
`gcc: error: unrecognized command-line option '--rtlib=compiler-rt'`.

Root cause confirmed directly in the Linux 5.10 source Makefile:
- If `LLVM` is non-empty, Kbuild adds `-fuse-ld=lld --rtlib=compiler-rt` to `KBUILD_HOSTLDFLAGS`.
- Overriding `HOSTCC=gcc` alone is insufficient because those host linker flags remain active.

### Latest correction committed

- Remove `LLVM=1` entirely.
- Set target tools individually: `CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump READELF=llvm-readelf STRIP=llvm-strip LLVM_IAS=1`.
- Set host tools explicitly: `HOSTCC=gcc HOSTCXX=g++ HOSTLD=ld HOSTAR=ar`.
- Keep AArch64 and ARM32 cross prefixes explicit.
- Validate the complete target LLVM tool set before invoking Kbuild.
- Keep `V=1` enabled to expose exact compiler commands if another failure occurs.

This fix is committed but still requires a fresh Actions result. No successful vmlinux/modules/DTB build is claimed yet.

## Current staged gates

1. Build infrastructure: confirm native GCC smoke test, target Clang/LLD, explicit LLVM tools and no Clang-only host flags.
2. Kernel structure: compile `vmlinux`, modules and all DTBs; verify config and outputs.
3. DTB compatibility: compare all five ArrowOS Beryllium board variants against Linux 5.10 board IDs, regulators, panel, touch, storage and peripheral nodes.
4. ROM/vendor audit: inspect vendor modules, firmware, fstab, encryption/ICE, AVB descriptors and system/vendor partition details.
5. Boot packaging: determine boot header, ramdisk preservation, appended DTB handling, boot partition path, recovery and AVB behavior.
6. Device test: boot with a recoverable backup and validate storage/mount, encryption, display, touch, radio, Wi-Fi, Bluetooth, audio, USB and sensors.

## Explicitly deferred

- `Image.gz` generation and flashable ZIP packaging.
- Optional feature ports until the base kernel structure and boot path are verified.

## Truth status

The ROM audit's first pass is successful. The kernel build is still failing at the host-tool setup stage, and no physical-device boot has been tested. Do not flash an unverified image.
