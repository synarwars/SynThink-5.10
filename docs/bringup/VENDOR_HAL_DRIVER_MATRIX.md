# ArrowOS 13 vendor HAL ↔ Linux 5.10 driver matrix

Updated: 2026-12-15
ROM audit: run #33, https://github.com/synarwars/SynThink-5.10/actions/runs/49666658601

## ROM vendor contract

The reconstructed vendor image exposes a device VINTF manifest at target-level 4. It declares these hardware services: audio 6.0, Bluetooth 1.0 and Bluetooth audio 2.1, camera provider 2.4, contexthub 1.0, gatekeeper 1.0, GNSS 2.1, graphics allocator/composer/mapper, keymaster 3.0, media OMX 1.0, memtrack 1.0, neural networks 1.3, radio and radio config, sensors 1.0, soundtrigger 2.2, tether offload, fingerprint extensions (including Goodix), display color/config/postproc, QTI power, QTI sensor calibration, QTI FM and related modem services.

The ROM has no system/vendor/odm loadable kernel module inventory in the inspected paths. The replacement kernel therefore needs to provide the required device interfaces built-in or through a separately verified 5.10 module deployment path.

## Driver matrix

| Subsystem / HAL | ROM evidence | Current 5.10 tree | Status |
|---|---|---|---|
| Audio | audio 6.0, effect 6.0; `audio.primary.sdm845.so`; WCD DSP nodes | SDM845 ASoC, WCD9335/WCD934X, WSA881X, TAS2559, QCOM DSP-related support in defconfig | Framework enabled; DSP routing/firmware and runtime still need tests |
| Bluetooth | BT HCI 1.0, BT audio 2.1; Cherokee/QCA vendor stack | HCI UART QCA, BT SDIO and QCOM interfaces enabled | Config present; firmware/transport/runtime unverified |
| Wi-Fi | Wi-Fi supplicant/hostapd HAL; ath10k firmware path | CFG80211, MAC80211, ATH10K PCI/AHB/SNOC enabled | Config present; firmware/calibration and runtime unverified |
| Display/GPU | Composer 2.3, allocator/mapper, display color/config/postproc | MSM DRM, SDM GPUCC and Tianma NT36672A panel path enabled | Partial; only one panel/board DTS selected, panel matrix unresolved |
| Touchscreen | Novatek NVT at 0x62 and FocalTech at 0x38 in every Beryllium FDT | NT36XXX chip family includes NT36672A but ROM OF/property binding differs; no FocalTech FT8719 driver | Incomplete; see INPUT_DISPLAY_PORTING.md |
| Camera | Camera provider 2.4; `camera.qcom.so`; IMX363, OV7251, S5K3T1, S5K5E8YX sensor modules; V4L2/media device nodes | No MSMB_CAMERA/camera_v2 vendor stack in this 5.10 branch; generic CAMSS is not configured and its branch Makefile does not establish SDM845 VFE480 support | Missing major feature |
| Fingerprint | FPC and Goodix HAL libraries; Goodix/fingerprint VINTF; SELinux device contexts for `/dev/vfsspi`, `/dev/goodix_fp`; ueventd also declares `/dev/qbt1000` | No FPC1020, Goodix FP or QBT1000 driver/config found in the checked-out 5.10 branch | Missing device drivers |
| Sensors / context hub | Sensors 1.0, QTI sensor calibration, context hub 1.0; `/dev/sensors`, `/dev/msm_dsps` and persist registry paths | IIO, QRTR, RPMSG GLINK/SMD and Qualcomm shared-memory frameworks present; exact sensor/SSC driver graph and expected device nodes not yet mapped | Partial / requires driver and DT audit |
| Power / battery / haptics | Health 2.1, Xiaomi power HAL, charger monitor, vibrator HAL | QCOM PON and regulator infrastructure present; no QPNP SMB5/fuel-gauge/haptics driver or matching config found in current defconfig/source search | Incomplete; charging, battery reporting and vibration need dedicated audit |
| USB / Type-C | USB HAL 1.0, accessory/host features | DWC3 gadget, configfs functions, Type-C/TCPCI/UCSI enabled | Config present; role switching/PD and USB modes unverified |
| GNSS / radio / IMS | GNSS 2.1, QTI GNSS, radio/IMS/QMI services | GNSS, QRTR, QCOM GLINK/SMD, SMEM, SSR-related platform support partially present | Must map modem/QMI/IPA/firmware interfaces and runtime |
| Keymaster / Gatekeeper / TUI | Keymaster 3.0, Gatekeeper 1.0, QTEE/TUI services | Qualcomm SCM/QSEE/secure-world driver path not yet fully verified against this ROM | Boot/security-critical audit remains open |
| Neural networks / DSP | NNAPI 1.3 QTI default/DSP/GPU services; ADSP/adsprpc | Qualcomm DSP/GLINK/SMEM infrastructure partly present | Requires ADSP firmware and secure DSP interface verification |

## ROM device nodes that expose missing-driver risk

Vendor ueventd and SELinux metadata reference these kernel-facing nodes:

- Camera: `/dev/video*`, `/dev/media*`, `/dev/v4l-subdev*`, `/dev/cvp*`, `/dev/msm_camera/*`, `/dev/gemini0`, `/dev/jpeg*`, `/dev/cam-hyp-intf*`, `/dev/mercury0`.
- Fingerprint: `/dev/vfsspi`, `/dev/goodix_fp`, `/dev/qbt1000`.
- Sensors: `/dev/sensors`, `/dev/msm_dsps`, plus sysfs sensor/proximity/light nodes.
- Audio: `/dev/wcd_dsp0_control`, `/dev/wcd-dsp-glink`.
- Touch and display: I2C nodes, input devices, DSI panel and backlight paths.

These are not optional decorations: vendor HALs and SELinux policy expect specific device nodes, permissions and sysfs paths. A kernel can compile and reach Android init while camera, fingerprint, sensors or charging silently fail if these interfaces are absent.

## Additional Beryllium 4.9 driver references

The pinned Beryllium 4.9 reference has candidate drivers corresponding to the ROM's expected nodes:
- Synaptics fingerprint SPI: `drivers/input/fingerprint/synaptics/vfsspidrv.c` and `CONFIG_FINGERPRINT_SYNAPTICS4302`.
- Goodix fingerprint: `drivers/input/fingerprint/goodix_ta/gf_spi.c` (creates `goodix_fp`).
- FPC fingerprint: `drivers/input/fingerprint/fpc_tee/fpc1020_tee.c` and/or `drivers/misc/fpr_FingerprintCard/fpc1020_platform_tee.c`.
- Qualcomm QBT1000: `drivers/soc/qcom/qbt1000.c`, `CONFIG_MSM_QBT1000`.
- Charger / fuel gauge: `drivers/power/supply/qcom/qpnp-smb5.c`, `qpnp-fg-gen3.c`, and `CONFIG_QPNP_SMB5` / `CONFIG_QPNP_FG_GEN3`.
- Haptics: `drivers/leds/leds-qpnp-haptics.c` and `CONFIG_LEDS_QPNP_HAPTICS`.

Reference commit: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f

These files are reference candidates only. Before porting, inspect the actual Beryllium DTS/PMIC variant and determine which fingerprint sensor and charger IC are physically populated. Do not enable every alternative driver simply because its HAL library is present in vendor.

## Camera port reference

The pinned Beryllium Linux 4.9 reference includes `drivers/media/platform/msm/camera_v2` with camera core, CCI, CSIPHY, CSID, ISP/VFE, CPP/post-processing, JPEG, sensor, actuator, EEPROM, OIS and flash components:
https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/media/platform/msm/camera_v2

Do not substitute generic CAMSS without proving SDM845 VFE and sensor graph compatibility.

## Next integration order

1. Finish a green core 5.10 build and physical boot path first.
2. Preserve the currently working audio, Wi-Fi, Bluetooth, USB and display paths.
3. Port touchscreen and panel variants with correct GPIO/regulator/pinctrl semantics.
4. Port camera_v2 and exact sensor modules/DT graph.
5. Port Goodix/FPC fingerprint and QBT1000 paths with SELinux device nodes.
6. Map sensor SSC/context-hub and power/charger/haptics interfaces.
7. Validate QSEE/keymaster/gatekeeper/TUI, GNSS, radio/IMS, DSP and NNAPI firmware/services.
8. Run HAL-level tests on the actual POCO F1; VINTF declaration alone does not prove a HAL is functional.

## Current truth

- The vendor VINTF and device-node inventory is extracted and reproducible.
- Audio, Bluetooth, Wi-Fi, USB and parts of display have matching 5.10 config prerequisites, but are not hardware-tested.
- Camera, fingerprint, some sensors and battery/haptics are clear integration gaps.
- No claim of full ArrowOS feature parity or bug-free boot is valid until each HAL has its kernel driver, DT/firmware path and runtime test.


## Additional source references pinned for legacy vendor ABI

- **Aozora Beryllium Linux 4.9.337:** https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/49ad7e7fe816d44bc99f6cacd21c142e79e04e66 — branch `v10`, commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`. The top-level Makefile reports 4.9.337, matching the supplied ArrowOS boot kernel. It contains legacy KGSL/Adreno A6xx, MSM camera_v2, VIDC and FocalTech FT8719 driver trees. Use it as the primary vendor ABI/hardware behavior reference, not as a direct source copy.
- **Akedore NEO Linux 5.4.302:** https://github.com/umrsrn1318/akedore-neo/tree/435c610eeec8938f69134a63e7723fdb9c8fe6ed — commit `435c610eeec8938f69134a63e7723fdb9c8fe6ed`. Use as an intermediate API backport reference between the vendor 4.9 tree and target 5.10.

This source comparison confirms the selected 5.10 tree is missing major vendor-facing stacks (KGSL, MSM VIDC and legacy camera_v2) that exist in the 4.9 Beryllium reference. DRM MSM, generic V4L2 and CAMSS config symbols are not ABI replacements. KGSL, video codec and camera ports are major required work items before claiming full ArrowOS graphics/media feature parity.


## Baseline build update — 2026-12-15

Actions build #155 (`49668538969`) passed the current kernel-core build and output-verification path: `vmlinux`, modules target, existing MP v2.1 DTB and checksums. This changes the compile status only; no HAL row below should be upgraded to runtime-working based on compilation.

Highest-risk vendor compatibility blockers remain:
1. **GPU:** Adreno 630 Android vendor graphics expects the Qualcomm KGSL/GMU path; DRM MSM is not an ABI substitute.
2. **Camera/media:** camera provider 2.4 expects MSM camera_v2 sensor/ISP/CCI interfaces; generic CAMSS is not a drop-in replacement. VIDC/codec interfaces also need audit.
3. **Touch/display:** full Novatek NVT vendor properties and EBBG FT8719 driver/panel power sequencing are missing; current NT36672A OF fix is only a binding correction.
4. **Power/charging:** identify the exact PMIC charger/fuel gauge and port matching driver/DTS/thermal limits before enabling charging claims.
5. **Scheduler/memory:** preserve PSI, memcg, LMKD and ZRAM; old `/dev/stune` writes remain incompatible until schedtune or a proven init migration is supplied.
6. **Security/root:** BakaSU Manual Hook call sites must be ported and pass its exact Kbuild checker; Magisk ramdisk and AVB installer behavior remain separate validation tasks.

Continue to mark every subsystem as source-present, config-enabled, compiled, boot-tested or HAL-tested. Do not collapse these states into a single “supported” label.
