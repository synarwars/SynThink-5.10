# Arrosos13 vendor module and Android ABI audit

ROM source: [Arrosos13 release](https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13)

## Audit execution

- ROM Release Audit #7: [run 49636250968](https://github.com/synarwars/SynThink-5.10/actions/runs/49636250968) — SUCCESS.
- Artifact: `Arrosos13-ROM-boot-partition-audit-Arrosos13`, ID `16925925358`.
- The auditor reconstructed system, system_ext and vendor ext4 payloads and inspected them read-only with `debugfs`.
- The run's report includes module path probes, vendor build properties, VINTF manifest, init service list, graphics HAL library paths and firmware directories.

## Vendor identity and firmware baseline

The vendor `/build.prop` reports:

- `ro.product.vendor.device=beryllium`.
- `ro.product.vendor.model=POCO F1`.
- `ro.vendor.build.fingerprint=Xiaomi/beryllium/beryllium:10/QKQ1.190828.002/V12.0.3.0.QEJMIXM:user/release-keys`.
- `ro.vendor.build.version.release=13`, SDK 33.
- Vendor build date: 2025-06-22.

This exactly matches the declared post-build fingerprint of the `fw_beryllium_miui_POCOF1Global_V12_0_3_0_QEJMIXM_cf3fccffce_10_0.zip` candidate. It does not prove the firmware currently installed on the physical phone. See the firmware profile for the safety boundary.

## Vendor graphics stack

The vendor image contains proprietary Adreno userspace libraries:
- `/lib64/egl/libEGL_adreno.so`.
- `/lib64/egl/libGLESv1_CM_adreno.so`.
- `/lib64/egl/libGLESv2_adreno.so`.
- `/lib64/hw/vulkan.adreno.so`.
- `/lib64/hw/gralloc.sdm845.so`.
- `/lib64/hw/hwcomposer.sdm845.so`.

Its `/firmware` directory includes Adreno 630 firmware files such as `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.*`, plus camera ICP and IPA firmware payloads. The vendor init directory includes display allocator/composer services and other Qualcomm HAL services.

Combined with the DTB comparison:
- ROM DTB exposes Qualcomm Android KGSL/SDE nodes.
- Build #26 uses the upstream Adreno DRM/DPU driver path.
- Build config selects `CONFIG_DRM_MSM=y`; no `CONFIG_QCOM_KGSL` symbol is present.

Therefore GPU/display is a known Android vendor ABI mismatch to resolve or explicitly validate. A successful Linux kernel boot alone would not prove that the ROM's proprietary graphics HAL or SurfaceFlinger can initialize.

## Kernel modules

The current audit probed common locations in system, system_ext and vendor:
- `/lib/modules`.
- `/system_dlkm/lib/modules`.
- `/vendor_dlkm/lib/modules`.
- `/odm_dlkm/lib/modules`.
- `/modules`.
- module load/dependency files such as `modules.load` and `modules.dep`.

Those exact module directories/files were not found in the first completed audit. This is **not** proof that no modules exist anywhere: the next audit version also inventories parent mountpoint directories and module roots. The release ZIP does not contain separate `vendor_dlkm.new.dat.br`, `odm_dlkm.new.dat.br` or `system_dlkm.new.dat.br` payloads.

Do not assume Linux 4.9 `.ko` modules can load into Linux 5.10. If no vendor modules are shipped, determine which hardware drivers are built-in and which firmware partitions are mounted separately.

## Firmware mounts and init services

The ROM fstab mounts:
- `modem` to `/vendor/firmware_mnt` (vfat).
- `bluetooth` to `/vendor/bt_firmware` (vfat).
- `dsp` to `/vendor/dsp` (ext4).

The vendor image's `/firmware` directory includes GPU, IPA and camera firmware. The separate modem/Bluetooth/DSP mount points are not replaced by the two MIUI firmware ZIPs without checking their actual updater targets and device baseline.

## Next engineering gate

1. Complete the expanded module-root inventory (including `/lib`, `/vendor_dlkm`, `/odm_dlkm`, `/system_dlkm`) and confirm whether the ROM ships any kernel modules.
2. Audit the pinned 5.10 source tree for KGSL availability, Kconfig and build coverage; do not equate DRM with KGSL.
3. Decide whether the first usable Android boot needs a KGSL/SDE-compatible path or whether DRM/DPU can be validated against this vendor userspace.
4. Audit the device tree for the vendor display, camera, video, audio, IPA and thermal nodes required by the ROM.
5. Only after these interfaces are understood, prepare a kernel-only reversible boot image. Keep ext4 first-stage mounts unchanged and do not flash firmware/system/vendor.

Physical POCO F1 boot remains **NOT TESTED**.


## Expanded module-root scan result — 2026-12-15

ROM Release Audit #8: [run 49636666873](https://github.com/synarwars/SynThink-5.10/actions/runs/49636666873) — SUCCESS. Artifact: `16923639525`.

The expanded scan inspected the parent mountpoints as well as `lib/modules` paths:
- system image: `/system_dlkm` is empty; `/vendor_dlkm` and `/odm_dlkm` contain only an `etc` directory; `/lib/modules` and DLKM module paths are absent.
- system_ext image: `/lib` contains Android shared libraries, not a `modules` directory; no DLKM module path was found.
- vendor image: `/lib` contains vendor `.so` libraries; `/vendor_dlkm` and `/odm_dlkm` contain only `etc`; `/lib/modules`, `/vendor_dlkm/lib/modules`, `/odm_dlkm/lib/modules` and `/modules` are absent.
- `modules.load`, `modules.dep` and related files were not found at the standard system/vendor/DLKM locations.
- The release ZIP contains no separate `system_dlkm`, `vendor_dlkm` or `odm_dlkm` payload images.

Conclusion limited to the audited release payload: **no external kernel module set was found in the standard module/DLKM locations**. This points toward a built-in-driver model for the shipped 4.9 ROM, but it does not prove there are no `.ko` files hidden at non-standard paths. The 5.10 bring-up should keep required storage, thermal and platform drivers built-in initially; do not create or assume a 4.9 module ABI dependency.

The vendor build fingerprint confirms the ROM's firmware baseline is MIUI V12.0.3.0.QEJMIXM. The V12.0.3.0 firmware ZIP is release-matched; V12.0.1.0 is an older alternative and should not be selected for this ROM unless separate evidence requires it.


The pinned 5.10 source versus 4.9/5.4 KGSL references and the safe porting sequence are documented in [KGSL_BACKPORT_PLAN.md](KGSL_BACKPORT_PLAN.md).


The pinned KGSL donor comparison is documented in [KGSL_BACKPORT_PLAN.md](KGSL_BACKPORT_PLAN.md). The chosen Beryllium-specific source is Akedore-neo 5.4.302; the newer arter97 5.10.251 tree is used only to cross-check Adreno A630 support and 5.10-era KGSL APIs.
