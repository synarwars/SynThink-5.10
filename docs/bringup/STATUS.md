# SynThink 5.10 bring-up status — beryllium

Updated: 2026-12-15

## Objective

Build a Linux 5.10 kernel for POCO F1 (Qualcomm SDM845 / beryllium) intended to boot with the Android 13 ArrowOS ROM environment whose existing kernel baseline is Linux 4.9. The exact ROM image and vendor contents must be audited before asserting compatibility.

## Current evidence

- Kernel source repository: https://github.com/pundiramit/linux
- Source ref: `beryllium-android-5.10`
- Target defconfig: `arch/arm64/configs/beryllium_defconfig`
- Device tree: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`
- The source defconfig includes Qualcomm, Android, MSM DRM, SDM845 GPU clock, EXT4, EXT4 security, device mapper, dm-verity, dm-crypt and overlayfs options.
- The device tree identifies the board as `Xiaomi Pocophone F1` and `xiaomi,beryllium`.

## Latest Actions failure diagnosis

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49600987980

The Neutron Clang archive downloaded and passed integrity verification; Clang 24 and LLD 24 were found, and the glibc compatibility patch completed. The workflow then failed because `TOOLCHAIN_BIN` was read in the same step that populated it through `GITHUB_ENV`. GitHub Actions applies `GITHUB_ENV` to subsequent steps, not the current shell. Kernel source checkout and compilation were skipped.

The build script also contained malformed, duplicated trailing shell fragments and incomplete grep expressions. It is replaced with a clean script that validates required config symbols and compiles `vmlinux`, modules and DTBs. `Image.gz` is intentionally not built in this phase.

## Current staged gates

1. Build infrastructure: fix same-step toolchain path resolution; syntax-check scripts.
2. Kernel structure: compile `vmlinux`, modules and beryllium DTBs; verify config and outputs.
3. ROM audit: inspect the exact ArrowOS ZIP/boot image, fstab, vendor modules, firmware, system filesystem, encryption and AVB flow.
4. Compatibility: reconcile kernel 5.10 device tree and required drivers against the ROM's 4.9 vendor environment. Do not assume Linux 4.9 vendor module ABI compatibility.
5. Boot packaging: only after the above, determine boot image header, ramdisk preservation, DTB/DTBO placement and recovery install behavior.
6. Device test: boot with a recoverable backup and validate storage/mount, encryption, display, touch, radio, Wi-Fi, Bluetooth, audio, USB and sensors.

## Explicitly deferred

- `Image.gz` generation and flashable ZIP packaging.
- Optional feature ports until the base kernel structure and boot path are verified.

## Safety / truth status

No successful kernel build or physical-device boot is claimed yet. A workflow green check is not proof of runtime compatibility.
