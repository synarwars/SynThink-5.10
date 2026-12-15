# POCO F1 Linux 5.10 boot-chain bring-up

## Objective

Produce and validate a minimal Linux 5.10 kernel booting on the user's existing POCO F1 ROM environment whose shipped kernel is Linux 4.9. The first target is the Arrosos13 ROM release, with the existing **ext4** first-stage mount arrangement unchanged.

This document separates static evidence, build evidence, packaging evidence and physical-device evidence. A CI build is not a boot test.

## Evidence already established

### Kernel build baseline

Build #26:
- Run: [49617678203](https://github.com/synarwars/SynThink-5.10/actions/runs/49617678203)
- Commit: `26040e473efb18c7c635b990f8a4dfa6be2d9fac`
- Result: SUCCESS.
- Outputs: `Image.gz` (14,359,873 bytes), Beryllium DTB (87,814 bytes), generated `kernel.config`, build log and SHA256SUMS.
- Source tree remains pinned to Linux 5.10 commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- This run produced a kernel image and device tree, not a complete Android boot image or flashable package.

### Arrosos13 boot and partition facts

ROM Release Audit #5:
- Run: [49630401848](https://github.com/synarwars/SynThink-5.10/actions/runs/49630401848)
- Result: SUCCESS; original release ZIP, boot/partition audit and summary artifacts published.
- Both `boot.img` and `boot-4.9-gua.img` have Android boot header v1, 4096-byte pages and gzip CPIO ramdisks.
- Their ramdisks declare:
  - `/dev/block/by-name/system` → `/system`, ext4, `wait,first_stage_mount`.
  - `/dev/block/by-name/cust` → `/system_ext`, ext4, `wait,first_stage_mount`.
  - `/dev/block/by-name/vendor` → `/vendor`, ext4, `wait,first_stage_mount`.
- Reconstructed static partition payloads:
  - system: 3 GiB image extent, ext4.
  - system_ext: 832 MiB image extent, ext4.
  - vendor: 1 GiB image extent, ext4.
- Vendor image includes `lib`, `lib64`, `odm_dlkm`, and `vendor_dlkm` directory roots; the current report does not yet inventory module files or prove their ABI.
- The ramdisk fstab and reconstructed ext4 superblocks do not prove the physical by-name partition sizes or runtime first-stage mount behavior.

The smaller user-uploaded evidence ZIP also contains two 4.9.337 boot images. Its `boot-4.9-gua.img` has a Beryllium P2 v2.1 DTB while its other `boot.img` contains a generic SDM845 QRD DTB. This smaller archive is not the full release ZIP; re-confirm the full release boot image DTB before selecting a packaging base.

## Firmware evidence

Dedicated firmware audit [#3](https://github.com/synarwars/SynThink-5.10/actions/runs/49632485367) passed. Both firmware ZIPs are Beryllium-targeted and their updater scripts were inspected without execution. The V12.0.3.0 and V12.0.1.0 packages contain different hashes for all shared firmware payloads; V12.0.1.0 also contains a logo image. Do not mix or flash either package until the currently installed firmware baseline and ROM requirements are known. Firmware package integrity does not establish a boot dependency.

## Next gate — boot-image compatibility audit

Before generating a flashable package, the workflow must:
1. Download the exact Arrosos13 release boot candidates and the pinned Build #26 artifact.
2. Parse the complete Android boot header, kernel/ramdisk/second offsets, page alignment, cmdline and any DTB placement.
3. Extract and hash the ROM's current kernel region and ramdisk; identify gzip/LZ4/Zstd or raw image signatures.
4. Locate and parse any embedded FDT/DTB and compare its root `compatible`/model against the generated Beryllium DTB.
5. Verify the replacement `Image.gz` fits the boot image's kernel region/partition constraints and preserve all untouched boot metadata.
6. Inventory vendor module directories and `.ko` files, `modules.load`, module dependencies, vermagic and symbol-version requirements. Do not load Linux 4.9 modules into 5.10.
7. Determine whether the boot image needs an appended DTB, separate DTB region, or bootloader-provided DTB. Do not assume the Android boot v1 header alone answers this.
8. Record boot partition size and rollback source from the actual device or reliable partition table; ROM filesystem image extents are not boot partition sizes.

No flashable ZIP should be produced until these checks pass. Any packaging experiment must retain the original boot image as a rollback artifact and must not modify system/vendor partitions.

## First-device test sequence

Only after static boot-image audit and packaging CI pass:
- Save the original boot image and verify a tested recovery/fastboot rollback path.
- Flash only the kernel/boot image to the correct boot slot/partition; do not flash firmware or system/vendor.
- Capture serial/early console if available, recovery logs and first-boot `dmesg`.
- Confirm kernel release, all CPU cores, storage, ext4 mounts for system/system_ext/vendor, Android init progression, SELinux state, display and touch.
- Verify suspend/resume and thermal sensors before any optional feature work.

Physical POCO F1 boot status remains **NOT TESTED** until the user confirms a successful boot with logs.

## Status

| Gate | Status |
|---|---|
| Pinned Linux 5.10 source and source audit | PASS |
| Baseline Image.gz + Beryllium DTB compile | PASS |
| Arrosos13 release ZIP integrity and payload reconstruction | PASS |
| ext4 declarations and reconstructed ext4 signatures | PASS |
| Firmware ZIP and installer target audit | PASS |
| Full release boot DTB/offset comparison | PENDING |
| Vendor module/ABI inventory | PENDING |
| Physical boot partition geometry | PENDING |
| Boot image repackaging and flashable test artifact | NOT STARTED |
| Physical POCO F1 boot | NOT TESTED |

## Scope discipline

Do not add EROFS, dynamic partition redesign, LMK, MGLRU, NTSYNC, LZ4 tuning, GPU driver replacement, thermal changes or overclocking to the first boot experiment. Keep the initial kernel as close as possible to the successful Build #26 baseline. The immediate success criterion is a safe boot with the ROM's existing ext4 first-stage mount path.
