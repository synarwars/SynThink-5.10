# Linux 4.9.337 vendor source reference and 5.10 port matrix — 2026-12-16

## Exact 4.9.337 reference

Reference repository: `LineageOS/android_kernel_xiaomi_sdm845`

Reference branch: `lineage-22.2`

Inspected commit: `b6fde6a2f450b5bac9a3db05b3cae3aa835be608` (2026-12-14)

The reference `Makefile` identifies Linux `4.9.337`. This is a concrete Beryllium/SDM845 vendor-kernel reference for the user's stated ROM baseline. It is a reference only; it is not a source replacement for the Linux 5.10 target. Verify against the exact ArrowOS vendor image/DTB and its kernel commit before treating it as the exact ROM ABI.

## Device tree board matrix in the 4.9.337 source

The reference tree carries separate board DTS files and distinct SoC/pinctrl/board includes:

| Board | DTS | board-id | SoC include | Board/pinctrl includes |
|---|---|---:|---|---|
| MP v2.1 | `beryllium-mp-v2.1.dts` | `(69,0)` | `sdm845-v2.1.dtsi` | `beryllium-mp-pinctrl.dtsi`, `beryllium-mp.dtsi` |
| P0 v2 | `beryllium-p0-v2.dts` | `(60,0)` | `sdm845-v2.dtsi` | `beryllium-p0-pinctrl.dtsi`, `beryllium-p0.dtsi` |
| P0 v2.1 | `beryllium-p0-v2.1.dts` | `(60,0)` | `sdm845-v2.1.dtsi` | `beryllium-p0-pinctrl.dtsi`, `beryllium-p0.dtsi` |
| P1 v2.1 | `beryllium-p1-v2.1.dts` | `(61,0)` | `sdm845-v2.1.dtsi` | `beryllium-p1-pinctrl.dtsi`, `beryllium-p1.dtsi` |
| P2 v2.1 | `beryllium-p2-v2.1.dts` | `(62,0)` | `sdm845-v2.1.dtsi` | `beryllium-p2-pinctrl.dtsi`, `beryllium-p2.dtsi` |

All five also include `sdm845-sde-display.dtsi` and `beryllium-audio-overlay.dtsi`. These are not interchangeable DTB wrappers: SoC revision, board pinctrl, regulators, peripherals and memory reservations must be ported and compared semantically. The current Linux 5.10 pipeline builds only MP v2.1.

## Vendor subsystem source map

| Subsystem | 4.9.337 reference | Current pinned 5.10 tree | Port status |
|---|---|---|---|
| Adreno 630 GPU | `drivers/gpu/msm/` (`CONFIG_QCOM_KGSL`, Adreno A6xx/GMU, KGSL ioctl) | No `drivers/gpu/msm`; has DRM MSM | **Missing vendor KGSL port**; DRM MSM is not ABI equivalent |
| Camera | `drivers/media/platform/msm/camera_v2/` (`MSMB_CAMERA`, VFE/CSID/CSIPHY/CCI/sensors/actuator/EEPROM/OIS/flash) | No `camera_v2`; has upstream CAMSS/Venus | **Missing vendor camera_v2 port** |
| Charging/fuel gauge | `drivers/power/supply/qcom/qpnp-smb2.c`, `qpnp-fg-gen3.c`, `qpnp-qnovo.c`, `smb-lib.c`, `pmic-voter.c` | No matching `drivers/power/supply/qcom/` tree | **Missing SMB2/FG/QNovo port** |
| Thermal/battery protection | `drivers/thermal/qcom/adc-tm5.c`, `bcl_pmic5.c`, `msm_lmh_dcvs.c`, QTI cooling/limits | Has upstream TSENS and PMIC temp alarm after Build #307 | **Partial**; PMIC ADC/temp sensor now built, vendor ADC-TM/BCL/LMH stack missing |
| USB/PD/data | `drivers/usb/dwc3/dwc3-msm.c`, `dbm.c`, plus vendor gadget `f_mtp.c`, `f_ptp.c`, `f_diag.c`, `f_gsi.c`, `f_qc_rndis.c`, IPA data path | Has generic DWC3 and Qualcomm DWC3 glue; gadget function tree lacks `f_mtp.c` | **Partial**; no vendor DBM/IPA or native MTP implementation |
| Touch | `drivers/input/touchscreen/nt36xxx/` and Xiaomi `drivers/input/touchscreen/focaltech_touch/` | Generic NVT NT36XXX and EDT FT5x06, with compile-only match/gesture patches | **Partial**; vendor NVT property/power contract and Xiaomi FT8719 protocol not ported |
| Display | `arch/arm64/boot/dts/qcom/beryllium-*-*.dts`, SDE display and panel command sequences | DRM MSM path with a single selected panel overlay | **Partial**; translate SDE/panel sequences to the target DRM API, do not copy vendor nodes verbatim |

## Build #307 additions do not close the vendor stack

Build #307 passed with `CONFIG_QCOM_SPMI_ADC5=y`, `CONFIG_QCOM_SPMI_TEMP_ALARM=y`, and `CONFIG_USB_DWC3_QCOM=y`, and compiled 707 built-in objects. These are useful upstream foundations. They do not replace `qpnp-smb2`, `qpnp-fg-gen3`, `dwc3-msm`/DBM, KGSL, camera_v2 or vendor gadget functions from the 4.9.337 tree.

## Recommended port order

1. **Lock the actual ROM baseline:** record `uname -a`, exact 4.9.337 git commit, boot image header/ramdisk, DTB/DTBO list and all five board variants from the installed ROM. Compare to this LineageOS reference; do not assume branch identity from version string alone.
2. **DTB/reserved memory:** port the five board-specific include graphs and compare flattened node/property/regulator/interrupt/reserved-memory maps against ROM golden DTBs.
3. **Power/thermal/USB dependency graph:** port or adapt PMIC voter, SPMI PMIC MFD, ADC-TM, SMB2, fuel gauge, QNovo, USB-PD/type-C, DWC3 MSM/DBM and IPA/data dependencies as one tested stack. Do not enable isolated driver objects without their suppliers/consumers.
4. **GPU:** port KGSL/Adreno A6xx + GMU + IOMMU/SMMU + firmware + devfreq/cooling and preserve the Android vendor ioctl/HAL contract. Audit kernel API changes between 4.9 and 5.10 file-by-file.
5. **Camera:** port camera_v2 and sensor-specific drivers with VFE/CSID/CSIPHY/CCI/EEPROM/actuator/OIS/flash, firmware and power/clock/interconnect dependencies; verify camera provider/HAL ABI.
6. **Touch/display:** port vendor NVT and Xiaomi FocalTech FT8719 protocols separately; validate firmware, GPIO, regulator, panel selection, IRQ wake and PM. Keep DT2S policy in Android unless a kernel contract is explicitly defined.
7. **Validation:** compile each subsystem with warnings reviewed; compare symbol exports and ioctl/sysfs/DT bindings; boot and test each board/panel combination before marking it supported.

## Safety and release status

Do not copy Linux 4.9 `.ko` files into 5.10 or assume module ABI compatibility. The 4.9.337 source is a porting reference; drivers must be rebuilt against 5.10 and their vendor-facing interfaces preserved. No physical boot or complete hardware test has been completed. `Image.gz` remains deferred.

Source references:

- https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/lineage-22.2
- https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/b6fde6a2f450b5bac9a3db05b3cae3aa835be608/arch/arm64/boot/dts/qcom/beryllium-mp-v2.1.dts
- https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/b6fde6a2f450b5bac9a3db05b3cae3aa835be608/drivers/gpu/msm/Kconfig
- https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/b6fde6a2f450b5bac9a3db05b3cae3aa835be608/drivers/media/platform/msm/camera_v2/Kconfig
- https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/b6fde6a2f450b5bac9a3db05b3cae3aa835be608/drivers/power/supply/qcom/Kconfig

## Scheduler, memory reclaim and stutter

The exact 4.9.337 vendor reference includes `kernel/sched/walt.c`, `kernel/sched/walt.h`, `kernel/sched/tune.c`, and `kernel/sched/tune.h`. The pinned Linux 5.10 target does not contain these WALT/schedtune files. It instead has PSI, memcg/cgroups, UCLAMP task/group, CPUFreq HW and ZRAM/BFQ config gates.

Therefore the current 5.10 build preserves modern upstream pressure/reclaim and utilization controls but does not preserve the ROM's WALT/schedtune policy interface. Android 13's performance/power HAL may expect `/dev/stune` or WALT-specific scheduler interfaces; this must be checked against the exact ROM init/perf configuration. Do not promise stutter reduction or simply copy WALT 4.9 into 5.10: scheduler internals changed substantially. Port WALT/tune as a coherent, source-reviewed scheduler series, or prove that the ROM's cgroup/uclamp path fully replaces it, then benchmark frame-time tails, app launch, app switching, reclaim latency, thermal throttling and idle drain.

The target tree also does not expose an MGLRU implementation at this 5.10 source revision. Do not turn on a guessed Kconfig symbol; MGLRU backport requires the full mm/reclaim series and workload validation.

## Linux 5.10 stable/security baseline

The pinned Beryllium 5.10 source commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903` reports `VERSION=5`, `PATCHLEVEL=10`, `SUBLEVEL=3` (Linux 5.10.3). Its commit metadata dates to 2020-11-24. This is an old 5.10 baseline and must not be presented as current 5.10 LTS.

At this audit date, the upstream Greg Kroah-Hartman `linux-5.10.y` branch is at commit `07cb8213d114e4f92a680fdc0c8466a7f4cb23e7`, whose Makefile reports Linux 5.10.276 (2026-12-01). The 5.10.3-to-5.10.276 stable delta is a separate security/stability porting project.

Do not blindly change the pinned source ref or cherry-pick a giant range into the device branch. First determine the exact common ancestor and merge/conflict set, preserve downstream Qualcomm/Android patches, then build and validate the complete DTB/driver matrix. The current Build #301–#307 successes prove only the old 5.10.3-based source tree. A future release candidate should either be rebased onto an audited current 5.10.y baseline or explicitly carry a documented, justified stable-backport series.

Reference stable branch: https://github.com/gregkh/linux/tree/linux-5.10.y
Reference stable commit: https://github.com/gregkh/linux/commit/07cb8213d114e4f92a680fdc0c8466a7f4cb23e7
