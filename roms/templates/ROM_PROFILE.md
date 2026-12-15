# POCO F1 ROM profile — Linux 4.9 to SynThink 5.10

## Identity

- ROM name:
- ROM version/build ID:
- Android version:
- Build date/security patch:
- Device codename: beryllium
- Original kernel release (`uname -a`):
- Original kernel source/revision:
- Profile status: UNKNOWN

## Source images and integrity

- ROM download/source:
- Boot image path/name:
- Boot image SHA-256:
- Vendor_boot image (if present):
- DTBO image:
- Recovery image:
- Extraction tool/version:
- Extracted image hashes and notes:

## Boot image and ramdisk

- Boot header version:
- Page size:
- Kernel/ramdisk/second offsets:
- Kernel cmdline:
- Bootconfig:
- Compression format:
- Ramdisk format and contents:
- First-stage init binary:
- Required init rc files:
- Vendor ramdisk layout:
- Repack method and validation:

## Partition and filesystem layout

- A/B or A-only:
- Physical or logical system:
- LP metadata source (if logical):
- Active fstab path(s):
- System block-device mapping:
- System filesystem: ext4 / other / unknown
- System mount options:
- Required ext4 features:
- Other early mounts (vendor, product, odm, metadata):
- Device-mapper targets required before first-stage mount:
- Crypto/verity requirements:
- Evidence/log references:

## Kernel configuration dependencies

- `CONFIG_EXT4_FS=y`:
- Required block drivers:
- Required device-mapper targets:
- Required crypto algorithms:
- Required Qualcomm/SoC drivers:
- Required built-in vs module distinction:
- Missing config options and rationale:

## Vendor module / ABI compatibility

- Vendor module directory:
- Module list:
- `vermagic`:
- Required exported symbols:
- Symbol-versioning expectations:
- Modules that must be rebuilt for Linux 5.10:
- Modules confirmed unnecessary:
- Unknowns:

## Device tree and boot arguments

- DTB source/location:
- DTBO overlays:
- Board/revision identifiers:
- Reserved-memory requirements:
- Kernel cmdline comparison:
- Bootconfig comparison:
- Verified device-tree compatibility:

## Packaging and rollback

- AnyKernel3 strategy:
- Boot image header preservation:
- Ramdisk preservation:
- DTB/DTBO handling:
- Backup command/location:
- Restore command:
- Recovery path tested:
- Do not flash until rollback is verified.

## Device test record

- Test device:
- Test date:
- Kernel image SHA-256:
- Boot result:
- Serial/dmesg/logcat references:
- Android userspace reached:
- System mounted as ext4 (mount output):
- Storage:
- Display/touch:
- Audio:
- Wi-Fi/modem:
- Sensors:
- Charging/thermal:
- Suspend/resume:
- Reboot:
- Rollback result:

## Decision

- Static audit: UNKNOWN
- Ready for device test: NO
- Physical boot: NOT TESTED
- Known blockers:
- Next evidence required:
