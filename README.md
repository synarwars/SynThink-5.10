# SynThink Kernel 5.10 — POCO F1 (beryllium)

This repository is the Linux 5.10 development line for Xiaomi POCO F1 /
beryllium (Qualcomm Snapdragon 845). The project is source-first: the pinned
kernel source and complete AnyKernel3 template are checked out as Git
submodules before any build is allowed.

## Full source trees

### Linux kernel

- Upstream: https://github.com/pundiramit/linux
- Selected device branch: `beryllium-android-5.10`
- **Pinned commit:** `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Submodule path: `kernel/`
- Kernel target: `beryllium_defconfig`
- Device tree: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`

### AnyKernel3

- Upstream: https://github.com/osm0sis/AnyKernel3
- **Pinned commit:** `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`
- Complete installer source path: `packaging/AnyKernel3/`
- Device-specific SynThink notes/template: `packaging/anykernel3/`

The AnyKernel3 upstream tree includes the installer entry point, update-binary,
core installer functions, tools, and license. The SynThink device template is
not a release ZIP and must not be flashed as-is. Boot partition, image header,
DTB/DTBO, ramdisk preservation, and recovery behavior still require hardware
validation on beryllium.

## Required checkout

Always initialize submodules recursively so the full source trees are present:

```sh
git clone --recurse-submodules https://github.com/synarwars/SynThink-5.10.git
cd SynThink-5.10
git submodule status --recursive
```

The exact commit IDs are pinned in the gitlinks and documented in
`SOURCE_MANIFEST.md`. The branch names are provenance only; builds must use
the pinned commits, not moving upstream branch heads.

## Toolchain

- Compiler distribution: Neutron Clang via Neutron AntMan.
- Neutron Clang release selector: `06092026`.
- Catalogue record: https://github.com/Neutron-Toolchains/clang-build-catalogue/blob/main/06092026-info.txt
- Catalogue version: Clang `24.0.0git`.
- LLVM project commit recorded in catalogue:
  `f42c87ba2c70219b1f4ad1f031a5b6a1ea6603fb`.
- AntMan script pinned to commit:
  `0b32c45e3ad83a953b4bc3fd2feb4ad3cc87c1e8`.
- Host: Ubuntu 22.04; AntMan applies the Neutron glibc compatibility patch.
- Cross tools: `aarch64-linux-gnu-` and `arm-linux-gnueabi-` GCC packages.
- Required LLVM programs: Clang, LLD, LLVM AR, NM, OBJCOPY, OBJDUMP, STRIP.

Build flags:

- `ARCH=arm64`
- `LLVM_IAS=1` (without global `LLVM=1`, so host GCC does not receive Clang-only flags)
- Explicit LLVM target utilities: `llvm-ar`, `llvm-nm`, `llvm-objcopy`, `llvm-objdump`, `llvm-readelf`, `llvm-strip`
- `HOSTCC=gcc` for host build utilities; `CC=clang` for ARM64 kernel objects
- A small upstream KVM relocation patch is applied from `patches/` before build; the kernel submodule remains pinned and unchanged
- `LD=ld.lld`
- `CROSS_COMPILE=aarch64-linux-gnu-`
- `CROSS_COMPILE_COMPAT=arm-linux-gnueabi-`

Neutron release metadata lists a newer host glibc requirement than Ubuntu
22.04. The compatibility patch is therefore an explicit setup step. Do not
change the release selector without updating the source manifest and validating
the new compiler and linker.

## Source-first validation

The **Audit SynThink 5.10 full source tree** workflow checks:

1. Kernel submodule commit and Linux 5.10 version.
2. Required kernel source directories, beryllium defconfig, and device tree.
3. Complete AnyKernel3 installer files and pinned commit.
4. Shell syntax of the build scripts.
5. Source manifest consistency and submodule status.
6. ROM release and firmware audit scripts, boot-image parsing, DTB comparison and GPU source ABI audit.

This audit does not compile the kernel. The build workflow currently runs on
selected staging-branch changes and can also be started with `workflow_dispatch`.
A source audit passing is not evidence that compilation or boot testing passed.

## Full kernel structure before image generation

The project now tracks a separate structural completeness gate in [docs/KERNEL_STRUCTURE_COMPLETENESS.md](docs/KERNEL_STRUCTURE_COMPLETENESS.md). This covers ARM64/SDM845 core, Beryllium board identity, reserved memory, UFS/ext4/device mapper, PMIC/clocks/regulators/interconnect, SMMU/DMA-BUF, Android Binder/ashmem, graphics ABI, input, USB, thermal/power, connectivity, audio and camera/media dependencies. A static source/config/DTS audit is added to source CI. Passing this inventory does not prove driver probe or physical boot.

**Image.gz and repackaging are intentionally deferred** until board revision/DTB selection, reserved-memory map, boot-critical UFS/ext4 path, Android core ABI and GPU/vendor ABI blockers have evidence-backed resolutions. The current DRM/MSM path must not be treated as an automatic KGSL/SDE replacement for Arrosos13 proprietary userspace.

## Build output stage (after source audit)

The build workflow configures the pinned source with
`beryllium_defconfig` and targets:

- `Image.gz`
- `sdm845-xiaomi-beryllium.dtb`
- `kernel.config`
- `source-commit.txt`
- `SHA256SUMS`

The workflow uploads diagnostics even if compilation fails. A successful
compile is not proof of boot safety; physical POCO F1 testing is required
before a flashable release is approved.

## Android ROM and filesystem compatibility targets

The target is to make the Linux 5.10 beryllium kernel bootable with POCO F1
ROMs that currently ship a Linux 4.9 kernel. This is a compatibility target,
not an assumption that every 4.9 ROM will work unchanged. Arrosos13 has now been statically audited: its boot ramdisks declare ext4 first-stage mounts for system, system_ext and vendor; its reconstructed system/vendor payloads are ext4. Its boot candidates use Android boot v1. See `docs/BOOT_CHAIN_BRINGUP.md` and `docs/VENDOR_ABI_AUDIT.md`. Each ROM still needs validation of its vendor interface, ramdisk/first-stage init, fstab, DTB/DTBO, boot image format, and required vendor modules.

Filesystem and partition targets are tracked separately:

- ext4: currently enabled in the pinned beryllium defconfig.
- EROFS: source support exists in this kernel tree, but it is not currently
  enabled in the pinned defconfig; it must be enabled and tested.
- Dynamic partitions: require the appropriate device-mapper targets and
  Android first-stage mount/LP metadata integration; `CONFIG_BLK_DEV_DM` alone
  is not sufficient proof.
- F2FS: currently enabled in the pinned defconfig; retain and test it.

After a clean baseline build, add and validate missing filesystem/device-mapper
options as a separate config change. Do not combine that with unrelated
performance tuning.

## Feature integration sequence after baseline boot

1. Complete and boot-test the baseline kernel.
2. Enable and validate EROFS and the device-mapper targets required by the
   intended dynamic-partition ROMs.
3. Validate Android boot integration and ROM/vendor compatibility per ROM.
4. Audit and integrate CPU frequency/idle, thermal framework and Qualcomm
   thermal sensors, GPU/KGSL and devfreq support using the existing SDM845
   drivers before adding tuning interfaces.
5. Add optional userspace-facing controls/modules only after the kernel-side
   interfaces are stable. Thermal safeguards and stock safety limits must be
   preserved; no aggressive OC/UV defaults.

## Directory policy

Every project-owned directory must contain a functional source/configuration
file or a README explaining its purpose and population process. Full upstream
kernel and AnyKernel3 trees remain pinned recursive submodules; they are not
replaced by empty placeholder directories. Generated build outputs belong in
CI artifacts or ignored output directories, not committed binaries.

## Project directories

- `.github/scripts/`: pinned toolchain setup and beryllium build/diagnostic scripts.
- `patches/`: minimal, documented upstream backports applied to the pinned kernel at build time.
- `.github/workflows/`: source completeness, ROM release, firmware and boot compatibility audit workflows plus kernel build workflow.
- `kernel/`: complete Linux 5.10 source submodule; keep its commit pinned.
- `packaging/AnyKernel3/`: complete upstream AnyKernel3 submodule.
- `packaging/anykernel3/`: SynThink's beryllium-specific installer overlay and notes.
- `config/`: configuration policy; the pinned beryllium defconfig remains authoritative.
- `docs/`: development status, ROM Linux 4.9 compatibility, boot-chain bring-up, vendor ABI audit and SDM845 platform roadmap.
- `roms/`: per-ROM Linux 4.9 compatibility profiles, Arrosos13 ROM evidence and POCO F1 firmware audit profile.
- `tests/`: reproducible build, ext4 mount and physical-device validation records.

Do not create empty feature directories or duplicate upstream source trees.
Populate new directories with working code or a clear README before treating
them as part of the project structure.

## Current completion gates

- [x] Select and pin the beryllium Linux 5.10 source commit.
- [x] Add the kernel source as a recursive submodule.
- [x] Add the complete upstream AnyKernel3 source as a recursive submodule.
- [x] Pin Neutron Clang release selector and AntMan script commit.
- [x] Separate source audit from kernel build workflow.
- [x] Repair the malformed build script structure.
- [x] Run and pass the source completeness audit on GitHub Actions (run #7; 70,770 tracked kernel files).
- [x] Resolve host `fixdep` compiler flag failure; host GCC now builds utilities and config generation completes.
- [x] Confirm Build #20 generated config retains `CONFIG_EXT4_FS=y` for the first system-filesystem baseline.
- [x] Resolve KVM `hyp_panic` relocation at final link using the upstream arm64 assembly fix (Build #26).
- [x] Produce and inspect Image.gz and beryllium DTB (Build #26 artifact; checksums verified).
- [x] Audit Arrosos13 release ZIP and reconstruct system/system_ext/vendor payloads; all three identified as ext4.
- [x] Audit both Arrosos13 POCO F1 firmware ZIPs (download, SHA-256, CRC and updater targets).
- [x] Parse Arrosos13 boot v1 headers, extract ramdisks and compare appended Beryllium DTBs against Build #26 by MSM/board IDs.
- [ ] Complete vendor module inventory and Android KGSL/SDE/DRM userspace ABI compatibility.
- [ ] Complete structural source, config and DTB dependency audit before resuming Image.gz generation.
- [ ] Validate system ext4 boot on a physical POCO F1 running the target Linux 4.9 ROM (not yet tested).
- [ ] Validate AnyKernel3 boot image handling on device/recovery.
- [ ] Boot-test on physical POCO F1 before claiming safe boot (not yet tested).
- [ ] Port and validate additional kernel features individually.

## References

- SynThink 5.4: https://github.com/synarwars/SynThink-Kernel
- Linux 5.10 beryllium source: https://github.com/pundiramit/linux/tree/beryllium-android-5.10
- Neutron Clang catalogue: https://github.com/Neutron-Toolchains/clang-build-catalogue
- Neutron AntMan: https://github.com/Neutron-Toolchains/antman
- AnyKernel3: https://github.com/osm0sis/AnyKernel3


## Latest verified milestone — 2026-12-15

- Source audit #23 passed: [run 49617678215](https://github.com/synarwars/SynThink-5.10/actions/runs/49617678215).
- Linux 5.10 beryllium Build #26 passed: [run 49617678203](https://github.com/synarwars/SynThink-5.10/actions/runs/49617678203).
- Commit: `26040e473efb18c7c635b990f8a4dfa6be2d9fac`.
- Artifact ID `16917322539` contains Image.gz, beryllium DTB, generated config and build log. Checksums were verified.
- Baseline has `CONFIG_EXT4_FS=y`; EROFS is intentionally disabled.

**This is BUILD PASS, not BOOT PASS.** The next stage is to identify and audit
an exact POCO F1 ROM/build that currently ships Linux 4.9, then validate its
system-ext4 fstab, first-stage init, boot image/ramdisk, DTB/DTBO and vendor
module requirements. Do not enable later filesystem or tuning features before
this ROM-specific boot path is established.


## User-supplied ROM reference

The active target is the [Arrosos13 release](https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13), whose full `source-romarrow13.zip` asset has been downloaded and audited by CI. The smaller 34.7 MB user-uploaded `arrowos.zip` was also inspected; it is a separate evidence bundle and is not the full ROM payload. See [the Arrosos13 ROM profile](roms/arrowos13-release-2026-12-15/README.md), [firmware profile](roms/beryllium-firmware-Arrosos13/README.md), [boot-chain bring-up](docs/BOOT_CHAIN_BRINGUP.md), and [vendor ABI audit](docs/VENDOR_ABI_AUDIT.md), and [KGSL/SDE backport plan](docs/KGSL_BACKPORT_PLAN.md) and [KGSL dependency matrix](docs/KGSL_DEPENDENCY_MATRIX.md).

The verified ROM path uses ext4 first-stage mounts for system, system_ext and vendor. Build #26 compiles, and the static boot/DTB audit passes, but the 5.10 GPU/display driver path (DRM/DPU) differs from the ROM's Android KGSL/SDE interface. Vendor module inventory and actual device board revision still need confirmation. No flashable test image or physical boot success is claimed. The primary goal remains booting this Linux 5.10 kernel in the POCO F1 ROM environment currently using Linux 4.9, starting with system ext4.
