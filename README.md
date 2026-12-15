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
- Target LLVM tools: Clang, LLD, LLVM AR/NM/OBJCOPY/OBJDUMP/READELF/STRIP.
- Host tools: Ubuntu runner GCC/G++ and GNU ld/ar for Kbuild utilities such as `scripts/basic/fixdep`.
- Cross tools: AArch64 and ARM 32-bit cross compilers.
- Build scripts: `.github/scripts/prepare-neutron-clang.sh` and `.github/scripts/build-beryllium.sh`.
- Build flags: explicit target `CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump READELF=llvm-readelf STRIP=llvm-strip LLVM_IAS=1`; native host `HOSTCC=gcc HOSTCXX=g++ HOSTLD=ld HOSTAR=ar`; and explicit `CROSS_COMPILE` / `CROSS_COMPILE_COMPAT`.
- `LLVM=1` is deliberately not set: Linux 5.10 adds Clang-only `-fuse-ld=lld --rtlib=compiler-rt` host-linker flags whenever that umbrella switch is enabled, even if HOSTCC is overridden.
- Default parallelism: 2 jobs in Actions to keep memory pressure predictable; can be overridden with `JOBS`.

The current expanded baseline gate compiles `vmlinux`, the modules target and the existing MP v2.1 Beryllium DTB. Build #155 (run `49668538969`, commit `ba29b254d5b2db6b46fd90877315add32498e33c`) completed successfully through all 10 job steps, including final output/checksum verification. This still covers one DTB only and does not prove physical boot or full hardware support. `Image.gz` is deliberately deferred until the kernel structure and compatibility checks are complete.

## ROM baseline: ArrowOS 13

The `Arrosos13` release asset `source-romarrow13.zip` has been downloaded and SHA-256 verified by the audit workflow. Current boot-image findings:

- Android boot image v1, 4096-byte page size.
- The embedded kernel identifies itself as Linux `4.9.337-Etude-Op.13-No.2-g7c7048d2`.
- The ramdisk contains `fstab.qcom`.
- System, system_ext and vendor are EXT4 first-stage mounts.
- Userdata is configured for EXT4 or F2FS with file-based encryption (ICE).
- Cache is EXT4 or F2FS; persist and DSP are EXT4; modem and Bluetooth firmware partitions are VFAT.
- The kernel payload has multiple appended Qualcomm SDM845 DTBs, including Beryllium board variants.
- `vbmeta.img` is present and begins with AVB0.
- No standalone `dtbo.img` or `vendor_boot.img` was present at the ROM ZIP top level.

These findings define the compatibility audit; they do not yet prove the Linux 5.10 DTB set, vendor drivers or AVB boot path are compatible. Inspect the generated ROM audit artifact for exact DTB board labels, fstab rows, image hashes and boot metadata.

## Storage and Android configuration gate

The first defconfig gate requires Qualcomm SDM845, Android support, MSM DRM/GPU clock support, EXT4, EXT4 security, device mapper, dm-verity, dm-crypt and overlayfs. The ROM audit additionally requires checking F2FS, VFAT, filesystem encryption/ICE, SELinux, Binder, ION/Ashmem, Qualcomm IPC, firmware and device-specific storage drivers. These are configuration checks only; they do not prove that the ROM's actual encryption, AVB chain or mount flow is compatible.

## AnyKernel3 packaging scaffold

The device-specific template is in `packaging/anykernel3/`. It is deliberately not wired into a release ZIP yet.

Before enabling a flashable ZIP, verify the actual boot partition path, recovery behavior, boot image header/version, ramdisk preservation, DTB/DTBO placement, AVB/vbmeta behavior and device guard on the target POCO F1 ROM. The template is not a flashable release and must not be installed as-is.

## Bring-up and release gates

- [Whole-kernel integration master audit](docs/bringup/SYSTEM_INTEGRATION_MASTER_AUDIT.md) — verified baseline and remaining subsystem gaps.
- [x] Select a device-specific Linux 5.10 source branch.
- [x] Add a pinned Neutron Clang/LLVM build toolchain.
- [x] Separate toolchain preparation and kernel build scripts.
- [x] Add an AnyKernel3 device-specific packaging scaffold.
- [x] Fix same-step toolchain environment propagation in GitHub Actions.
- [x] Diagnose host compiler crash in `scripts/basic/fixdep`.
- [x] Remove `LLVM=1` umbrella switch and select LLVM target tools explicitly to avoid Clang-only host linker flags.
- [x] Add host GCC smoke test and explicit host/target compiler separation.
- [x] Audit ArrowOS 13 boot image, ramdisk fstab, AVB header and appended DTB table.
- [x] Complete expanded baseline kernel-core build, modules target and existing MP v2.1 Beryllium DTB with pinned toolchain, BFQ/scheduler/cgroup checks and NT36672A OF-binding patch (run #155, all 10 job steps and final checks passed).\n- [ ] Expand DTB build from the existing MP v2.1 target to all five ArrowOS Beryllium board revisions.
- [ ] Compare all appended ArrowOS Beryllium DTB variants against the Linux 5.10 device tree and board IDs.
- [x] Audit system, system_ext and vendor EXT4 images, VINTF/init/SELinux metadata, vendor module paths and firmware inventories (ROM audit #46 passed).\n- [ ] Finish AVB/vbmeta behavior and firmware validation against the separate modem/Bluetooth firmware partitions.
- [ ] Verify boot image layout, DTB handling, recovery installer and AVB behavior.
- [ ] Validate boot on physical POCO F1 before claiming safe boot.
- [ ] Validate display, touch, storage, encryption, modem, Wi-Fi, Bluetooth, audio, USB and sensors.
- [ ] Port and validate optional SynThink features individually.

A successful compile does not prove that the kernel boots or that all phone hardware works. Runtime testing on beryllium is required before a flashable release.

## Device-source patches

- Beryllium NT36672A touchscreen OF-match correction: `.github/patches/beryllium/0001-nt36xxx-add-nt36672a-compatible.patch` (mirrored under `patches/beryllium/`). The patch was applied in the build path and the resulting kernel/DTB compile plus output verification passed in run #155. This OF alias alone does not port the ROM's vendor regulator, pinctrl, firmware or FocalTech behavior.

## Root compatibility plan

Magisk boot-ramdisk preservation, AVB checks, and BakaSU/KernelSU non-GKI integration constraints are tracked in [docs/ROOT_COMPATIBILITY.md](docs/ROOT_COMPATIBILITY.md). BakaSU v4.2.0-rc3 is pinned and audited in [docs/BAKASU_INTEGRATION.md](docs/BAKASU_INTEGRATION.md), but its kernel sources are not yet integrated and root runtime validation is not claimed.

## Touchscreen and panel backport plan

The two-variant Tianma/Novatek and EBBG/FocalTech driver, DTS, panel power-sequencing and validation plan is tracked in [docs/TOUCHSCREEN_BACKPORT_PLAN.md](docs/TOUCHSCREEN_BACKPORT_PLAN.md). This is a source port plan; EBBG/FT8719 is not yet implemented or validated in the selected 5.10 branch.

## ArrowOS 13 ROM compatibility audit\n\nThe ROM extraction/audit workflow passed (run #33). The detailed report records the five Beryllium DTB variants, both legacy NVT/FocalTech touch nodes, four panel alternatives, GPU firmware, absence of separate vendor kernel modules in audited module paths, and the LMKD/zram/cgroup contract: [docs/ARROWOS13_ROM_COMPATIBILITY.md](docs/ARROWOS13_ROM_COMPATIBILITY.md).\n\n## Beryllium all-board DTB support

The final target is five board-revision DTBs (P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1), plus correct Tianma/EBBG panel and NVT/FTS selection. The current 5.10 DTS is MP v2.1 only; the remaining variants are being ported and are not yet built. See [five-variant DTB matrix](docs/bringup/BERYLLIUM_DTB_MATRIX.md).

## Detailed bring-up audit

The current subsystem status, source-level findings (upstream 5.10.3 baseline, Tianma/Novatek DTS state, missing EBBG/FT8719 integration, UFS path and remaining compatibility risks) are tracked in [docs/BERYLLIUM_BRINGUP_AUDIT.md](docs/BERYLLIUM_BRINGUP_AUDIT.md). This audit distinguishes source/config presence from successful builds and runtime-verified functionality.


## Current engineering status and subsystem matrices

- [Bring-up status and latest CI runs](docs/bringup/STATUS.md)
- [Boot compatibility matrix](docs/bringup/BOOT_COMPATIBILITY.md)
- [Vendor HAL ↔ kernel driver matrix](docs/bringup/VENDOR_HAL_DRIVER_MATRIX.md)
- [Touchscreen/display port plan](docs/bringup/INPUT_DISPLAY_PORTING.md)
- [Scheduler/UCLAMP compatibility plan](docs/bringup/SCHEDULER_COMPATIBILITY.md)
- [Touchscreen source port details](docs/bringup/TOUCHSCREEN_PORT_PLAN.md)
- [POCO F1 board/panel ID collection](docs/bringup/DEVICE_ID_COLLECTION.md)

## References

- [SynThink 5.4 project](https://github.com/synarwars/SynThink-Kernel)
- [SynThink 5.4 Test release](https://github.com/synarwars/SynThink-Kernel/releases/tag/Test)
- [POCO F1 Linux 5.10 source branch](https://github.com/pundiramit/linux/tree/beryllium-android-5.10)
- [Linux 5.10 Kbuild LLVM documentation](https://www.kernel.org/doc/html/v5.10/kbuild/llvm.html)
- [Neutron Clang catalogue](https://github.com/Neutron-Toolchains/clang-build-catalogue)
- [Neutron AntMan](https://github.com/Neutron-Toolchains/antman)
- [AnyKernel3](https://github.com/osm0sis/AnyKernel3)


## Legacy Beryllium driver references

For the ArrowOS-era Linux 4.9.337 vendor ABI, the audit now pins [Aozora Beryllium v10](https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/49ad7e7fe816d44bc99f6cacd21c142e79e04e66) at commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`. For intermediate Linux 5.4 API comparisons, [Akedore NEO](https://github.com/umrsrn1318/akedore-neo/tree/435c610eeec8938f69134a63e7723fdb9c8fe6ed) is pinned at `435c610eeec8938f69134a63e7723fdb9c8fe6ed`. These are porting references, not drop-in sources for Linux 5.10.


## Latest verified CI result and remaining gaps

Build #155 (run `49668538969`) completed successfully: `vmlinux`, the existing MP v2.1 DTB, Kconfig assertions, FDT header/size checks and SHA-256 verification all passed. The generated `vmlinux` is AArch64 ELF and the DTB is a valid FDT. Diagnostic artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49668538969/artifacts/16939898007.

Important scope limits:
- The build generated **zero loadable `.ko` files** (`modules.count=0`). The modules target passed, but selected drivers were built-in; do not interpret this as a tested module set.
- Only the existing MP v2.1 DTB was compiled. P0 v2, P0 v2.1, P1 v2.1 and P2 v2.1 remain unported/unbuilt.
- Magisk ramdisk compatibility is a boot-image/installer validation task. BakaSU v4.2.0-rc3 is pinned but not integrated; Manual Hook source call sites remain a blocker.
- NT36672A currently has only an OF-match correction. EBBG/FT8719, full NVT firmware/power/suspend behavior, KGSL/Adreno 630, camera/Spectra, IPA/RMNET, charging, thermal-zone policy and vendor HAL runtime compatibility remain incomplete.
- No physical boot test has been performed. This build is not a flashable release.


## Latest verified build — Build #157

Build #157 (run `49668790538`, commit `5d9c3819fad84bc1d0f5694ffc769d22d2185f7f`) also completed successfully. All 12 job steps passed, including the current BPF/BPF_JIT and cgroup-BPF config gates, `vmlinux`, the existing MP v2.1 DTB, FDT size validation, checksum verification and diagnostic artifact upload. Artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49668790538/artifacts/16940648694.

This supersedes Build #155 as the latest green build checkpoint. It still compiles only the MP v2.1 DTB, produces zero loadable `.ko` files, and does not include BakaSU, full NVT/FTS drivers, KGSL, camera_v2 or physical boot tests. ROM audit #48 is also complete; see [bring-up status](docs/bringup/STATUS.md) and [system matrix](docs/bringup/SYSTEM_BRINGUP_MATRIX.md).


## BakaSU Manual Hook source map

The exact v4.2.0-rc3 Manual Hook requirements have been mapped to the selected Linux 5.10.3 syscall paths. The map records required native/compat hooks and the remaining integration gates: [BakaSU 5.10 hook map](docs/bringup/BAKASU_5_10_HOOK_MAP.md). No BakaSU hook code is enabled yet.


## Thermal, CPU and memory-management audit

A source audit found that the shared SDM845 DTSI defines TSENS sensors and thermal zones, but the original Beryllium defconfig did not enable the Qualcomm TSENS driver. The build script now enables and checks TSENS and the Qualcomm CPUFreq hardware driver. This config change awaits the next CI run. MGLRU, LMKD/Simple LMK policy, schedtune, charger/battery interfaces and runtime thermal validation remain tracked in [thermal/CPU/memory audit](docs/bringup/THERMAL_CPU_MEMORY_AUDIT.md).


## USB and charging compatibility

A comparison against the ArrowOS-era Beryllium Linux 4.9.337 reference found that the selected 5.10 source does not yet contain the matching QPNP SMB2, Gen3 fuel-gauge, SMB1355 slave charger, QNOVO and Beryllium charger/battery DTS wiring. DWC3/Type-C config alone is not full charging support. See [USB/charging port audit](docs/bringup/USB_CHARGING_PORT_AUDIT.md).

## Thermal and DTB validation work in progress — 2026-12-15

The SDM845 DTSI has TSENS sensor nodes, thermal zones and cpufreq_hw domains. The original Beryllium defconfig omitted QCOM_TSENS, so the build framework now enables and checks QCOM_TSENS and ARM_QCOM_CPUFREQ_HW explicitly. Runs #161–#164 are still in progress at the latest poll; these config gates are not yet marked passed.

A reusable five-variant DTB identity validator is present, and the current MP v2.1 build path is being strengthened with an FDT identity check. This does not port the four missing board DTS files or validate hardware-content deltas. Preserve the Android lmkd/PSI/memcg/ZRAM contract; MGLRU, Simple LMK, schedtune and real stutter benchmarks remain open. Image.gz and physical boot remain deferred.


## ROM golden DTB and SoC revision checks

The extracted ArrowOS 13 golden FDTs are now compared against the compiled MP v2.1 DTB. The report records the five board hashes, the exact v2/v2.1 deltas, and boot-critical reserved-memory mismatches: [ROM golden DTB comparison](docs/bringup/ROM_GOLDEN_DTB_COMPARISON.md). The selected 5.10 GCC/SPMI/TLMM/PDC/SMMU match-table gaps are tracked separately in [SDM845 revision driver-match audit](docs/bringup/SDM845_REVISION_DRIVER_MATCH_AUDIT.md). These are open blockers, not completed ports.
