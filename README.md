# SynThink Kernel 5.10 — POCO F1 (beryllium)

This repository is the Linux 5.10 development line for Xiaomi POCO F1 / beryllium (Qualcomm SDM845).

## Target and compatibility goal

The target is to bring up this Linux 5.10 kernel on the POCO F1 while retaining compatibility with the Android 13 ArrowOS userspace/vendor environment currently shipped with a Linux 4.9-based ROM. This is a kernel replacement project, not a claim that a 5.10 kernel is ABI-compatible with arbitrary 4.9 vendor modules.

A successful compile is only the first gate. Before boot testing, the exact ROM boot image, vendor partition contents, kernel command line, DTB/DTBO arrangement, firmware and vendor module dependencies must be audited. Any 4.9-only vendor modules must be replaced, rebuilt for 5.10, or otherwise accounted for; the 4.9 module ABI must not be assumed compatible.

## Kernel source

- Base tree: [pundiramit/linux](https://github.com/pundiramit/linux)
- Device branch: `beryllium-android-5.10`
- Build target: `beryllium_defconfig`
- Device tree: `sdm845-xiaomi-beryllium.dtb`

The workflow checks the source version, device defconfig and beryllium device tree before compiling.

## Build framework

- Compiler: Neutron Clang, pinned by default to release `06092026` through AntMan.
- Target LLVM tools: Clang, LLD, LLVM AR/NM/OBJCOPY/OBJDUMP/STRIP.
- Host tools: Ubuntu runner GCC/G++ and GNU binutils for Kbuild utilities such as `scripts/basic/fixdep`.
- Cross tools: AArch64 and ARM 32-bit cross compilers.
- Build scripts: `.github/scripts/prepare-neutron-clang.sh` and `.github/scripts/build-beryllium.sh`.
- Build flags: `ARCH=arm64 LLVM=1 LLVM_IAS=1`, with explicit target `CC=clang`, `LD=ld.lld`, native `HOSTCC=gcc`, `HOSTCXX=g++`, `HOSTLD=ld`, `HOSTAR=ar`, `CROSS_COMPILE` and `CROSS_COMPILE_COMPAT`.
- Default parallelism: 2 jobs in Actions to keep memory pressure predictable; can be overridden with `JOBS`.

The first build gate compiles `vmlinux`, modules and DTBs. `Image.gz` is deliberately deferred until the kernel structure and compatibility checks are complete.

## Storage and Android configuration gate

The first defconfig gate requires Qualcomm SDM845, Android support, MSM DRM/GPU clock support, EXT4, EXT4 security, device mapper, dm-verity, dm-crypt and overlayfs. These are configuration checks only; they do not prove that the ROM's actual system partition layout, encryption scheme, AVB chain or mount flow is compatible.

## AnyKernel3 packaging scaffold

The device-specific template is in `packaging/anykernel3/`. It is deliberately not wired into a release ZIP yet.

Before enabling a flashable ZIP, verify the actual boot partition path, recovery behavior, boot image header/version, ramdisk preservation, DTB/DTBO placement, AVB/vbmeta behavior and device guard on the target POCO F1 ROM. The template is not a flashable release and must not be installed as-is.

## Bring-up and release gates

- [x] Select a device-specific Linux 5.10 source branch.
- [x] Add a pinned Neutron Clang/LLVM build toolchain.
- [x] Separate toolchain preparation and kernel build scripts.
- [x] Add an AnyKernel3 device-specific packaging scaffold.
- [x] Fix same-step toolchain environment propagation in GitHub Actions.
- [x] Fix Kbuild host-tool compiler selection: keep Neutron Clang for ARM64 target code and use runner GCC/G++/GNU binutils for host utilities.
- [x] Add a host compiler smoke test before Kbuild.
- [x] Defer `Image.gz` while compiling kernel core, modules and DTBs.
- [ ] Complete a successful kernel-core build with the pinned toolchain.
- [ ] Audit the exact ArrowOS 13 boot image, vendor modules, fstab, firmware and partition/filesystem layout.
- [ ] Compare the 5.10 device tree and boot requirements against the ROM's 4.9 baseline.
- [ ] Verify boot image layout, DTB handling, recovery installer and AVB behavior.
- [ ] Validate boot on physical POCO F1 before claiming safe boot.
- [ ] Validate display, touch, storage, encryption, modem, Wi-Fi, Bluetooth, audio, USB and sensors.
- [ ] Port and validate optional SynThink features individually.

A successful compile does not prove that the kernel boots or that all phone hardware works. Runtime testing on beryllium is required before a flashable release.

## References

- [SynThink 5.4 project](https://github.com/synarwars/SynThink-Kernel)
- [SynThink 5.4 Test release](https://github.com/synarwars/SynThink-Kernel/releases/tag/Test)
- [POCO F1 Linux 5.10 source branch](https://github.com/pundiramit/linux/tree/beryllium-android-5.10)
- [Linux 5.10 Kbuild LLVM documentation](https://www.kernel.org/doc/html/v5.10/kbuild/llvm.html)
- [Neutron Clang catalogue](https://github.com/Neutron-Toolchains/clang-build-catalogue)
- [Neutron AntMan](https://github.com/Neutron-Toolchains/antman)
- [AnyKernel3](https://github.com/osm0sis/AnyKernel3)
