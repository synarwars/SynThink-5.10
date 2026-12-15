# POCO F1 / ArrowOS 13 boot compatibility matrix

Updated: 2026-12-15

## Target

Build a device-specific Linux 5.10 kernel for POCO F1 (beryllium) that can replace the Linux 4.9.337 kernel in the ArrowOS 13 ROM identified by release tag `Arrosos13`.

The target is not a generic GKI image. This is a device-specific kernel and must preserve the ROM's boot header/ramdisk expectations, SDM845 device tree, storage/encryption stack, vendor firmware interfaces, Android init and SELinux behavior.

The complete Android vendor HAL-to-kernel driver inventory is tracked in [VENDOR_HAL_DRIVER_MATRIX.md](VENDOR_HAL_DRIVER_MATRIX.md).

`Image.gz` generation and flashable packaging remain deferred until the kernel structure and compile gates are complete.

## Verified ROM facts

- ROM archive SHA256: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`.
- `boot.img` uses Android boot header v1 and 4096-byte pages. Its kernel payload is gzip-compressed; the ramdisk contains `fstab.qcom` and Android init.
- Original kernel banner: Linux 4.9.337 (Etude build).
- The boot image includes AVB metadata (`vbmeta.img`, magic `AVB0`).
- The ROM's first-stage mount entries include `/system`, `/system_ext`, and `/vendor` as ext4.
- `/data` supports ext4 and f2fs with ICE file encryption and quota. `/cache` supports ext4/f2fs. Firmware, Bluetooth firmware and modem partitions use vfat.
- Reconstructed system EXT4 image: 3 GiB; `e2fsck -fn` exit 0.
- Reconstructed vendor EXT4 image: 1 GiB; `e2fsck -fn` exit 0.
- System image contains Android init rc files (including `lmkd.rc`), VINTF manifests/matrices and SELinux platform policy/context files.
- Vendor/DLKM scan found no `.ko`, `.ko.xz`, `.ko.gz`, or `.ko.zst` files in the inspected module locations. Do not assume 4.9 vendor modules can be reused on 5.10; any required out-of-tree module must be rebuilt against this 5.10 tree.

## Boot-critical kernel configuration

The build script checks these groups before compiling. CI must verify the resolved `.config`, not just the defconfig text.

| Area | Required baseline |
|---|---|
| Architecture / platform | ARM64, Qualcomm SDM845, clocks, interconnect, LLCC, RPMh, GENI, SMEM, SMP2P |
| Android | Android framework support, Binder IPC/BinderFS, ashmem compatibility, SELinux |
| Storage | MMC/SDHCI and Qualcomm SDHCI, UFS host/QCOM, block layer, loop devices |
| Filesystems | EXT4 + security, F2FS, VFAT, OverlayFS |
| Encryption / verified boot | dm-verity, AVB integration, dm-crypt, default-key, fscrypt, inline crypto |
| USB / input | DWC3, configfs, Type-C, input event devices |
| Display | MSM DRM, SDM GPUCC, Tianma NT36672A panel path |
| Memory / thermal | swap, zram, zsmalloc, ZRAM writeback interface, PSI, cgroups/memcg, CPU frequency, thermal |\n| Scheduler / I/O cgroups | CPUSETS, CGROUP_SCHED, CPUACCT, freezer, UCLAMP, scheduler stats/debug sysctls, blkio cgroup, BFQ and BFQ group scheduling |
| Touch prerequisites | I2C/QUP, QCOM GPI DMA, SDM845 pinctrl, regulator LAB/IBB, Novatek NT36XXX |

### ZRAM backing-device requirement

The exact ArrowOS fstab entry is:

```
/dev/block/zram0 none swap defaults zramsize=3221225472,max_comp_streams=8,zram_backingdev_size=512M
```

Android 13 fs_mgr prepares the backing file under `/data/per_boot/zram_swap`, attaches it through a loop device, and writes the loop path to `/sys/block/zram0/backing_dev`. Therefore the baseline requires `CONFIG_SWAP=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_ZRAM=y`, `CONFIG_ZRAM_WRITEBACK=y`, and `CONFIG_BLK_DEV_LOOP=y`.

Enabling `CONFIG_ZRAM_WRITEBACK` only exposes the kernel interface. It does not automatically write pages to eMMC; userspace must attach the backing device and explicitly request writeback. Do not enable aggressive or continuous writeback policy until storage latency and flash-write endurance are measured.

## Device-tree and hardware compatibility

### Board variants

The ArrowOS boot kernel contains five Beryllium appended FDT variants: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1, and MP v2.1. The current 5.10 DTS board ID selects MP v2.1 only. One DTB must not be treated as compatible with all board revisions without verifying the physical board ID and variant-specific properties.

### Touchscreen

The hardware is panel-dependent:

- Tianma variant: Novatek NT36672A touchscreen.
- EBBG variant: FocalTech FT8719 touchscreen.

The 5.10 tree already contains the NT36XXX driver, whose chip table includes NT36672A, but its OF match table currently names `novatek,nt36525`; the device DTS uses that binding with a legacy singular `reset-gpio` property. The ROM boot DTB identifies the Novatek node as `novatek,NVT-ts`. Before changing the binding, reconcile the ROM DT properties, current driver consumer names, reset polarity and regulator names. Do not merely add a compatible alias without validating probe and power sequencing.

ROM DTB inspection found both controller nodes in each of the five Beryllium FDT variants (the other Qualcomm reference FDTs do not contain them):
- Novatek node at I2C 0x62: compatible novatek,NVT-ts; vendor properties include vddio-supply, lab-supply, ibb-supply, novatek,reset-gpio (GPIO32, flags 0), novatek,irq-gpio (GPIO31, flags 0x2001), and active/suspend pinctrl states.
- FocalTech node at I2C 0x38: compatible focaltech,focal; vendor properties include vddio-supply, lab-supply, ibb-supply, focaltech,reset-gpio (GPIO32, flags 1), focaltech,irq-gpio (GPIO31, flags 2), 10 touch points, and 1080x2246 display coordinates.
These are vendor-specific properties, not the generic reset-gpios/regulator names consumed by mainline drivers. A correct port must translate power/reset/IRQ semantics and preserve the different reset polarities. An OF compatible alias alone is insufficient.

The current 5.10 tree does not have the Beryllium FocalTech FT8719 driver enabled. The generic EDT FT5x06 driver does not list focaltech,focal or focaltech,ft8719 as supported OF compatibles. The generic EDT FT5x06 driver does not list `focaltech,ft8719` as a supported OF compatible. Port the matching FT8719 driver or a reviewed upstream implementation, including IRQ, reset, regulators, panel sequencing, firmware behavior and suspend/resume. Keep Tianma and EBBG touchscreen nodes mutually exclusive in board-specific DTS.

Upstream reference series:
- POCO F1 touchscreen DTS support (common QUPv3/GPI-DMA/pinctrl plus separate Tianma/EBBG nodes): https://lkml.iu.edu/hypermail/linux/kernel/2412.1/00169.html
- Novatek NT36672A driver support and regulator/DT integration: https://lists.openwall.net/linux-kernel/2024/05/27/85

### Display / DSI

The ROM's five Beryllium FDTs carry four panel descriptors: Tianma NT36672A video (1080x2246), Tianma RM69299 command mode (1080x2248), EBBG FT8716 video (1080x2160), and EBBG FT8719 video (1080x2246). The Qualcomm MDSS multi-panel descriptor database contains all four, but the boot command line does not expose an obvious panel override and the audit cannot prove which one is selected at runtime. The current 5.10 DTS selects Tianma NT36672A only and one board ID (MP v2.1). Resolve the actual panel ID/MDSS selection before final DTS; verify DSI lanes/timings, reset sequence, LAB/IBB and IO regulators, panel-specific supply, backlight and suspend/resume for each target. Do not claim support for the other three panel variants from the presence of their ROM descriptors.

## Camera stack

- The current 5.10 Beryllium defconfig does not enable a Beryllium camera stack. The source tree has a generic Qualcomm CAMSS driver, but its Makefile in this branch builds VFE 4.1/4.7 objects and does not establish SDM845 VFE 480 compatibility. The Beryllium DTS source also lacks the complete camera/CSIPHY/CSID/VFE sensor graph needed by the ROM.
- The pinned Linux 4.9 Beryllium reference contains the downstream `drivers/media/platform/msm/camera_v2` stack, including camera core, CCI, CSIPHY, CSID, ISP/VFE, CPP/post-processing, JPEG, sensor, actuator, EEPROM, OIS and flash support. This is a large vendor camera stack, not a simple config toggle.
- Do not enable generic `VIDEO_QCOM_CAMSS` as a substitute without matching the SDM845 camera hardware, sensor nodes, clocks, regulators, CSI lanes, firmware and vendor camera HAL. Audit the vendor VINTF manifest and init services first, then port the exact required camera_v2 pieces and sensors.
- Camera is not required to reach the Android boot animation, but it is a major feature gap for a complete ROM-compatible kernel. Keep it as a separate feature gate after base boot and display/touch validation.

Reference implementation: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/media/platform/msm/camera_v2

## Root and Android userspace compatibility

- Magisk primarily patches the boot/ramdisk and init path. Compatibility depends on preserving the ROM's boot image layout, init scripts, SELinux policy and mount behavior. It is not a kernel defconfig switch.
- KernelSU is not currently integrated. This device-specific 5.10 tree is non-GKI; current KernelSU official support focuses on GKI and custom non-GKI integration needs a pinned compatible source integration and separate runtime tests. Do not assume a generic LKM is loadable just because `CONFIG_MODULES=y`.
- Android 13 includes userspace `lmkd` rc configuration. Prefer PSI/memcg and the ROM's userspace LMKD baseline first. Do not add Simple LMK as a replacement without checking for conflicts with userspace LMKD and testing memory pressure.

## Performance and stability

The baseline includes CPU frequency, thermal/devfreq infrastructure, PSI, cgroups/memcg, swap and zram. These are prerequisites, not proof of smoothness. MGLRU and Simple LMK are not currently present as ready-to-enable options in this source tree; they require explicit backports/ports and must be staged after the first successful boot.

No "zero stutter" or battery-life claim is valid until the device passes repeatable tests for:
- cold boot and repeated reboot;
- idle and suspend/resume;
- memory pressure / app switching / LMKD;
- sustained read/write and encryption on /data;
- CPU/GPU load and thermal throttling;
- touchscreen gestures, multitouch and wake;
- panel brightness, DSI modes and backlight;
- camera, audio, sensors, Wi-Fi, Bluetooth, modem and USB;
- Magisk and KernelSU separately, then any requested coexistence scenario.

## CI truth and next gates

- Run 49661218037 proved `vmlinux`, modules target and one Beryllium DTB compile. Its old final verifier failed because it treated an existing empty `modules.list` as missing.
- Run 49664002371 failed in the build script because its older configuration did not enable `CONFIG_ZRAM_WRITEBACK`; this is a config gate failure, not a compiler failure.
- The current source build script enables and requires ZRAM writeback based on the exact ArrowOS fstab/fs_mgr behavior. The workflow verifier has been aligned to require the same symbol and now also checks I2C/QUP, GPI-DMA, pinctrl, regulator and Novatek driver prerequisites.
- A non-cancelled green run of the latest workflow is still required. Do not treat a pending/cancelled run as verification.
- After green CI: finish board/panel DT variant selection, implement and test touchscreen bindings/drivers, then audit remaining camera/audio/sensors/Wi-Fi/Bluetooth/modem interfaces and root integration.
- Only after all structural gates pass should the build produce the boot payload. Physical POCO F1 boot testing remains mandatory before flashing or declaring compatibility.

## Deferred

- `Image.gz` generation.
- AnyKernel/flashable ZIP packaging.
- Runtime tuning intended to promise no stutter.


## Verified build checkpoint — Build #155 (2026-12-15)

The latest non-cancelled build is now green: https://github.com/synarwars/SynThink-5.10/actions/runs/49668538969

- vmlinux linked successfully as AArch64 ELF.
- The current MP v2.1 Beryllium DTB compiled and passed FDT magic/total-size validation.
- The configured UFS/ICE, EXT4/F2FS/VFAT, Binder/Ashmem, SELinux, ZRAM, PSI/memcg/cgroups/UCLAMP, USB DWC3/Type-C, I2C/QUP/GPI-DMA and thermal/CPUFreq symbols passed the workflow assertions.
- SHA-256 verification and diagnostic artifact upload succeeded.
- The module target completed but produced zero loadable .ko files. Do not claim loadable module coverage.
- Only one MP v2.1 DTB was built. The four other board revisions and EBBG panel/touch path remain unimplemented.
- No boot image was packaged, no Image.gz was generated, and no physical boot was attempted.

This supersedes the older note below that a non-cancelled green baseline build was still pending. Historical run notes are retained as historical records, not current status.
