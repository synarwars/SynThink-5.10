# Kernel configuration

The authoritative baseline configuration is the pinned kernel submodule's
`arch/arm64/configs/beryllium_defconfig`. Do not keep an unlabelled duplicate
copy here that can silently drift from the source.

## First baseline: system ext4

- Confirm `CONFIG_EXT4_FS=y` in the generated `kernel/out/.config`.
- Keep the initial target focused on ext4 system-partition boot.
- Do not enable EROFS or additional dynamic-partition targets in the same
  change used to repair the first baseline build.
- Preserve required Android/Qualcomm platform options from the pinned
  beryllium defconfig.

## Change procedure

1. Record the original option and its source in the pinned defconfig.
2. Make one logically isolated config change.
3. Regenerate the config with `beryllium_defconfig`.
4. Verify the resulting `.config` values in CI.
5. Build and archive the exact config alongside Image.gz and DTB.
6. Record the commit, build run, and test ROM/device result.

EROFS and dynamic-partition options belong to later, separate stages. A
`CONFIG_BLK_DEV_DM=y` setting alone does not establish dynamic-partition
compatibility.


## Verified baseline build — 2026-12-15

Build #26 (GitHub Actions run `49617678203`) generated and archived the
configuration. Verified values:

- `CONFIG_EXT4_FS=y`
- `CONFIG_EXT4_FS_SECURITY=y`
- `CONFIG_ANDROID=y`
- `CONFIG_KVM=y`
- `CONFIG_BLK_DEV_DM=y`, `CONFIG_DM_CRYPT=y`, `CONFIG_DM_VERITY=y`
- `CONFIG_EROFS_FS` is not set

This is compile-time configuration evidence only. It does not establish that
a particular ROM's first-stage init, fstab, logical partition layout or vendor
modules are compatible. Keep system ext4 as the first device-boot target.
