# SynThink 5.10 bring-up status — beryllium

Updated: 2026-12-15

## Objective

Build a Linux 5.10 kernel for POCO F1 (Qualcomm SDM845 / beryllium) intended to boot with the Android 13 ArrowOS ROM environment whose existing kernel baseline is Linux 4.9. The exact ROM image and vendor contents must be audited before asserting compatibility.

## Current source and device evidence

- Kernel source repository: https://github.com/pundiramit/linux
- Source ref: `beryllium-android-5.10`
- Last observed source commit from failed run: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Target defconfig: `arch/arm64/configs/beryllium_defconfig`
- Device tree: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`
- The source defconfig includes Qualcomm, Android, MSM DRM, SDM845 GPU clock, EXT4, EXT4 security, F2FS, device mapper, dm-verity, dm-crypt, filesystem encryption, filesystem verity, SELinux, Binder, Ashmem, ION, USB gadget/configfs, Type-C, sound, Bluetooth and Qualcomm IPC options.
- The device tree identifies the board as `Xiaomi Pocophone F1` and `xiaomi,beryllium`.

## Latest Actions failure diagnosis — Run #31

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49656162543

Completed successfully:
- Checkout SynThink build framework.
- Install host dependencies.
- Download and verify pinned Neutron Clang release `06092026`.
- Apply Neutron glibc compatibility patch; Clang 24 and LLD 24 execute and report versions.
- Checkout the Linux 5.10 beryllium source branch and validate the Makefile version, defconfig and device-tree paths.

Failure:
- The kernel build stopped while compiling `scripts/basic/fixdep`.
- Exact log: `HOSTCC scripts/basic/fixdep`, then `Segmentation fault (core dumped)`, exit 139.
- The target-kernel compilation did not begin; no vmlinux, modules or DTB build success is claimed.

Root cause identified from Kbuild tool selection:
- `LLVM=1` selects LLVM tools for host utilities too, including `HOSTCC=clang`, `HOSTCXX=clang++`, `HOSTLD=ld.lld` and `HOSTAR=llvm-ar`.
- The failing utility is a host executable, not ARM64 target code. The build log confirms Neutron's patched Clang toolchain is operational for version reporting, but the host Clang invocation crashes when building fixdep.
- The target compiler and host compiler are separate roles. Keep Neutron Clang/LLD for ARM64 target objects, but explicitly use runner GCC/G++, GNU ld and GNU ar for host tools.

Fix committed:
- Add a native GCC smoke test before invoking Kbuild.
- Explicitly pass `HOSTCC=gcc HOSTCXX=g++ HOSTLD=ld HOSTAR=ar` while retaining `CC=clang LD=ld.lld LLVM=1 LLVM_IAS=1` for the target.
- Enable `V=1` during kernel build to retain detailed command lines if another failure occurs.
- This is a build-system correction, not a kernel source or driver patch.

## Current staged gates

1. Build infrastructure: native host compiler smoke test, host/target toolchain separation, toolchain integrity.
2. Kernel structure: compile `vmlinux`, modules and beryllium DTBs; verify config and outputs.
3. ROM audit: inspect the exact ArrowOS ZIP/boot image, fstab, vendor modules, firmware, system filesystem, encryption and AVB flow.
4. Compatibility: reconcile kernel 5.10 device tree and required drivers against the ROM's 4.9 vendor environment. Do not assume Linux 4.9 vendor module ABI compatibility.
5. Boot packaging: only after the above, determine boot image header, ramdisk preservation, DTB/DTBO placement and recovery install behavior.
6. Device test: boot with a recoverable backup and validate storage/mount, encryption, display, touch, radio, Wi-Fi, Bluetooth, audio, USB and sensors.

## ROM audit

- Release: https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13
- Asset: `source-romarrow13.zip`
- Published SHA-256: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`
- Audit workflow: `.github/workflows/audit-arrowos-rom.yml`
- Audit script: `tools/rom-audit/audit_rom.py`
- Audit result: pending; no fstab, boot image or vendor compatibility claim is made until the workflow artifact is inspected.

## Explicitly deferred

- `Image.gz` generation and flashable ZIP packaging.
- Optional feature ports until the base kernel structure and boot path are verified.

## Safety / truth status

No successful kernel build or physical-device boot is claimed yet. A workflow green check is not proof of runtime compatibility.
