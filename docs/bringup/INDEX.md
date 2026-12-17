# SynThink 5.10 bring-up documentation

Project target: Linux 5.10 on POCO F1 (beryllium), booting with the ArrowOS 13 Android 13 userspace and partition layout whose supplied boot image uses Linux 4.9.337.

## Current engineering notes

- [DTB + KGSL focused continuation and blockers (2026-12-17)](DTB_KGSL_CONTINUATION_2026-12-17.md)

- [Continuation checkpoint — Build #396, scheduled builds and release blockers (2026-12-17 04:05 UTC)](CONTINUATION_STATUS_2026-12-17_0405.md)

- [Main bring-up status](STATUS.md)
- [Whole-kernel integration master audit](SYSTEM_INTEGRATION_MASTER_AUDIT.md)
- [Complete device/subsystem bring-up matrix](SYSTEM_BRINGUP_MATRIX.md)
- [Beryllium five-variant DTB matrix and validation plan](BERYLLIUM_DTB_MATRIX.md)
- [NVT/FTS touchscreen gesture backport and DT2W/DT2S plan](TOUCH_GESTURE_BACKPORT_2026-12-16.md)
- [LZ4 v1.11.1 Linux 5.10 kernel backport plan](LZ4_1.11.1_KERNEL_BACKPORT.md)
- [Build #316 verification, artifact hashes, warnings and next-stage gates](BUILD_316_VERIFICATION_AND_NEXT_STAGE_2026-12-16.md)
- [Latest next-stage subsystem audit](NEXT_STAGE_AUDIT_2026-12-16.md)
- [ArrowOS 13 ROM image/DTB/partition audit](../ARROWOS13_ROM_COMPATIBILITY.md)
- [Vendor HAL ↔ kernel driver matrix](VENDOR_HAL_DRIVER_MATRIX.md)
- [Adreno 630 KGSL/GMU backport plan](GPU_KGSL_PORT_PLAN.md)
- [Android cgroup/schedtune/LMKD compatibility](ANDROID_CGROUP_COMPAT.md)
- [BakaSU v4.2.0-rc3 root integration audit](../BAKASU_INTEGRATION.md)
- [BakaSU v4.2.0-rc3 exact Linux 5.10.3 Manual Hook map](BAKASU_5_10_HOOK_MAP.md)
- [Legacy 4.9 GUA boot reference](REFERENCE-BOOT-4.9-GUA.md)
- [Embedded 4.9 kernel configs and feature delta](EMBEDDED-4.9-CONFIG-AUDIT.md)
- [Chimera 4.9 driver/BakaSU reference](REFERENCE-CHIMERA-4.9.md)
- [4.9 ↔ 5.10 source config delta](KERNEL-49-510-DELTA.md)
- [Next-stage audit and CI state](NEXT-STAGE-AUDIT.md)
- [ZRAM writeback and ArrowOS backing-device contract](ZRAM-WRITEBACK-AUDIT.md)
- [UFS, ICE and userdata encryption](STORAGE-ENCRYPTION-AUDIT.md)
- [Touchscreen and display findings](NEXT-STAGE-AUDIT.md#touchdisplayboard-work-remaining)
- [Akedore NVT/FTS FT8719 and display reference](AKEDORE-TOUCH-DISPLAY-REFERENCE.md)
- [Camera stack compatibility gap](CAMERA-STACK-AUDIT.md)
- [Memory reclaim, MGLRU and Simple LMK](MEMORY-PERFORMANCE-AUDIT.md)
- [SDM845 TSENS, PM8998 thermal ADC and CPUFreq HW audit](THERMAL_CPU_MEMORY_AUDIT.md)

## Required release gates

1. Clean CI build: `vmlinux`, modules, Beryllium DTB, config checks and SHA256 verification.
2. Board-specific DTB selection and bootloader/boot-header compatibility.
3. UFS + ICE + EXT4/F2FS + fscrypt + dm-verity/AVB mount validation.
4. Display/DRM and touchscreen FTS/NVT probe, IRQ, regulator, reset and suspend/resume tests.
5. Audio, Wi-Fi, Bluetooth, USB, sensors, modem, camera and fingerprint validation.
6. Magisk ramdisk and BakaSU Manual Hook root integration tests.
7. Memory-pressure, ZRAM writeback, thermal and sustained-I/O tests.

Compilation is not physical boot validation. No boot success may be claimed until the kernel has been tested on the target POCO F1. `Image.gz` and flashable packaging remain deferred.

- [KGSL ZAP / PIL / SSR dependency port plan](KGSL_ZAP_PIL_SSR_PORT_PLAN_2026-12-17.md)

- [Beryllium panel/touch ROM contract audit](BERYLLIUM_PANEL_TOUCH_ROM_CONTRACT_2026-12-17.md)

- [DTB/KGSL continuation and dual P2 reference identities](DTB_KGSL_CONTINUATION_2026-12-17.md)

- [KGSL vs DRM/MSM DTB split and Adreno 630 resource mapping](KGSL_DTB_DRM_BINDING_CONFLICT_2026-12-17.md)
