# Build #306 verification and next hardware stage — 2026-12-16

## Build #306 result

Full Build #306 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/49829756120

- Framework commit: `7784ca57b85796b834de30438dd809720c36adef`.
- Exact kernel source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3 device tree branch).
- All 12 workflow steps passed: pinned toolchain, source checkout, config/build, `vmlinux`, modules target, DTB, config/output/checksum verification and artifact upload.
- Diagnostic artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49829756120/artifacts/17014289313
- Kbuild built-in inventory: 704 entries. Both `drivers/input/touchscreen/nt36xxx` and `drivers/input/touchscreen/edt-ft5x06` are present.
- Loadable module count remains zero; this is not a driver-completeness claim.
- The targeted CI DTC gate passed. The previous Beryllium DSI `panel@0:reg` `reg_format` / `avoid_default_addr_size` warning was not emitted in this build. This closes that specific DTC warning for this pinned source/config/build path; it does not certify all panel variants or hardware operation.

Builds #302–#305 also passed. Patch validations #81–#83 passed.

## Compiler warning backlog

Build #306 still emitted compiler warnings, including:

- `nt36xxx.c`: `finger_cnt` set but unused.
- `of_touchscreen.c`: bitwise OR used with boolean operands.
- several pre-existing unused variables in SPMI, IPv6, USB gadget, I2C GENI, power-supply, TPM, MPI and ashmem code.
- Neutron Clang 24 `-Wdefault-const-init-*-unsafe` diagnostics in older Linux 5.10 networking/media code.

These are not hidden or globally suppressed. They are not all equivalent in risk; each should be reviewed against upstream/vendor intent before modifying. The DSI DTC warning is separate and is absent in Build #306.

## Next source/config stage: PM8998 thermal telemetry and USB controller glue

Inspection of the exact pinned source established:

- `pm8998.dtsi` defines an active `qcom,spmi-temp-alarm` node at `temp-alarm@2400`, connected to ADC channel `ADC5_DIE_TEMP`.
- The same DTSI defines `qcom,spmi-adc-rev2` at `adc@3100`.
- The Beryllium DTS enables `&usb_1` and its `&usb_1_dwc3` child. The SDM845 node uses `qcom,sdm845-dwc3` / `qcom,dwc3`.
- The source tree contains `QCOM_SPMI_TEMP_ALARM`, `QCOM_SPMI_ADC5` and `USB_DWC3_QCOM` Kconfig symbols and their driver Makefile entries.

Framework commit `0ae348901b17ee1e6c58100d88f91bdb19c20eed` enables those three drivers in the resolved kernel config and adds them to the built-in inventory check. Workflow commit `7ff23d9fc5e76e96ae752677ef555bc9c72e3272` adds explicit config and inventory gates. Build #307 and #308 are the validation runs:

- Build #307: https://github.com/synarwars/SynThink-5.10/actions/runs/49833492829
- Build #308: https://github.com/synarwars/SynThink-5.10/actions/runs/49833537555
- Patch validation #84: https://github.com/synarwars/SynThink-5.10/actions/runs/49833492777

Do not mark these new options verified until one full build passes and the `modules.builtin` inventory contains the expected PM8998 ADC, PMIC thermal alarm and Qualcomm DWC3 glue objects.

## Source-tree capability gaps found during inventory

- **GPU:** pinned source does not contain the legacy `drivers/gpu/msm` KGSL tree. `CONFIG_DRM_MSM` is not a substitute for the ArrowOS Adreno 630 KGSL/GMU/ION vendor ioctl and HAL ABI. This is a blocking source-port task, not a Kconfig toggle.
- **Camera:** pinned tree contains upstream Qualcomm `camss` and `venus`, but not the legacy SDM845 `camera_v2` VFE/CSID/CSIPHY/CCI sensor/actuator/EEPROM/OIS stack expected by many vendor camera HALs. Presence of `venus` does not establish camera HAL compatibility.
- **USB:** the tree has configfs, FunctionFS, ACM, RNDIS, NCM, mass-storage and accessory functions. The `drivers/usb/gadget/function` directory has no `f_mtp.c`; do not claim native MTP function support from this tree. ADB may be provided through FunctionFS/userspace, but needs ROM configfs and runtime validation. USB-PD/charging role switching and PMI8998 charger ABI remain separate.
- **Charging:** generic power-supply and SPMI infrastructure is not proof that the ROM's SMB2/QPNP charger, battery/fuel-gauge, USB-PD PHY and thermal throttling interfaces are ported.
- **Touch:** NVT/EDT drivers are compiled built-in and DT2W source paths are present, but actual panel wiring, firmware/config, gesture IRQ wake, suspend/resume and DT2S behavior need device-specific validation. FT5452/FT8719 match additions do not prove every FocalTech protocol variant.

## LZ4 v1.11.1 decision

Upstream LZ4 tag `v1.11.1` resolves to commit `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`. Its release notes include a fix to userspace `LZ4_resetStreamHC()` behavior after v1.11.0, plus library/CLI/API and architecture-specific performance changes.

The Linux 5.10 kernel uses its own in-tree `lib/lz4/` implementation and kernel-facing API, also consumed by zram and filesystem/compression paths. The upstream userspace release is not a drop-in kernel source directory. Do not replace kernel LZ4 with the whole userspace release or change the on-disk/block compression ABI. A selective port needs a kernel-specific diff, caller/API audit and round-trip/corruption tests for zram, initramfs, f2fs/erofs and any enabled consumers. For now keep the in-tree implementation unchanged and record LZ4 v1.11.1 as deferred pending that audit.

## Release gates still open

- All four additional Beryllium board variants and semantic comparison against ROM golden DTBs.
- Full reserved-memory, modem/ADSP/CDSP, camera, ramoops, splash, CMA and shared-DMA map reconciliation.
- KGSL/GMU/ION and camera_v2 vendor source/ABI port.
- PMIC charger/fuel gauge/USB-PD PHY, MTP/ADB runtime, Wi-Fi/BT, modem/IPA, GNSS, audio/DSP, sensors and fingerprint.
- FTS/NVT panel identification, firmware, power/reset/IRQ, DT2W/DT2S and suspend/resume on hardware.
- Magisk boot-v1 ramdisk/AVB and BakaSU root grant/revoke/SELinux/runtime validation.
- ArrowOS 13 Linux 4.9 vendor HAL ABI validation; Linux 4.9 `.ko` files must not be reused as Linux 5.10 modules.
- Physical boot, encrypted `/data`, charging, camera, display, thermal soak, idle drain, suspend/resume and controlled stutter benchmarks.
- `Image.gz` and flashable packaging remain deferred.

## Local directory

GitHub is the authoritative updated workspace. Local clone synchronization remains unavailable because the execution container cannot resolve `github.com`; do not claim `/mnt/data/SynThink-5.10` is current until a fetch/clone succeeds.

## Build #307 follow-up result

Build #307 passed all 12 steps on framework commit `0ae348901b17ee1e6c58100d88f91bdb19c20eed`: https://github.com/synarwars/SynThink-5.10/actions/runs/49833492829

- Resolved config confirms `CONFIG_USB_DWC3_QCOM=y`, `CONFIG_QCOM_SPMI_TEMP_ALARM=y`, and `CONFIG_QCOM_SPMI_ADC5=y`.
- The build compiled `drivers/usb/dwc3/dwc3-qcom.c`, `drivers/thermal/qcom/qcom-spmi-temp-alarm.c`, and `drivers/iio/adc/qcom-spmi-adc5.c`.
- Kbuild built-in inventory increased to 707 entries and the script confirmed all three new driver paths alongside NVT/EDT.
- `.ko` count remains zero; the drivers above are built-in.
- Full artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49833492829/artifacts/17017572036
- Patch validation #84 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/49833492777

Build #308 is separately validating the newer workflow-level resolved-config, built-in inventory and checksum gates. Do not treat Build #308 as complete until it finishes.
