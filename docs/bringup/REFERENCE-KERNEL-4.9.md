# ArrowOS 13 reference kernel (Linux 4.9) compatibility map

Updated: 2026-12-15

This document records facts extracted from the supplied ArrowOS 13 ROM ZIP. It is the reference baseline for bringing the POCO F1 (beryllium) Linux 5.10 kernel up on the ROM's Linux 4.9 userspace. It is not a claim that the 5.10 port is already complete.

## Reference boot images

| Image | Kernel banner | Appended DTBs | Notes |
|---|---|---:|---|
| `boot.img` | `4.9.337-Etude-Op.13-No.2-g7c7048d2` | 17 total, including five Beryllium variants | Primary ArrowOS boot image; official reference for the ROM kernel config. |
| `boot-4.9-gua.img` | `4.9.337-SynThink` | Five Beryllium variants | Additional working-kernel reference; useful for vendor driver and KernelSU markers. |

Both images have the same ramdisk fstab. The standard `boot.img` contains 12 additional Qualcomm reference-board DTBs as well as the five Beryllium variants. The GUA image contains only the five Beryllium variants.

The audit's first comparison parser incorrectly omitted root `model` and decoded `qcom,board-id` as text. The parser was corrected to read root properties by FDT depth and decode board/MSM IDs as numeric cells. A new audit run is pending to publish the corrected machine-readable comparison and automatically extracted embedded configs.

## Beryllium board-ID map

| Board variant | `qcom,board-id` | `qcom,msm-id` |
|---|---:|---:|
| P0 v2 | `<60 0>` | `<321 0x20000>` |
| P0 v2.1 | `<60 0>` | `<321 0x20001>` |
| P1 v2.1 | `<61 0>` | `<321 0x20001>` |
| P2 v2.1 | `<62 0>` | `<321 0x20001>` |
| MP v2.1 | `<69 0>` | `<321 0x20001>` |

The current Linux 5.10 DTS uses board ID `<69 0>` and therefore only matches MP v2.1. Do not duplicate that DTB under other board IDs: P0 v2 has real SoC/PMIC differences, including the MSM ID, GCC compatible and SPMI workaround properties.

## Embedded 4.9 kernel configurations

The two supplied boot images contain embedded IKCONFIG payloads.

| Image | Config header | Config size | SHA-256 |
|---|---|---:|---|
| `boot.img` | Linux/arm64 4.9.337 | 143,446 bytes | `8f211835f6b8bc8b6c6140e5e96f9659670fba0ace1fe53709146844b68c6e23` |
| `boot-4.9-gua.img` | Linux/arm64 4.9.230 | 139,787 bytes | `8974e8e8870cfce44b4ec971e281b6e81d6b0b76a56f05fdceab5a667c55f540b1` |

The GUA image's banner says 4.9.337-SynThink while its embedded config header says 4.9.230. Treat that config as a useful reference, but use the standard `boot.img` 4.9.337 config as the primary ROM baseline. Both images contain the KernelSU marker string, Novatek firmware-name strings, FocalTech property strings, Qualcomm camera markers and WCN3990 strings. These strings are evidence of compiled code/data, not proof that every feature works at runtime.

The standard `boot.img` config enables the following important Android/device features:

- Memory/scheduling: `CONFIG_PSI=y`, `CONFIG_MEMCG=y`, `CONFIG_CGROUPS=y`, `CONFIG_SCHED_WALT=y`, `CONFIG_SCHED_TUNE=y`, `CONFIG_CGROUP_SCHEDTUNE=y`, `CONFIG_BLK_CGROUP=y`.
- ZRAM: `CONFIG_ZRAM=y`, `CONFIG_ZRAM_WRITEBACK=y`. The GUA reference config has writeback disabled; the official ROM kernel has it enabled.
- Storage: `CONFIG_SCSI_UFSHCD=y`, `CONFIG_SCSI_UFSHCD_PLATFORM=y`, `CONFIG_SCSI_UFS_QCOM=y`, `CONFIG_SCSI_UFS_QCOM_ICE=y`, `CONFIG_DM_CRYPT=y`, `CONFIG_DM_VERITY=y`, ext4/F2FS encryption and inline-crypto support.
- GPU/display: `CONFIG_QCOM_KGSL=y`, `CONFIG_QCOM_KGSL_IOMMU=y`, `CONFIG_DRM_MSM=y`, `CONFIG_DRM_MSM_DSI_STAGING=y`, `CONFIG_DRM_PANEL=y`.
- Touch: `CONFIG_TOUCHSCREEN_NT36XXX=y`, `CONFIG_TOUCHSCREEN_FTS=y`.
- Camera/video: `CONFIG_SPECTRA_CAMERA=y`, `CONFIG_MSM_VIDC_V4L2=y`, V4L2 and camera subdevice support.
- Wi-Fi/Bluetooth: `CONFIG_QCA_CLD_WLAN=y`, `CONFIG_CNSS_UTILS=y`, `CONFIG_CNSS_GENL=y`, `CONFIG_BTFM_SLIM=y`, `CONFIG_BTFM_SLIM_WCN3990=y`.
- Audio: `CONFIG_SND_SOC_SDM845=y`, `CONFIG_SND_SOC_WCD934X=y`, `CONFIG_SND_SOC_TAS2559=y`.
- Firmware/SoC: `CONFIG_FW_LOADER=y`, Qualcomm subsystem/remote-processor support, GPI DMA and GENI serial/I2C support.
- Symbols/root: `CONFIG_KALLSYMS_ALL=y`; `CONFIG_KPROBES` is *not* set in the reference config even though the kernel image contains a KernelSU marker. Do not assume KernelSU requires KPROBES for this legacy integration.

## Current Linux 5.10 source gaps to close

The 5.10 source is a different driver architecture and must not be declared Android-compatible from a successful compile alone.

| Area | Current 5.10 source state | Required work |
|---|---|---|
| UFS / ICE | UFSHCD, Qualcomm UFS and crypto support are present in the selected defconfig; SDHCI remains for removable `sdcard1`. | Verify UFS ICE key programming, fscrypt mount and resume on-device. |
| ZRAM | Build config now enables ZRAM, ZSMALLOC, SWAP, writeback and loop backing support. | Verify fs_mgr loop backing setup and conservative writeback policy at runtime. |
| GPU | Source has DRM MSM but no `drivers/gpu/msm` KGSL implementation and no `CONFIG_QCOM_KGSL` option. | Port a 5.10-compatible KGSL driver or establish a compatible Android userspace path. Proprietary Adreno userspace commonly expects KGSL; DRM MSM alone is not proof of KGSL ABI compatibility. |
| Display | Current Beryllium DTS selects Tianma NT36672A only. | Support the ROM's four panel descriptions and correct board-specific DSI/power/reset/backlight sequence. |
| Touch | NT36xxx source exists but its current OF match/power properties do not fully match the ROM NVT node. No matching vendor FTS driver is integrated. | Port NVT property/regulator/GPIO handling and the Beryllium FTS/FT871x path; verify suspend/resume and firmware loading. |
| Scheduler | UCLAMP and generic cgroups exist; WALT and legacy schedtune are absent from the 5.10 source. | Port/validate WALT and `/dev/stune` schedtune compatibility; UCLAMP is not an automatic replacement for the ROM's schedtune ABI. |
| Block I/O | BFQ, blk-cgroup and scheduler debug options are being added to the baseline build checks to match ROM init writes. | Verify `blkio.weight`, `blkio.bfq.weight` and group-idle controls. |
| Wi-Fi | 5.10 defconfig uses ath10k/ATH10K_SNOC; the 4.9 ROM config uses QCA CLD WLAN/CNSS utilities. | Verify WCN3990 firmware/transport and nl80211 operation; port QCA CLD only if ath10k is not compatible with this ROM's firmware/userspace. |
| Bluetooth | 4.9 uses BTFM SLIM/WCN3990; 5.10 config currently uses generic QCA HCI UART/SLIM NGD paths. | Verify WCN3990 SLIM transport, firmware, suspend/resume and audio coexistence. |
| Camera | 4.9 config includes Spectra camera and MSM VIDC; 5.10 branch has a different CAMSS/V4L2 path. | Audit sensor/CCI/CSIPHY/ISP and vendor camera HAL compatibility; do not assume camera works from V4L2 symbols alone. |
| Audio | 5.10 defconfig enables SDM845, WCD934X and TAS2559 codec support. | Verify routing, DSP/ADSP, headset detection, speaker amplifier and suspend/resume. |
| Root | Both 4.9 images contain KernelSU marker strings; Magisk is ramdisk/init-side. | Integrate a pinned KernelSU revision compatible with this 5.10 tree and test both root paths. Preserve SELinux and init behavior. |

## Recommended integration order

1. Obtain a complete green 5.10 baseline build: `vmlinux`, modules inventory, all Beryllium DTBs, config checks and artifact hashes.
2. Close UFS/ICE, ext4/F2FS encryption, ZRAM writeback and first-stage mount compatibility.
3. Port KGSL and the complete DSI/panel matrix before optimizing GPU performance.
4. Port NVT and FTS touchscreen paths with correct regulators, GPIOs, IRQs, firmware and PM callbacks.
5. Port/validate WALT, schedtune, PSI/memcg and BFQ/blkio interfaces to match ArrowOS init.
6. Validate Wi-Fi/WCN3990, Bluetooth, camera/Spectra, audio/ADSP, USB, sensors and all firmware partitions.
7. Integrate KernelSU and verify Magisk ramdisk compatibility; test SELinux, AVB, OTA and recovery paths.
8. Only after those gates pass, build `Image.gz` and package a testable boot image. Physical POCO F1 boot and logcat/dmesg testing remain mandatory.

## External references

- Qualcomm KGSL driver repository: https://github.com/qualcomm-linux/kgsl
- Beryllium 4.9 reference tree (FTS/NVT and scheduler code): https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f
- Mainline SDM845/POCO reference device tree: https://github.com/nixalpha/android_device_xiaomi_mi845-mainline
- Upstream Android 13 5.10 kernel context: https://gitlab.com/alken/sdm-845-mainline-linux/-/tree/android13-5.10-2022-06_r3
