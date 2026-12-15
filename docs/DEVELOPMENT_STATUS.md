# SynThink 5.10 Development Status

Last updated: 2026-12-15 (KVM backport CI validation)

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
| #18 — 49609790743 | Failed | Verbose log captured Neutron Clang SIGSEGV while compiling host `fixdep`; no kernel configuration or image. |\n| #19 — 49610928058 | Failed | GCC host probe passed, but global `LLVM=1` injected Clang-only flags into GCC `fixdep`; defconfig did not complete. |\n| #20 — 49611808730 | Failed at final link | GCC host tools, defconfig, ARM64 object compilation and DTB generation progressed. LLD failed linking `vmlinux` because `__guest_enter` had short-range relocations to distant `hyp_panic`. The artifact confirms `CONFIG_EXT4_FS=y` and `CONFIG_KVM=y`; no `Image.gz` was produced. |

Run #17 proves the generic host compiler probe is insufficient to isolate the
fixdep crash. It does **not** prove that Clang itself is defective or that
kernel source is defective. The exact compile command and compiler invocation
must be captured before choosing a fix.

## Latest CI diagnosis — Build #24 and source audit #20

Both workflows checked commit `fb7070b8699d4da0a7ba87a4e81ba27f35f8c856` and failed for the same patch-format defect. Source audit #20 (`49615098797`, job `152794781823`) passed source completeness and AnyKernel3 checks, then `patch --dry-run` rejected the KVM patch as malformed at its second hunk header. Build #24 (`49615098669`, job `152794798121`) installed the toolchain and reached the build script, but patch application stopped before `beryllium_defconfig` and before ARM64 compilation. This is not a linker regression; the relocation patch never reached the assembler/linker.

The patch hunk counts have now been rewritten as two minimal, independently counted hunks, preserving the upstream instruction changes and leaving the pinned kernel submodule untouched. The correction is committed separately; its source-audit dry-run and a fresh full build are the next gates. No build artifact or boot success is claimed from Build #24.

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

## Build #20 — KVM ARM64 relocation diagnosis

Run #20 resolved the previous host compiler flag failure. The log reached the
final `vmlinux` link and reported:

```text
R_AARCH64_CONDBR19 out of range ... references 'hyp_panic'
R_AARCH64_ADR_PREL_LO21 out of range ... references 'hyp_panic'
```

The pinned `arch/arm64/kvm/hyp/entry.S` still uses `cbz x0, hyp_panic` and
`adr x1, hyp_panic`. Upstream commit
`dbaee836d60a8e1b03e7d53a37893235662ba124` fixes these exact relocations by
using `cbnz` plus an unconditional `b hyp_panic`, and `adr_l` for the
address materialization. This patch is applied as a separate root-level patch;
the pinned kernel submodule commit remains unchanged.

Patch file:
`patches/0001-KVM-arm64-avoid-short-range-hyp-panic-relocations.patch`

Build script checks the expected original source context, applies the patch,
and verifies both resulting instructions before starting make. It fails closed
if the pinned source differs. The generated configuration from Build #20
confirmed `CONFIG_EXT4_FS=y` and `CONFIG_KVM=y`; KVM is preserved rather than
disabled as a workaround.

Correction commits:
- Patch: `b05d592258f9a708994879ee5f69737c23b6f63a`
- Build script: `6cceaf776165d572dddd1097ffae9a7a2f59da8e`
- CI audit: `6818aa60420174818646766700249a371284d916`

The source-audit workflow now runs `bash -n` on the build script and performs
`patch --dry-run` against the pinned kernel tree. The build workflow also
triggers when `patches/**` changes. During review, a shell-escaping error in the
first version of the build script was caught and corrected in commit
`fb7070b8699d4da0a7ba87a4e81ba27f35f8c856`; the script now preserves Bash
parameter expansion. The latest build and source-audit runs must validate this
corrected script and patch application before the backport is accepted.

This is not yet a confirmed fix. Next gate is successful patch application,
then complete `vmlinux`, `Image.gz`, DTB and config verification. After a
successful baseline build, continue ROM 4.9 compatibility work for system ext4:
fstab, first-stage init, vendor modules, boot image and DTB/DTBO. No physical
boot claim until tested on POCO F1.

Build #20: https://github.com/synarwars/SynThink-5.10/actions/runs/49611808730\nBuild #23 (initial backport commit; superseded by corrected script): https://github.com/synarwars/SynThink-5.10/actions/runs/49614940102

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


## Next boot-compatibility stage — system ext4

Do not add EROFS, dynamic-partition assumptions, LMK/MGLRU, NTSYNC or extra tuning before the clean baseline image exists. After a successful `Image.gz` + beryllium DTB build, collect the exact target ROM's boot image, ramdisk, fstab and vendor module set. Verify ext4 support and mount dependencies from first-stage init, then package a test image with a documented recovery path. Physical boot, system mount and basic hardware checks on the POCO F1 are required before marking BOOT PASS.


## Build #25 diagnosis and patch correction

Build #25 (49616235604, commit da03d948227f52c76a9992029a2abf90d59113b9) passed pinned source verification, host dependency setup, Neutron Clang installation, and toolchain verification. It failed immediately after patch application: hunk #1 changed the conditional branch, but the separate ADR hunk did not update `adr x1, hyp_panic`; the build script correctly stopped with `KVM ADR patch verification failed`. No defconfig or kernel compilation was reached. Source audit #22 (49616235583) passed, proving patch syntax/dry-run acceptance but not that both semantic edits were applied.

The KVM patch is now consolidated into one context-anchored hunk covering both the branch and ADR instructions, avoiding the previous split-hunk offset/context mismatch. A new audit and full build are triggered by this correction. Do not mark KVM relocation fixed until the build script verifies both `cbnz x0, 1f` and `adr_l x1, hyp_panic`, and final vmlinux link succeeds.

Current milestone remains baseline Linux 5.10 build with `CONFIG_EXT4_FS=y`, then per-ROM Linux 4.9 boot integration starting at system ext4. No EROFS/dynamic partition expansion until baseline image and physical boot validation.


Patch follow-up: the consolidated KVM hunk was reviewed against unified-diff line accounting. The blank separator between the new unconditional branch and local label was removed to match the upstream instruction sequence; hunk target counts and file-change summary now reflect four insertions and two deletions. The next CI run must validate both dry-run application and post-application instruction checks before any compile result is accepted.
