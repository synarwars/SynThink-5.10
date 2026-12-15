# ArrowOS 13 vendor kernel ABI inventory

Status: ROM-side inventory completed; the current 5.10 source does not yet implement every vendor-facing device ABI. This document separates confirmed source support from missing downstream interfaces.

## ROM-side evidence

Source artifact: ArrowOS ROM audit run #43, artifact `ArrowOS13-beryllium-ROM-vendor-audit`.

The vendor ueventd rules expect these device interfaces:

| Subsystem | ROM device/sysfs interface | 5.10 source status |
|---|---|---|
| GPU | `/dev/kgsl`, `/dev/kgsl-3d0`, `/sys/class/kgsl/kgsl-3d0/*` | **Missing KGSL ABI**; current source has DRM_MSM only |
| Memory allocator | `/dev/ion` | ION and ION_SYSTEM_HEAP are enabled in the source defconfig; heap/allocator ABI still needs runtime validation |
| Camera | `/dev/video*`, `/dev/media*`, `/dev/v4l-subdev*`, `/dev/cvp*`, `/dev/cam-hyp-intf*`, `/dev/gemini0`, `/dev/jpeg*`, `/dev/msm_camera/*` | **Vendor camera stack not present/enabled**; generic V4L2 alone is not equivalent |
| DSP | `/dev/adsprpc-smd`, `/dev/adsprpc-smd-secure`, `/dev/sdsprpc-smd` | QCOM_FASTRPC, Q6V5 ADSP/MSS/PAS/WCSS, SMEM and SMD/RPMSG support are present; device-node ABI still needs validation |
| Modem/data | `/dev/smd*`, `/dev/ipa`, `/dev/ipaNatTable`, `/dev/rmnet_ctrl`, `/dev/dpl_ctrl`, `/dev/ipa_odl_ctl`, `/dev/ipa_adpl` | SMD/QRTR basics are present; downstream IPA/RMNET character-device ABI is not confirmed and must be audited/ported |
| Wi-Fi | `/dev/wlan`, `/dev/wcnss_wlan`, PCIe/AHB/SNOC network paths | ath10k PCI/AHB/SNOC is enabled; firmware, board data and actual bus binding need runtime validation |
| Bluetooth | SMD/SDIO/HCI interfaces and separate Bluetooth firmware mount | HCI/QCA paths need runtime validation; the ROM ZIP does not include the separate Bluetooth partition image |
| Audio | WCD DSP/GLINK, WCD934X, WSA881X, TAS2559 | SDM845 ASoC, WCD9335/934X, WSA881X and TAS2559 drivers are enabled; firmware and routing remain to be tested |
| Touchscreen | Novatek I2C 0x62 and FocalTech I2C 0x38 nodes | Minimal NT36672A binding correction is in CI; full NVT firmware/rail handling and FocalTech driver are not yet ported |
| Fingerprint | Goodix/FPC service and sysfs/device paths | Goodix/FPC device-specific kernel driver is not yet confirmed in the 5.10 defconfig/source |
| Sensors | `/dev/sensors` and sysfs proximity/light paths | Generic input/IIO frameworks exist; device-specific sensor/ALS/proximity drivers still need mapping |

## Firmware inventory

The vendor EXT4 image passed `e2fsck -fn` with exit 0. The vendor firmware audit found 17 files under `/firmware`, including:
- Adreno 630 GMU/SQE/ZAP firmware: `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.*`
- Qualcomm camera ICP firmware: `CAMERA_ICP.elf`
- IPA firmware: `ipa_fws.*`
- TAS2559 DSP firmware: `tas2559_uCDSP.bin`
- Additional calibration/program data: `bu64748gwz.prog`

The `/firmware_mnt`, `/bt_firmware` and `/dsp` directories in the vendor image are mountpoints. ArrowOS fstab mounts modem and Bluetooth firmware from separate named partitions; those partition images are not included in the supplied ROM ZIP. Preserve the device's existing modem/Bluetooth firmware partitions and verify the exact paths at runtime.

## Source configuration that is already present

- Qualcomm UFS 2.1 storage and UFS crypto, inline block encryption/fallback, fscrypt inline crypto, EXT4/F2FS/VFAT, dm-verity/crypt/default-key.
- ION system heap.
- Qualcomm FastRPC, Q6V5 ADSP/MSS/PAS/WCSS, QRTR, QRTR-SMD/TUN, QCOM_SMEM/SMP2P/SMSM/APR, QCOM_LLCC, RPMh and GENI.
- ath10k PCI/AHB/SNOC, cfg80211/mac80211.
- SDM845 ASoC, WCD9335/WCD934X, WSA881X and TAS2559.
- TUN/VETH and a broad netfilter/conntrack/iptables feature set.

These are compile-time prerequisites only. They do not prove the expected vendor device nodes, firmware loading, ioctl ABI or HAL operation.

## Major port blockers

### KGSL / Adreno 630

The vendor stack expects KGSL character and sysfs interfaces. DRM_MSM does not implement the KGSL ioctl ABI. Port a coherent Qualcomm KGSL/A6xx driver (including GMU, IOMMU, clocks, regulators, interconnect, memory, power scaling and firmware handling) or choose a compatible downstream 5.10 base. Do not fake `/dev/kgsl-3d0` and do not bind KGSL and DRM_MSM to the same hardware simultaneously.

Reference trees:
- Linux 5.4.302 KGSL: https://github.com/umrsrn1318/akedore-neo/tree/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/gpu/msm
- Beryllium Linux 4.9 KGSL: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/gpu/msm

### Camera / IPA / fingerprint

- Camera needs the matching Qualcomm downstream sensor/CSIPHY/CSID/VFE/ICP/CPP/JPEG/CVP and FastRPC integration expected by the vendor camera HAL. Do not substitute generic CAMSS without matching the exact Beryllium sensor graph and ioctl ABI.
- Modem data needs the IPA/RMNET control/data interfaces expected by vendor RIL and network services. QRTR/SMD alone is not enough to claim modem data support.
- Fingerprint needs the correct Goodix or FPC driver and device-tree node for the physical phone variant; both service references in the ROM do not prove both sensors exist on one board.

## Next order of work

1. Finish the current base kernel build and boot-critical UFS/DM/first-stage checks.
2. Port/validate KGSL A6xx and the vendor graphics ABI before attempting a normal launcher/SurfaceFlinger session.
3. Audit and port the camera/IPA/RMNET stack and verify modem/firmware partitions.
4. Port NVT/FTS and the correct fingerprint variant.
5. Validate audio, sensors, Bluetooth/Wi-Fi, thermal and charging interfaces.
6. Only after all required vendor nodes exist, perform full Android boot and HAL tests on the physical POCO F1.


## Build #155 compile evidence — 2026-12-15

The build framework completed the vmlinux, modules and current Beryllium dtbs targets successfully. The output verifier confirmed AArch64 ELF vmlinux, a valid MP v2.1 FDT and SHA-256 manifests.

The produced module inventory contains zero .ko files (modules.count=0). This means the current configuration selected built-in drivers; it is not evidence that a loadable module set is ready. For Android early boot, storage, filesystem, crypto, display and input dependencies must remain built-in unless a verified ramdisk module-loading path and dependency order are deliberately added.

The driver ABI table above remains the actual compatibility gate. In particular:
- DRM_MSM is not KGSL and does not satisfy the vendor Adreno 630 KGSL ioctl/device-node contract.
- Generic V4L2/CAMSS is not the vendor SDM845 camera_v2 stack.
- ION presence alone does not prove allocator heap ABI compatibility.
- FastRPC/SMEM/SMD presence does not prove IPA/RMNET modem data ABI.
- Audio framework symbols do not prove DSP firmware/routing.
- Config symbols do not prove the expected /dev nodes or vendor HAL operation.

No vendor HAL runtime path is marked complete by Build #155.


## Additional graphics scan — ROM audit #48 (2026-12-15)

- Audit #48 completed successfully and uploaded artifact [16940603745](https://github.com/synarwars/SynThink-5.10/actions/runs/49669703894/artifacts/16940603745).
- The audit's system_ext reconstruction found zero graphics binaries in the searched `/lib64/egl`, `/lib64/hw`, `/lib/egl` and `/lib/hw` paths. This is a scoped negative result: it does not identify the graphics implementation and does not prove a DRM-based vendor ABI.
- The KGSL requirement remains grounded in the vendor partition's ueventd/device-node contract and the audited Adreno 630 firmware inventory. The selected 5.10 source still has no KGSL subtree/config and must not be considered graphics-HAL compatible based on `CONFIG_DRM_MSM=y`.
- Build #157 passed the base compile, but it does not change this vendor ABI gap. KGSL/GMU remains a required port before validating the normal Android graphics stack.
