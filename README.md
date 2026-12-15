# SynThink Kernel 5.10 — POCO F1 (beryllium)

This repository is the Linux 5.10 development line for Xiaomi POCO F1 / beryllium (Qualcomm SDM845).

## Kernel source

- Base tree: [pundiramit/linux](https://github.com/pundiramit/linux)
- Device branch: `beryllium-android-5.10`
- Build target: `beryllium_defconfig`
- Device tree: `sdm845-xiaomi-beryllium.dtb`

The selected source branch contains a Linux 5.10 kernel tree, a beryllium-specific defconfig, and the Xiaomi beryllium SDM845 device tree. The build workflow checks these inputs before compiling.

## Build

GitHub Actions -> **Build SynThink Kernel 5.10 - POCO F1** -> Run workflow.

The first bring-up workflow intentionally publishes the kernel image and device tree as separate test artifacts:
- `Image.gz`
- `sdm845-xiaomi-beryllium.dtb`
- source commit and SHA-256 checksums

These are diagnostic build artifacts, **not yet a flashable recovery ZIP**. Do not flash them directly. The AnyKernel installer from the SynThink 5.4 release will be audited and adapted only after its boot-image layout and target paths are verified against this 5.10 source.

## Porting status

- [x] Select a device-specific Linux 5.10 source branch.
- [x] Add a beryllium defconfig build workflow.
- [ ] First successful GitHub Actions compile.
- [ ] Verify boot image layout, DTB handling, and recovery installer.
- [ ] Port and validate SynThink features (NTSYNC, LZ4, memory management) individually.
- [ ] Produce and test a flashable ZIP on physical POCO F1.

A successful compile does not prove the kernel boots or that all phone hardware works. Runtime testing on beryllium is required before a flashable release.

## References

- [SynThink 5.4 project](https://github.com/synarwars/SynThink-Kernel)
- [SynThink 5.4 Test release](https://github.com/synarwars/SynThink-Kernel/releases/tag/Test)
- [POCO F1 Linux 5.10 source branch](https://github.com/pundiramit/linux/tree/beryllium-android-5.10)
