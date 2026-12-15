# SynThink 5.10 Development Status

Last updated: 2026-12-15 (Build #19 diagnosis)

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
| #18 — 49609790743 | Failed | Verbose log captured Neutron Clang SIGSEGV while compiling host `fixdep`; no kernel configuration or image. |\n| #19 — 49610928058 | Failed | GCC successfully ran the host probe, but `LLVM=1` injected Clang-only `-fuse-ld=lld --rtlib=compiler-rt` flags into the GCC `fixdep` command. GCC rejected `--rtlib=compiler-rt`; defconfig did not complete. |

Run #17 proves the generic host compiler probe is insufficient to isolate the
fixdep crash. It does **not** prove that Clang itself is defective or that
kernel source is defective. The exact compile command and compiler invocation
must be captured before choosing a fix.

## Current investigation

Build #18 (`8733819d4b876c9cee89411961d7c1f7ed6f4689`) provided the missing
verbose command. The failing line was:

```text
clang ... -fuse-ld=lld --rtlib=compiler-rt -o scripts/basic/fixdep ../scripts/basic/fixdep.c
Segmentation fault (core dumped)
```

The crash occurs while the Neutron Clang host compiler is invoked for a host
utility. The simple probe did not exercise the same compilation path. The
next controlled experiment is to set `HOSTCC=gcc` from Ubuntu build-essential
while keeping `CC=clang`, `LD=ld.lld`, and the ARM cross compilers unchanged.
This isolates host-tool compilation from the ARM64 kernel compiler without
changing kernel source or defconfig.

The experiment is committed in `6b4afd51444d9b6558c54ff10adea021e1424c43`.
Its CI result is pending; do not call it a fix until `fixdep`, defconfig,
Image.gz, and the beryllium DTB all pass.

Run #18: https://github.com/synarwars/SynThink-5.10/actions/runs/49609790743

## Build #19 diagnosis and corrective change

The exact failing command from run #19 was:

```text
gcc ... -fuse-ld=lld --rtlib=compiler-rt -o scripts/basic/fixdep ../scripts/basic/fixdep.c
gcc: error: unrecognized command-line option '--rtlib=compiler-rt'
```

This proves the host compiler itself works. The problem is that global `LLVM=1`
sets LLVM-specific host-tool defaults/flags even though `HOSTCC=gcc` overrides
the compiler. The controlled correction removes global `LLVM=1`, retains
`CC=clang`, `LD=ld.lld`, and `LLVM_IAS=1`, and explicitly selects the LLVM
target utilities (AR/NM/OBJCOPY/OBJDUMP/READELF/STRIP). GCC remains the host
compiler for host utilities.

Correction commit: `176395216323fd0390e78c9d837194e903f6ba6a`.
This is an experiment until the next Actions run confirms `fixdep`, defconfig,
Image.gz and the beryllium DTB. No build or boot success is claimed yet.

Run #19: https://github.com/synarwars/SynThink-5.10/actions/runs/49610928058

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
