# SynThink 5.10 Beryllium Bring-up Audit

Last checked: 2026-12-15 (repository default branch: main)

## Objective and safety boundary

Bring up the Linux 5.10 kernel on POCO F1 (Beryllium / SDM845) with the ArrowOS 13 Android userspace and vendor baseline whose supplied boot image contains Linux 4.9.337. The 4.9 vendor kernel-module ABI is NOT assumed to be compatible with 5.10. A successful compile is not proof of bootability, hardware operation, or safety.

Do not package or flash an image until the boot chain, DTB selection, vendor dependencies, ramdisk, AVB/vbmeta behavior, and recovery installation path are verified. Image.gz remains deliberately deferred.

## Evidence checked

- README.md on main: source branch `beryllium-android-5.10`, target `beryllium_defconfig`, DT source `sdm845-xiaomi-beryllium.dts`, Neutron Clang toolchain pinned to `06092026`.
- `.github/scripts/prepare-neutron-clang.sh`: downloads AntMan, syncs pinned toolchain, patches glibc, checks LLVM binaries, exports toolchain path through GITHUB_ENV/GITHUB_PATH.
- `.github/scripts/build-beryllium.sh`: host GCC smoke test; Linux 5.10 and device source guards; configures modules, swap/zram/writeback and MMC block; checks a set of Android/Qualcomm/storage/touch/display/thermal/memory symbols; builds vmlinux, modules and DTBs; checks output files and SHA256 manifest. It does not build Image.gz.
- `packaging/anykernel3/anykernel.sh`: explicitly a template; boot partition path and AVB behavior are not yet validated for release.
- README ROM audit notes ArrowOS boot image v1, 4096-byte page, 4.9.337 kernel, fstab.qcom, EXT4 system/system_ext/vendor, EXT4/F2FS userdata and cache, ICE encryption, appended Qualcomm DTBs, AVB0 vbmeta, and no top-level standalone dtbo.img or vendor_boot.img.
- The build script currently requires `CONFIG_TOUCHSCREEN_NT36XXX=y` but does not require/check `CONFIG_TOUCHSCREEN_FTS`. Thus the current config gate does not establish support for both Beryllium touch-panel variants.
- The build script checks generic thermal/CPU/memory options but does not yet establish complete SDM845 thermal zones, CPU OPP/CPR/DCVS, KGSL GPU, panel/backlight, battery/charger, or vendor firmware integration.

## Status matrix

| Area | Status | Evidence / remaining work |
|---|---|---|
| Linux 5.10 source selection | DONE (source selection only) | README identifies pundiramit/linux branch beryllium-android-5.10. Verify exact checked-out commit and tree contents in CI. |
| Toolchain preparation | IMPLEMENTED, runtime unverified | Script pins Neutron release and validates binaries; need successful Actions log. |
| Host/target compiler separation | IMPLEMENTED, runtime unverified | Explicit clang/LLD target and GCC host tools; no LLVM=1 umbrella switch. |
| Kernel core build | NOT VERIFIED | Need successful vmlinux build log. |
| Modules build | NOT VERIFIED | Need successful modules build and module inventory; vendor 4.9 .ko files cannot be presumed loadable. |
| DTB build | NOT VERIFIED | Need build success and compare every ROM-appended Beryllium DTB board variant, panel and reserved-memory layout. |
| ArrowOS ROM audit | PARTIAL | Boot header/fstab/filesystem/AVB/DTB facts documented; exact vendor modules, firmware, encryption and init dependencies still need extraction. |
| EXT4/system first-stage storage | CONFIG GATE PRESENT, runtime unverified | Must validate actual block paths, fs_mgr, SELinux and mount behavior on ROM. |
| F2FS/VFAT/encryption/ICE | CONFIG GATE PRESENT, runtime unverified | Kernel config is not proof of compatible inline crypto, ICE engine, key handling or userdata decryption. |
| Binder/ashmem/SELinux | CONFIG GATE PRESENT, runtime unverified | Verify Android userspace interfaces and SELinux policy interaction. |
| FTS + Novatek touch | GAP IN CONFIG GATE | NT36XXX is checked; FTS is not. Confirm exact panel variant from device/ROM and ensure the matching driver, DTS node, GPIO, pinctrl, QUP/GPI DMA and firmware are present. |
| Display/panel/backlight | PARTIAL CONFIG GATE | DRM_MSM and Tianma panel symbol are checked; compare EBBG and Tianma panels, DSI timings, WLED/backlight, clocks, regulators and DT. |
| GPU | PARTIAL CONFIG GATE | MSM DRM/GPU clock options checked; KGSL/vendor userspace interface, firmware, GMU, power levels and thermal throttling not audited. |
| CPU/performance | PARTIAL CONFIG GATE | CPU_FREQ is checked; SDM845 cpufreq-hw, OPP tables, CPR/DCVS, schedutil, cpuset/uclamp and thermal limits require audit. |
| Memory management | PARTIAL CONFIG GATE | PSI, CGROUPS, MEMCG and zram options checked; LMK/LMKD, reclaim, compaction, zram algorithm/writeback policy and pressure behavior need testing. |
| Thermal | PARTIAL CONFIG GATE | Generic THERMAL checked; all SDM845 thermal sensors/zones/trips/cooling devices and emergency shutdown behavior need validation. |
| Magisk | NOT VERIFIED | Magisk is primarily userspace/boot-ramdisk integration; preserve compatible ramdisk and verify boot image patch/AVB flow. |
| KernelSU | NOT VERIFIED | Confirm a compatible KernelSU implementation is actually integrated into this 5.10 tree, built, enabled and tested. Merely enabling MODULES is not KernelSU support. |
| Wi-Fi/modem/Bluetooth/audio/camera/sensors/USB | NOT VERIFIED | Inventory ROM vendor modules and firmware, then match kernel interfaces and DTS resources. |
| AnyKernel3 installer | SCAFFOLD ONLY | Do not flash; validate recovery, partition, header, ramdisk, DTB/DTBO and AVB first. |
| Image.gz | DEFERRED BY REQUEST | Do not enable until kernel-core/DTB/config audit gates pass. |
| Physical boot and runtime | NOT TESTED | Requires target device, serial/ramoops or recovery logs, and a recoverable backup/restore path. |

## High-priority next work

1. Obtain the latest Actions run and failing job log. Do not infer build success from the presence of scripts.
2. Inspect the actual upstream 5.10 defconfig and Kconfig symbols. Confirm the script's required symbols exist and survive olddefconfig; correct missing/renamed symbols rather than guessing.
3. Audit both Beryllium display/touch variants: Tianma + Novatek NT36xxx/NT36672A and EBBG + FocalTech FT8719. Check source drivers, defconfig, DTS, GPIO/pinctrl, QUPv3/GPI DMA and firmware. Keep both supported only if the source and board description truly support both.
4. Compare ROM-appended DTBs and reserved-memory regions against the 5.10 DTS. Validate bootloader handoff and DTB/DTBO placement.
5. Inventory all ROM vendor .ko modules and firmware. Classify each as reusable only if ABI-compatible, replaceable with a 5.10 in-tree/out-of-tree driver, or a blocker. Do not load 4.9 modules into 5.10 by assumption.
6. Audit storage/encryption/ICE, AVB, SELinux, Binder, ION/dma-buf, Qualcomm IPC, display/GPU, thermal, power and modem dependencies.
7. Only after the above, complete vmlinux/modules/DTB build and artifact verification. Then proceed to Image.gz and packaging, followed by controlled physical-device boot testing.

## Reference leads

- Linux 5.10 LLVM build documentation: https://www.kernel.org/doc/html/v5.10/kbuild/llvm.html
- Device source branch (as recorded in README): https://github.com/pundiramit/linux/tree/beryllium-android-5.10
- Beryllium DT/touchscreen patch discussion: https://lkml.iu.edu/2410.0/09248.html
- Beryllium touchscreen enablement discussion (QUPv3/GPI DMA and panel variants): https://lkml.iu.edu/2503.0/00359.html
- Beryllium FTS/NT36XXX config precedent: https://github.com/Demon000/61c4a67b680cfdb9a527e40ee29fd660
- AnyKernel3 upstream: https://github.com/osm0sis/AnyKernel3

References are leads for source comparison, not proof that the current 5.10 branch contains or correctly integrates those patches.
