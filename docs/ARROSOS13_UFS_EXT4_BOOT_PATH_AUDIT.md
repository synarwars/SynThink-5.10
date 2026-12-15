# Arrosos13 UFS 2.1 and ext4 first-stage boot-path audit

Last updated: 2026-12-15

## Objective

Preserve the Arrosos13 Linux 4.9.337 ROM's ext4 first-stage mounts while bringing up the pinned Beryllium Linux 5.10.3 kernel. Internal storage is UFS 2.1, not MMC. This audit verifies static source/config closure only; it does not claim the UFS controller probes or Android mounts successfully.

## ROM-side evidence

- The supplied `boot-4.9-gua.img` command line declares `androidboot.boot_devices=soc/1d84000.ufshc`.
- Its ramdisk `fstab.qcom` declares `/system`, `/system_ext` and `/vendor` as ext4 with `first_stage_mount`.
- This confirms the boot image's intended first-stage storage and filesystem contract. It does not prove the physical partition table, active block mapping or live filesystem.

## Pinned Linux 5.10.3 DTS evidence

Source: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`.

The shared SDM845 DTSI defines:

- `ufs_mem_hc: ufshc@1d84000`, compatible with `qcom,sdm845-ufshc`, `qcom,ufshc` and `jedec,ufs-2.0`.
- Standard controller registers at `0x01d84000` and ICE registers at `0x01d90000`.
- Two lanes per direction and a PHY reference to `ufs_mem_phy_lanes`.
- UFS PHY power domain, reset controller, Apps SMMU stream ID, and nine clock inputs including core, UniPro, reference, lane sync and ICE clocks.
- `ufs_mem_phy` uses `qcom,sdm845-qmp-ufs-phy`, with reference/ref_aux clocks and reset linkage.

The Beryllium DTS enables both `&ufs_mem_hc` and `&ufs_mem_phy`, configures controller reset GPIO 150, supplies VCC from PM8998 L20 (2.95 V, max 800 mA), and supplies PHY analog/PLL rails from L1A (0.875 V) and L26A (1.2 V). Apps SMMU is enabled.

## Kconfig dependency closure

The Build #165 generated `kernel.config` was downloaded and inspected directly. It has these required options enabled:

- `CONFIG_SCSI=y`, `CONFIG_SCSI_DMA=y`
- `CONFIG_SCSI_UFSHCD=y`, `CONFIG_SCSI_UFSHCD_PLATFORM=y`, `CONFIG_SCSI_UFS_QCOM=y`, `CONFIG_SCSI_UFS_CRYPTO=y`
- `CONFIG_PHY_QCOM_QMP=y`, `CONFIG_GENERIC_PHY=y`
- `CONFIG_RESET_CONTROLLER=y`, `CONFIG_QCOM_SCM=y`
- `CONFIG_BLK_INLINE_ENCRYPTION=y`, `CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK=y`
- `CONFIG_EXT4_FS=y`, `CONFIG_JBD2=y`, `CONFIG_DM_VERITY=y`, `CONFIG_FS_ENCRYPTION=y`

The source Kconfig relationships were checked: UFS core requires SCSI/SCSI_DMA; Qualcomm UFS glue requires the platform host and ARCH_QCOM and selects SCM/reset support; UFS crypto requires block inline encryption; Qualcomm QMP PHY requires OF/common clock and selects generic PHY.

## Status

| Gate | Status |
|---|---|
| ROM first-stage ext4 declarations | STATIC PASS |
| ROM UFS boot-device path | STATIC PASS |
| Beryllium UFS controller enabled in DTS | SOURCE PASS |
| Beryllium QMP UFS PHY enabled in DTS | SOURCE PASS |
| PMIC VCC / PHY rail declarations | SOURCE PASS |
| UFS + ICE + PHY Kconfig closure in Build #165 | CONFIG PASS |
| Actual UFS device discovery / link startup | NOT TESTED |
| ICE hardware keyslot and fscrypt runtime | NOT TESTED |
| Actual system/system_ext/vendor ext4 mounts | NOT TESTED |
| Physical Arrosos13 boot | NOT TESTED |

## Important separation

Build #165's UFS/ext4 config and DTS checks passed, but that build's generated DTB still carried the older XBL reservation at `0x85e00000 + 0x100000`. The current main build script has a separate XBL correction to `0x85d00000 + 0x200000`; the corrected output must be verified from the next successful DTB artifact, not inferred from the script.

The current kernel build also has zero loadable modules. This does not block the listed UFS drivers if they are built-in, but it does not prove that all ROM-required drivers are present.

## Next actions

1. Complete main Build #170 and inspect its actual generated DTB's XBL and all reserved-memory ranges.
2. Compare the final DTB with the exact selected Arrosos13 MP v2.1 appended FDT.
3. Verify all first-stage dependencies (UFS controller/PHY, regulators, clocks, resets, SMMU, device mapper, crypto and ext4) remain built-in.
4. On the physical POCO F1, capture UFS link startup, block-device discovery, ICE status and first-stage mount logs.
5. Only after a controlled successful boot, test fscrypt, dm-verity, suspend/resume, USB transfer and charging.

No kernel source, DTS, firmware, boot image or ROM partition was changed by this audit.
