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
