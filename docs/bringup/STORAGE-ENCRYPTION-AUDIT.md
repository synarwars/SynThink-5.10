# POCO F1 storage and encryption compatibility audit
Updated: 2026-12-15

## ArrowOS ROM requirements

The extracted ArrowOS 13 ramdisk fstab defines:
- `/system`, `/system_ext`, `/vendor`: EXT4 first-stage mounts.
- `/data`: EXT4 or F2FS with `fileencryption=ice` and quota.
- `/cache`: EXT4 or F2FS.
- `/vendor/dsp` and `/mnt/vendor/persist`: EXT4.
- `/vendor/firmware_mnt` and `/vendor/bt_firmware`: VFAT.
- ZRAM: 3 GiB, 8 compression streams, 512 MiB backing-device size (see `ZRAM-WRITEBACK-AUDIT.md`).

## Linux 5.10 device-tree support

The source tree's `sdm845.dtsi` defines `ufs_mem_hc` as:
- `compatible = "qcom,sdm845-ufshc", "qcom,ufshc", "jedec,ufs-2.0"`
- two register ranges named `std` and `ice` (embedded ICE register region)
- `ice_core_clk` plus UFS core/interface clocks
- UFS PHY and power-domain/reset relationships.

The Beryllium DTS enables `&ufs_mem_hc` and `&ufs_mem_phy`, provides reset GPIO 150, VCC and PHY/PLL supplies. This matches the SDM845 embedded-ICE model; do not add a standalone SM8150/SM8250 ICE node to Beryllium.

## Required config symbols

The Beryllium defconfig currently contains:
- `CONFIG_SCSI_UFSHCD=y`
- `CONFIG_SCSI_UFS_QCOM=y`
- `CONFIG_SCSI_UFS_CRYPTO=y`
- `CONFIG_BLK_INLINE_ENCRYPTION=y`
- `CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK=y`
- `CONFIG_FS_ENCRYPTION=y`
- `CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y`
- `CONFIG_DM_CRYPT=y`
- `CONFIG_DM_DEFAULT_KEY=y`
- `CONFIG_DM_VERITY=y`
- `CONFIG_DM_VERITY_AVB=y`

The build script and workflow were extended to require `SCSI_UFS_CRYPTO` and `BLK_INLINE_ENCRYPTION_FALLBACK` in addition to the existing UFS, block-crypto, filesystem encryption, dm-crypt and AVB checks.

## Remaining verification

Config and DTS presence are necessary but not sufficient. Runtime boot must verify:
1. UFS host controller and PHY probe without deferred-probe loops or link startup errors.
2. ICE registers/clocks are available and UFS inline crypto is reported by the block queue.
3. fscrypt on /data succeeds for both supported filesystem choices; verify Android's metadata/data encryption and key restore.
4. EXT4 first-stage mounts, vendor/system mounts, dm-verity/AVB and recovery path remain functional.
5. ZRAM backing loop device is created by Android 13 fs_mgr and the kernel accepts it via `/sys/block/zram0/backing_dev`.

No physical-device storage/encryption test has been completed yet.
