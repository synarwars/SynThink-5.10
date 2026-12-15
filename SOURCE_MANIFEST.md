# SynThink 5.10 source manifest

This file is the source-of-truth for the external source trees pinned by this
repository. Update a pin only after reviewing the upstream diff and validating
compatibility with POCO F1 (beryllium).

## Kernel source

- Repository: https://github.com/pundiramit/linux
- Branch at selection: `beryllium-android-5.10`
- Pinned commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Kernel version: Linux 5.10 (verified from the upstream Makefile during CI)
- Defconfig: `arch/arm64/configs/beryllium_defconfig`
- Device tree: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`
- Integration: Git submodule at `kernel/`

## AnyKernel3 source

- Repository: https://github.com/osm0sis/AnyKernel3
- Pinned commit: `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`
- Integration: Git submodule at `packaging/AnyKernel3/`
- Device-specific SynThink notes/template: `packaging/anykernel3/`

The upstream AnyKernel3 source is a template dependency, not an approved
flashable SynThink release. The device installer still requires independent
validation of boot image format, partition path, DTB/DTBO handling, ramdisk
preservation, and recovery behavior on physical beryllium hardware.

## Toolchain

- Distribution: Neutron Clang via Neutron AntMan
- Clang release selector: `06092026`
- Catalogue record: https://github.com/Neutron-Toolchains/clang-build-catalogue/blob/main/06092026-info.txt
- Catalogue Clang version: `24.0.0git`
- LLVM project commit recorded by catalogue: `f42c87ba2c70219b1f4ad1f031a5b6a1ea6603fb`
- AntMan script commit: `0b32c45e3ad83a953b4bc3fd2feb4ad3cc87c1e8`
- Host OS target: Ubuntu 22.04; AntMan glibc compatibility patch is applied by the setup script.
- Cross compiler packages: Ubuntu AArch64 and ARM EABI GCC packages; versions are printed in CI.

## Build contract

- `ARCH=arm64`
- `CC=clang`, `LD=ld.lld`, `LLVM_IAS=1`; host tools use GCC to avoid passing LLVM-only flags to host compilation.
- `LLVM_IAS=1` (kept explicit; assembler compatibility must be checked by the build)
- `CROSS_COMPILE=aarch64-linux-gnu-`
- `CROSS_COMPILE_COMPAT=arm-linux-gnueabi-`
- Historical full-image baseline: Build #26 produced `Image.gz` + DTB (separate, immutable baseline).\n- Current structural staging target: `vmlinux dtbs`; the current build script does not build modules or Image.gz.\n- Staging workflow is manual-dispatch only and its build script/workflow does not assert or copy Image.gz.
- Build output is not considered boot-tested until a physical POCO F1 test passes.

## Source checkout

Use recursive submodule checkout:

```sh
git clone --recurse-submodules https://github.com/synarwars/SynThink-5.10.git
git submodule status --recursive
```

The Git submodule entries pin exact commits. The branch names above are
descriptive provenance; CI must build the pinned gitlink commits rather than
tracking a moving branch head.


## Latest verified compile checkpoint

- Build #165 is the latest completed full compile validation of the main branch: `vmlinux` + Beryllium DTB, config, diagnostics and checksums all passed. It does not build `Image.gz` and is not a physical boot test.
- Source audit #339 passed on the staging branch: pinned Linux 5.10.3 source completeness, GPU/Android ABI inventory, structure audit, AnyKernel3 source integrity, script syntax and patch dry-run.

- Build #165: https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226
- Kernel submodule commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Result: SUCCESS; `vmlinux`, DTB, resolved config, module inventory and SHA256 manifest.
- This is a compile checkpoint, not a physical boot result. The exact Arrosos13 vendor ABI/board closure is tracked in `docs/ARROSOS13_BOOT_CRITICAL_CLOSURE.md`.
