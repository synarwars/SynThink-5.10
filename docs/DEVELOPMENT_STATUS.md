# SynThink 5.10 Development Status

Last updated: 2026-12-15

## Primary objective

Boot Linux 5.10 on POCO F1 (beryllium) with ROMs that currently ship Linux
4.9. The first compatibility baseline is **system on ext4**. Do not enable
EROFS or expand dynamic-partition support until the ext4 baseline builds and
is ready for device testing.

## Pinned baseline

- Kernel: `pundiramit/linux`
- Commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Defconfig: `beryllium_defconfig`
- Device tree: `sdm845-xiaomi-beryllium.dts`
- Toolchain: Neutron Clang selector `06092026`, Clang `24.0.0git`
- Packaging source: AnyKernel3 pinned in `SOURCE_MANIFEST.md`

## CI history

| Build run | Result | Finding |
|---|---|---|
| #15 — 49600987980 | Failed | Workflow environment did not expose `TOOLCHAIN_BIN`; kernel configuration did not start. |
| #16 — 49603889950 | Failed | `scripts/basic/fixdep` stage ended with SIGSEGV / exit 139. |
| #17 — 49608592336 | Failed | Neutron Clang installation and a simple host executable probe passed, but make still failed at `HOSTCC scripts/basic/fixdep` with SIGSEGV / exit 139. |

Run #17 proves the generic host compiler probe is insufficient to isolate the
fixdep crash. It does **not** prove that Clang itself is defective or that
kernel source is defective. The exact compile command and compiler invocation
must be captured before choosing a fix.

## Current investigation

Commit `8733819d4b876c9cee89411961d7c1f7ed6f4689` adds verbose make output
(`V=1`) and records the resolved host compiler/version. Build run #18 is
tracking this diagnostic change:

https://github.com/synarwars/SynThink-5.10/actions/runs/49609790743

Next decision must be based on the actual compiler command and the first
failing process in run #18. Do not paper over the crash by disabling fixdep or
changing kernel logic without evidence.

## Filesystem-first plan

1. Preserve the pinned beryllium defconfig and confirm `CONFIG_EXT4_FS=y`.
2. Get a clean `beryllium_defconfig` and `Image.gz dtbs` build.
3. Confirm the system partition mount path and ext4 driver behavior against a
   real target ROM's fstab, first-stage init, vendor modules and boot image.
4. Only after the ext4 baseline is buildable and boot-tested, make a separate
   EROFS configuration change.
5. Audit device-mapper targets and LP metadata/first-stage mount integration
   separately for dynamic partitions.
6. Perform real-device boot and recovery/rollback testing before any safe-boot
   claim.

## Evidence labels

- **Source audit passed** means source pins and required files were checked.
- **Build passed** means CI produced and verified kernel image and DTB.
- **Boot passed** means the kernel was actually booted on the specified POCO F1
  and ROM, with logs and basic hardware/mount validation.
- These are different gates; never report one as another.
