# Validation and test records

This directory is for reproducible validation scripts and test records. Do not
mark a test as passed without its evidence.

## Required gates

### 1. Source and build

- Verify the pinned kernel and AnyKernel3 submodule commits.
- Verify Linux 5.10, `beryllium_defconfig`, and the beryllium device tree.
- Run the complete configuration and `Image.gz dtbs` build.
- Archive the generated `.config`, Image.gz, DTB, compiler versions and
  SHA256 checksums.

### 2. ext4 system baseline

For each target ROM, record:

- ROM name/version and its original kernel version.
- Whether `/system` is a physical or logical partition.
- fstab entries and first-stage mount behavior.
- ext4 feature requirements and relevant kernel config.
- Boot image header/page size, ramdisk handling, DTB/DTBO arrangement.
- Required vendor modules and their kernel ABI/symbol dependencies.
- Boot log and successful system mount evidence.

### 3. Device boot

On POCO F1 (beryllium), test with a recoverable stock boot image available.
Record boot completion, system mount, adb/logcat availability, basic storage,
display, touch, charging and thermal behavior. Keep a rollback path.

### 4. Later filesystem/partition stages

Test EROFS only after ext4 baseline. Test dynamic partitions separately,
including device-mapper targets, LP metadata and Android first-stage init.

## Status vocabulary

- `NOT TESTED`: no evidence yet.
- `BUILD PASS`: CI compiled and verified artifacts.
- `BOOT PASS`: actual device/ROM boot and required checks passed.
- `FAIL`: include the failing run/log and exact stage.


## Latest CI evidence — 2026-12-15

- Source audit #23: PASS — run `49617678215`.
- Linux 5.10 beryllium build #26: BUILD PASS — run `49617678203`.
- Commit: `26040e473efb18c7c635b990f8a4dfa6be2d9fac`.
- Artifact ID: `16917322539`; includes Image.gz, beryllium DTB, generated
  kernel.config, build log, source/submodule records and SHA256SUMS.
- Checksums in the artifact were independently verified. Generated config has
  `CONFIG_EXT4_FS=y`; EROFS remains disabled.
- Device boot and system ext4 mount: NOT TESTED. No physical boot evidence has
  been recorded yet.

The next test must name an exact POCO F1 ROM/build currently on Linux 4.9 and
record its boot image, ramdisk, fstab, first-stage init, partition layout,
DTB/DTBO and vendor module requirements before packaging a test boot image.
