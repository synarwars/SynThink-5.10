# SynThink Kernel 5.10 — POCO F1 (beryllium)

This repository is the Linux 5.10 development line for Xiaomi POCO F1 / beryllium (Qualcomm SDM845).

## Kernel source

- Base tree: [pundiramit/linux](https://github.com/pundiramit/linux)
- Device branch: `beryllium-android-5.10`
- Build target: `beryllium_defconfig`
- Device tree: `sdm845-xiaomi-beryllium.dtb`

The workflow checks the source version, device defconfig and beryllium device tree before compiling.

## Build framework

- Compiler: Neutron Clang, pinned by default to release `06092026` through AntMan.
- LLVM tools: Clang, LLD, LLVM AR/NM/OBJCOPY/OBJDUMP/STRIP.
- Cross tools: bundled AArch64 and ARM 32-bit toolchains.
- Build scripts: `.github/scripts/prepare-neutron-clang.sh` and `.github/scripts/build-beryllium.sh`.
- Build flags: `ARCH=arm64 LLVM=1 LLVM_IAS=1`, with explicit `CC`, `LD`, `CROSS_COMPILE` and `CROSS_COMPILE_COMPAT`.
- Default parallelism: 2 jobs in Actions to keep memory pressure predictable; can be overridden with `JOBS`.

The Neutron release is pinned rather than tracking a moving latest build. Change `neutron_clang_tag` in workflow dispatch only when deliberately testing another release.

## Build

GitHub Actions → **Build SynThink Kernel 5.10 - POCO F1** → Run workflow.

The build currently targets these outputs:

- `Image.gz`
- `sdm845-xiaomi-beryllium.dtb`
- `kernel.config`
- `source-commit.txt`
- `SHA256SUMS`

A diagnostic artifact is uploaded even when compilation fails, where available, so the failing log and partial outputs can be inspected.

## AnyKernel3 packaging scaffold

The device-specific template is in `packaging/anykernel3/`. It is deliberately not wired into a release ZIP yet.

Before enabling a flashable ZIP, verify the actual boot partition path, recovery behavior, boot image header/version, ramdisk preservation, DTB/DTBO placement, and device guard on the target POCO F1 ROM. The template is not a flashable release and must not be installed as-is.

## Bring-up and release gates

- [x] Select a device-specific Linux 5.10 source branch.
- [x] Add a pinned Neutron Clang/LLVM build toolchain.
- [x] Separate toolchain preparation and kernel build scripts.
- [x] Add an AnyKernel3 device-specific packaging scaffold.
- [ ] Complete a successful build with the pinned toolchain.
- [ ] Verify boot image layout, DTB handling, and recovery installer.
- [ ] Validate boot on physical POCO F1 before claiming safe boot.
- [ ] Port and validate SynThink features individually (NTSYNC, LZ4, memory management).

A successful compile does not prove that the kernel boots or that all phone hardware works. Runtime testing on beryllium is required before a flashable release.

## References

- [SynThink 5.4 project](https://github.com/synarwars/SynThink-Kernel)
- [SynThink 5.4 Test release](https://github.com/synarwars/SynThink-Kernel/releases/tag/Test)
- [POCO F1 Linux 5.10 source branch](https://github.com/pundiramit/linux/tree/beryllium-android-5.10)
- [Neutron Clang catalogue](https://github.com/Neutron-Toolchains/clang-build-catalogue)
- [Neutron AntMan](https://github.com/Neutron-Toolchains/antman)
- [AnyKernel3](https://github.com/osm0sis/AnyKernel3)
