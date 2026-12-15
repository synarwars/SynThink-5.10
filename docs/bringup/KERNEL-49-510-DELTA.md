# Linux 4.9 Chimera vs Linux 5.10 Beryllium config delta
Updated: 2026-12-15

Comparison sources:
- Legacy: `xMikkkaa/chimera_kernel_beryllium:main/arch/arm64/configs/beryllium_defconfig`.
- Target: `pundiramit/linux:beryllium-android-5.10/arch/arm64/configs/beryllium_defconfig`.
- Target generated config: Run #102 artifact `kernel.config` (compiled successfully; post-build gate only failed on a nonexistent `MMC_CRYPTO` option).

## Important deltas

| Feature | 4.9 Chimera defconfig | 5.10 source defconfig | Current 5.10 generated config |
|---|---|---|---|
| Novatek NT36xxx | enabled | enabled | enabled |
| FocalTech FTS vendor driver | enabled | absent | absent |
| Synaptics DSX force driver | enabled | absent | absent |
| Qualcomm Spectra camera stack | enabled | absent | absent |
| Mainline Qualcomm CAMSS | absent | absent | absent |
| MSM DRM | enabled | enabled | enabled |
| Tianma NT36672A DRM panel | absent (legacy MDSS panel path) | enabled | enabled |
| Qualcomm UFS ICE integration | legacy `SCSI_UFS_QCOM_ICE` | newer UFS crypto API | `SCSI_UFS_CRYPTO` enabled |
| Block inline crypto | legacy vendor path | enabled | enabled |
| FS encryption inline crypto | legacy vendor path | enabled | enabled |
| ZRAM / ZSMALLOC / SWAP | enabled | absent in base defconfig | enabled by build script |
| ZRAM writeback | disabled in 4.9 reference | absent in base defconfig | enabled by build script for ROM 512 MiB backing request |
| PSI / memcg | enabled | enabled | enabled |

## Interpretation

- The 5.10 target already has the right modern SDM845 UFS/ICE architecture and generated config for encrypted userdata; do not copy the old `SCSI_UFS_QCOM_ICE` symbol into 5.10.
- ZRAM, ZSMALLOC, SWAP and ZRAM_WRITEBACK are explicitly enabled by the build script to satisfy the Android 13 fstab contract. The 5.10 source defconfig alone is not the final configuration.
- The biggest user-visible gaps compared with the working 4.9 device kernel are the vendor FocalTech driver, Synaptics DSX support (if used by this panel/revision), and Qualcomm Spectra camera stack.
- The existing 5.10 in-tree Novatek driver does not match the ROM's exact `novatek,NVT-ts` compatible and custom supply/GPIO property schema. A matching driver port is still required.
- The current 5.10 DRM panel driver is a modernized path, but the legacy ROM DTBs include both Tianma RM69299 command-mode and NT36672A video-mode descriptions. Confirm the physical panel before declaring display support complete.

## Priority

1. Keep the verified 5.10 base config and build gate stable.
2. Port FocalTech with the ROM's exact GPIO, supply, firmware and PM contract.
3. Reconcile Novatek NT36672 E10 driver and firmware.
4. Decide the correct display panel using board/panel ID and legacy reset/timing data.
5. Port Qualcomm Spectra camera stack and its sensor/CCI/CSIPHY/CSID/VFE/EEPROM/actuator/flash dependencies if the existing ArrowOS camera HAL requires it.
6. Add Synaptics DSX only if the ROM's active touchscreen/panel path actually uses it.
