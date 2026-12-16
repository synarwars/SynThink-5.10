# Build #185 resolved-config gap audit

Date: 2026-12-16
Evidence: diagnostic artifact 16954165149, `kernel.config`, Build #185 log.
Pinned target: Linux 5.10.3 commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
ROM target: Arrosos13 Android 13, existing Linux 4.9.337 vendor environment.

## Confirmed enabled in the actual resolved configuration

| Area | Resolved symbols | Interpretation |
|---|---|---|
| Filesystem | `CONFIG_EXT4_FS=y`, `CONFIG_F2FS_FS=y` | Both filesystem drivers are built in. This does not prove first-stage mount succeeds. |
| Android core | `CONFIG_ANDROID=y`, `CONFIG_ANDROID_BINDER_IPC=y`, `CONFIG_ASHMEM=y` | Core Android interfaces selected. |
| Memory | `CONFIG_PSI=y`, `CONFIG_MEMCG=y`, `CONFIG_MEMCG_SWAP=y`, `CONFIG_SWAP=y`, `CONFIG_ZRAM=y`, `CONFIG_ZSMALLOC=y` | LMK/PSI and zRAM prerequisites selected; userspace policy and pressure behavior still need runtime tests. |
| Root | `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KALLSYMS_ALL=y` | BakaSU kernel-side Manual Hook is built in. Manager/root grant and Magisk are not tested. |
| CPU | `CONFIG_CPU_FREQ=y`, `CONFIG_CPU_IDLE=y`, `CONFIG_ARM_QCOM_CPUFREQ_HW=y` | CPU frequency/idle framework and Qualcomm CPUFreq HW selected. OPP, thermal limits and runtime governor behavior remain untested. |
| Generic thermal | `CONFIG_THERMAL=y`, `CONFIG_CPU_THERMAL=y`, `CONFIG_CPU_FREQ_THERMAL=y`, `CONFIG_DEVFREQ_THERMAL=y` | Generic thermal framework selected; sensor provider closure is incomplete. |
| Display baseline | `CONFIG_DRM_MSM=y`, `CONFIG_DRM_MSM_DSI=y` | Mainline DRM/MSM and DSI path selected. This is not equivalent to the ROM's legacy KGSL/SDE userspace ABI. |
| Storage/Qualcomm platform | `CONFIG_SCSI_UFSHCD=y`, `CONFIG_SCSI_UFS_QCOM=y`, `CONFIG_QCOM_SCM=y`, `CONFIG_QCOM_SMEM=y`, `CONFIG_INTERCONNECT_QCOM_SDM845=y`, `CONFIG_QCOM_RPMH=y` | Major UFS and SDM845 platform providers selected; actual ROM boot dependency graph remains to be tested. |
| USB device-side | `CONFIG_USB_DWC3=y`, `CONFIG_USB_DWC3_GADGET=y`, `CONFIG_USB_DWC3_QCOM=y`, `CONFIG_TYPEC=y`, `CONFIG_TYPEC_TCPM=y` | USB gadget and Type-C framework selected. Host/dual-role and charging are not closed. |
| Camera/media baseline | `CONFIG_MEDIA_SUPPORT=y`, `CONFIG_MEDIA_CAMERA_SUPPORT=y`, `CONFIG_VIDEO_V4L2=y` | Generic media/V4L2 framework only; not proof of Qualcomm camera ISP/ICP pipeline or vendor camera ABI. |

## Material gaps found

| Area | Actual config finding | Required next action |
|---|---|---|
| Android GPU | `CONFIG_DRM_MSM=y`; no `CONFIG_MSM_KGSL` or legacy KGSL/SDE implementation selected in this config. | BLOCKER: finish KGSL/SDE/ION vendor ABI and provider closure. Do not claim Android hardware acceleration. |
| Qualcomm thermal sensors | `CONFIG_QCOM_TSENS` is not set. | Inspect exact Beryllium DTS TSENS nodes, driver availability, calibration/fuse path and thermal zones before enabling. |
| USB host/OTG | `CONFIG_USB_DWC3_GADGET=y`; `CONFIG_USB_DWC3_HOST` and `CONFIG_USB_DWC3_DUAL_ROLE` are not set. | Compare Arrosos13 role-switch/extcon/Type-C path and actual use cases; do not assume gadget mode covers host/OTG. |
| Type-C PMIC integration | `CONFIG_TYPEC_QCOM_PMIC` is not set; other Type-C providers are selected but not proof of the Beryllium PMIC path. | Resolve PMIC Type-C controller, orientation, role switch and regulator dependencies from exact DTS/vendor source. |
| Charging/battery | `CONFIG_POWER_SUPPLY=y`, but `CONFIG_CHARGER_QCOM_SMBB` and multiple common charger/gauge drivers are unset. | Identify exact PMIC charger and battery-gauge driver in the Beryllium 4.9 donor and Arrosos13 vendor ABI; compare Kconfig, DTS and firmware. |
| FTS | `CONFIG_TOUCHSCREEN_EDT_FT5X06` is not selected; target has no established vendor FocalTech `focaltech,focal` binding. | Port only after panel/controller identity and notifier/firmware closure. |
| NVT | `CONFIG_TOUCHSCREEN_NT36XXX=y`. | Driver selected, but ROM compatible/firmware/panel and runtime probe remain unverified. |
| Camera | Generic camera/media symbols selected; no proof of Qualcomm camera pipeline/ICP/ISP vendor interface. | Trace exact sensor, CCI, CSIPHY, CSID, ISP/ICP, firmware and userspace ioctl dependencies. |
| Magisk | No boot-ramdisk result is represented by Kconfig. | Separate boot-image/ramdisk test with original boot image preserved. |

## Important interpretation

A symbol being enabled is only a configuration fact. It does not prove the corresponding DT node probes, the firmware is present, the vendor userspace ABI matches, or the hardware operates. Conversely, a missing symbol is not permission to enable a driver without checking its DTS, dependencies, board wiring and vendor contract.

## Next sequence

1. GPU/graphics ABI remains first blocker because Arrosos13 expects KGSL/SDE/legacy ION rather than assuming DRM/MSM is a drop-in replacement.
2. Close TSENS/thermal sensor and PMIC charger/Type-C providers from exact Beryllium DTS and 4.9 donor.
3. Close USB role-switch/host/gadget and charging paths.
4. Audit camera sensor-to-ISP/firmware chain.
5. Revisit FTS/NVT after actual panel/controller identification.
6. Only then prepare a controlled boot-image test plan. Keep Image.gz deferred until the static compatibility blockers have dispositions.

No kernel config or driver was changed by this audit. This report records observed gaps; it is not a claim that all gaps are fixable without source/API backports.
