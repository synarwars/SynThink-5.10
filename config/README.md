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

### Generated config detail — Build #26

The archived kernel.config also confirms the ext4 journal and common Android filesystem-encryption/verification prerequisites are built in:

- CONFIG_JBD2=y
- CONFIG_EXT4_FS_POSIX_ACL=y, CONFIG_EXT4_FS_SECURITY=y
- CONFIG_FS_ENCRYPTION=y, CONFIG_FS_VERITY=y
- CONFIG_DM_BUFIO=y, CONFIG_DM_CRYPT=y, CONFIG_DM_VERITY=y, CONFIG_DM_SNAPSHOT=y
- CONFIG_MMC=y, CONFIG_BLK_DEV_LOOP=y
- CONFIG_CRYPTO_AES=y, CONFIG_CRYPTO_XTS=y, CONFIG_CRYPTO_SHA256=y, CONFIG_CRYPTO_SHA512=y

These are only the options present in the generated config. The required device-mapper targets and crypto algorithms must still be matched against the chosen ROM's active fstab, first-stage init and partition metadata. Do not infer dynamic-partition support from the presence of device mapper alone.


## Structural completeness gate

Before changing the authoritative defconfig or resuming image generation, use [docs/KERNEL_STRUCTURE_COMPLETENESS.md](../docs/KERNEL_STRUCTURE_COMPLETENESS.md) as the subsystem acceptance matrix. The source CI now checks selected boot-critical source paths, required defconfig options and key Beryllium/SDM845 DTS declarations. This is only a static presence check; runtime probe, fstab/firmware and physical-board validation remain separate gates.

Do not enable new options merely to make the inventory green. Every config change must be traced to a concrete Arrosos13 boot or hardware dependency and validated in an isolated build.
