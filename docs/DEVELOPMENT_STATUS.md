# SynThink 5.10 Development Status

Last updated: 2026-12-16 (source audit #453 failure diagnosis and build-script repair)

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

| Run | Result | Finding |
|---|---|---|
| #453 — 49694372264 | Failed | All earlier validation steps passed; build-script/source-manifest validation failed because `.github/scripts/build-beryllium.sh` contained duplicated malformed config-check fragments and an unterminated single-quoted grep expression. Repaired the script in commit `989c95c8638cc253c4beca6b6187a662f0bf8514`; rerun validation is pending. |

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


## Milestone — baseline Linux 5.10 build passed

Validated on commit `26040e473efb18c7c635b990f8a4dfa6be2d9fac` (branch `work/full-source-bootstrap`):

- Source audit #23: run `49617678215`, job `152804062887` — SUCCESS. Pinned Linux 5.10 source, 70,770 tracked kernel files, complete AnyKernel3 source, shell syntax, source manifest, and KVM patch dry-run all passed.
- Build #26: run `49617678203`, job `152804070256` — SUCCESS. KVM relocation patch applied to `arch/arm64/kvm/hyp/entry.S`; complete `vmlinux` link, `Image.gz`, beryllium DTB, config assertions and artifact upload completed.
- Artifact: `SynThink-5.10-beryllium-build-diagnostics`, ID `16917322539` (expires 2026-12-29). Contains `Image.gz` (14,359,873 bytes), `sdm845-xiaomi-beryllium.dtb` (87,814 bytes), `kernel.config`, `build.log`, source commit, submodule record and checksums.
- SHA-256 Image.gz: `f550a5455aef87332d1d38e74f568f13cdc7fbf61429b2bcff5bde7285915e30`.
- SHA-256 beryllium DTB: `075dd1eafd54f697f1aab1714ec448c5aebce6e82090e2c908fb3d48aca3a23a`. Both verified against the artifact checksum file.
- Generated config confirms `CONFIG_EXT4_FS=y`, `CONFIG_EXT4_FS_SECURITY=y`, `CONFIG_ANDROID=y`, `CONFIG_KVM=y`, `CONFIG_BLK_DEV_DM=y`, `CONFIG_DM_CRYPT=y`, `CONFIG_DM_VERITY=y`; `CONFIG_EROFS_FS` is not set. The initial system-ext4 baseline is preserved.

**Status: BUILD PASS; BOOT NOT TESTED.** The artifact is a build diagnostic bundle, not yet a device-tested flashable package. No claim is made that all Linux 4.9 ROMs will boot unchanged.

## Next stage — ROM-specific system ext4 boot framework

Do not add EROFS, dynamic-partition assumptions or unrelated kernel features yet. The next work is ROM integration evidence: choose an exact beryllium ROM/build that currently uses Linux 4.9, inspect its boot image and ramdisk, active fstab, first-stage init, system partition layout, DTB/DTBO and vendor module dependencies. Then create a reproducible boot-image packaging/test path with a verified rollback. Keep each ROM's result separate. Only a real POCO F1 boot plus proof that system mounted as ext4 can change status to BOOT PASS.

## Audit and artifact verification follow-up — 2026-12-15

The completed Source audit #23 and Build #26 were re-checked from their job logs and downloaded artifact, not just the Actions summary.

- Source audit job 152804062887: SUCCESS. It checked Linux 5.10 source pins, 70,770 tracked kernel files, the pinned AnyKernel3 tree, Bash syntax, source manifest and KVM patch dry-run.
- Build job 152804070256: SUCCESS. The build log confirms the KVM patch modified arch/arm64/kvm/hyp/entry.S; beryllium_defconfig, final vmlinux link, Image.gz, and the Beryllium DTB completed.
- Artifact 16917322539 was downloaded and its SHA256SUMS verified:
  - Image.gz: f550a5455aef87332d1d38e74f568f13cdc7fbf61429b2bcff5bde7285915e30
  - sdm845-xiaomi-beryllium.dtb: 075dd1eafd54f697f1aab1714ec448c5aebce6e82090e2c908fb3d48aca3a23a
- Config audit additionally confirms CONFIG_JBD2=y, CONFIG_FS_ENCRYPTION=y, CONFIG_FS_VERITY=y, CONFIG_DM_CRYPT=y, CONFIG_DM_VERITY=y, CONFIG_DM_BUFIO=y, and CONFIG_BLK_DEV_DM=y. CONFIG_EROFS_FS remains disabled. These are configuration facts, not proof of a ROM's mount path.

## Next framework work — ROM Linux 4.9 system-ext4 audit

The generic ROM profile template is in roms/templates/ROM_PROFILE.md. No specific ROM/build has been supplied or selected yet, so no per-ROM compatibility claim or boot image repack is possible. The next engineering gate is to inspect one exact ROM's extracted boot image, ramdisk, fstab, first-stage init, partition metadata, DTB/DTBO and vendor modules against this baseline. Keep system ext4 as the only first-stage filesystem target. Do not enable EROFS, add dynamic-partition assumptions, or integrate unrelated features until this per-ROM static audit is complete.

Current state: SOURCE AUDIT PASS; BUILD PASS; ROM STATIC AUDIT NOT STARTED; PHYSICAL BOOT NOT TESTED.


## User-supplied ROM reference — ArrowOS Extended Android 13

The user supplied [SynThink-5.15 release SourceArrow](https://github.com/synarwars/SynThink-5.15/releases/tag/SourceArrow) as material from their ROM environment and a possible reference for the 5.10 bring-up. The 5.15 project README identifies ArrowOS Extended Android 13 for POCO F1 / Beryllium, updated 22 June 2025, and reports a System-Ext recovery requirement. GitHub release metadata lists `arrowos.zip` (34,681,579 bytes; SHA-256 `679d3f6f860628d770bc15411174af0baebaf7922aa0c9a2f3a02ce7848da77d`).

A separate candidate profile was added: `roms/arrowos-extended-android13-2025-06-22/README.md`. This is a reference profile, not a compatibility result. The asset is not yet inspected, and its size does not establish that it is a complete ROM installer. The release metadata does not establish the actual system filesystem, partition mapping, boot image geometry, fstab, DTBO or vendor module ABI.

Next work remains ROM evidence first: inspect the archive manifest, identify the exact active ROM/build and verify its current kernel is Linux 4.9, then inspect boot/ramdisk, fstab, first-stage init, partition metadata, DTB/DTBO and vendor modules. Preserve the objective: Linux 5.10 booting the user's Linux 4.9 ROM environment, with system ext4 first. Do not enable EROFS or broaden dynamic partition support before the ext4 boot path is understood. **Current status remains BUILD PASS; ROM STATIC AUDIT IN PROGRESS; PHYSICAL BOOT NOT TESTED.**


## Current audit checkpoint — 2026-12-15

- Branch head before this checkpoint: 3e5697d93201e526f2e561b063f4d651d4ef3488.
- Source Audit #27: run 49620903487 — SUCCESS on that exact commit. Its successful job steps verified the pinned Linux 5.10 submodule and source completeness, AnyKernel3 source, build-script syntax, source manifest and KVM patch dry-run.
- Build #26: run 49617678203 — SUCCESS on commit 26040e473efb18c7c635b990f8a4dfa6be2d9fac. The job completed configure/build, config/DTB verification and diagnostic artifact upload.
- Scope limitation: Source Audit #27 is not a ROM compatibility audit. It does not inspect ArrowOS images, fstab, first-stage init, vendor modules or physical-device behavior. Build #26 is not a physical boot test.
- New roadmap: docs/SDM845_PLATFORM_FEATURE_AUDIT.md defines the next staged audit for CPU/cpufreq/cpuidle, thermal/TSENS, Adreno 630 KGSL/GMU, memory/Android interfaces and remaining hardware/vendor ABI.
- Feature implementation order remains gated: first exact ROM/boot-chain and system-ext4 evidence; then CPU power and thermal safety; then GPU/display; then memory/storage and remaining peripherals. No OC/UV, thermal-limit changes or feature mixing before stable baseline boot.
- Current status: BASELINE BUILD PASS; ROM IMAGE AUDIT INCOMPLETE; PHYSICAL BOOT NOT TESTED; CPU/THERMAL/GPU FEATURE AUDIT NOT YET COMPLETED AGAINST THE PINNED SUBMODULE AND GENERATED CONFIG.

The ArrowOS release asset remains uninspected. Obtain the complete ROM ZIP or extracted boot.img, dtbo.img, vendor fstab/init files, vendor modules and partition metadata before assigning it as the confirmed active ROM target.


## Platform source inspection update

Pinned-source inspection has now started for the next framework stage. The beryllium defconfig selects CPU_FREQ/CPU_IDLE, generic thermal and CPU/devfreq thermal support, DRM_MSM, SDM_GPUCC_845 and Qualcomm interconnect support. The shared SDM845 DTS contains Kryo385 CPU OPP/idle definitions, TSENS sensors, CPU thermal zones/cooling maps, and the Adreno 630/GMU/GPU OPP description. The beryllium board DTS enables the GPU node.

Important open item: the inspected defconfig matching options did not show an explicit KGSL symbol; DRM_MSM must not be treated as automatically providing the Android vendor KGSL ABI. The GPU driver/userspace path must be audited against the exact ROM before selecting or porting anything. These are source-level findings only, not proof of runtime operation.

See docs/SDM845_PLATFORM_FEATURE_AUDIT.md. Next technical task is to inspect generated Build #26 config and the complete pinned driver implementations, then compare their interfaces against the selected Linux 4.9 ROM. Do not add tuning or modify thermal trips yet.


## New ROM source received — release Arrosos13 (2026-12-15)

The user has now supplied a concrete source-ROM release in this repository:
[Arrosos13](https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13).

GitHub release metadata was read directly:
- Asset: `source-romarrow13.zip`
- Asset ID: `886683222`
- Size: 1,166,800,305 bytes
- SHA-256 reported by GitHub: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`
- Release title: `rom arrow os`; tag: `Arrosos13`.

The binary asset itself could not be downloaded/opened through the available inspection path in this session. Therefore archive integrity, ZIP contents, boot.img, DTBO, fstab, first-stage init, partition metadata, modules and system filesystem are **not inspected**. Do not infer any of those facts from release metadata. The dedicated profile is `roms/arrowos13-release-2026-12-15/README.md`.

Source audit #28: run `49621562109`, commit `83474f08d4be83e2e25c2aae902a27b1de7f89bc` — SUCCESS. This checks repository source/docs and patch consistency; it does not inspect the 1.16 GB ROM ZIP or establish boot compatibility.

### Immediate next engineering gate

1. Obtain readable ZIP bytes (or a conversation attachment / extracted evidence bundle) and run ZIP integrity + central-directory listing before extraction.
2. Identify the exact ROM build and verify that its running kernel is Linux 4.9.
3. Inspect boot/ramdisk, fstab, first-stage init, DTB/DTBO, partition mapping, vendor modules and firmware.
4. Confirm actual system filesystem and first-stage ext4 dependencies.
5. Only after the ROM static audit, prepare a reversible boot-image test package.

Preserve the primary objective: **Linux 5.10 must boot on the user's POCO F1 ROM environment currently using Linux 4.9; system ext4 is the first target.** The previous Build #26 remains BUILD PASS only; physical boot remains NOT TESTED. Do not advance to thermal/CPU/GPU tuning until this ROM/boot-chain gate and first boot path are understood.


## ArrowOS uploaded evidence inspected (2026-12-15)

The user uploaded `arrowos.zip` (34,681,579 bytes; SHA-256 `679d3f6f860628d770bc15411174af0baebaf7922aa0c9a2f3a02ce7848da77d`). ZIP integrity passed and all six entries were inspected. It is a limited boot/evidence bundle, not a full ROM: two boot images, system/system_ext/vendor transfer lists and vbmeta; the matching `.new.dat` payloads or partition images are absent.

Important source findings are recorded in `roms/arrowos13-release-2026-12-15/UPLOAD_AUDIT.md`:
- Both boot images identify Linux 4.9.337.
- `boot.img` ramdisk `fstab.qcom` declares `/system`, `/system_ext`, and `/vendor` as ext4 with `first_stage_mount`.
- `boot-4.9-gua.img` contains a Beryllium P2 v2.1 DTB; `boot.img` contains a generic SDM845 QRD DTB. The generic QRD DTB must not be blindly reused for Beryllium.
- Actual on-device partition mapping/runtime mounts, system/vendor contents, vendor modules, firmware and module ABI remain unavailable.

This is enough to prioritize the ext4 first-stage mount path and boot header/ramdisk compatibility, but not enough to build a complete ROM-specific flashable package. Do not fabricate missing vendor or system data from transfer lists. Physical boot remains NOT TESTED.


## ROM release download + audit workflow added — 2026-12-15

A dedicated manual workflow is now available at `.github/workflows/rom-release-audit.yml`. Run it from GitHub Actions → **Download and audit ArrowOS ROM release** → Run workflow. Defaults target release tag `Arrosos13` and asset `source-romarrow13.zip`; both are editable inputs so the workflow can target a different release asset later.

The workflow:
1. Resolves the exact asset from the public GitHub Release API (it does not hardcode an asset ID or guess a URL).
2. Downloads the release ZIP to the Actions runner and checks the downloaded byte count against release metadata.
3. Runs `tools/audit_rom_release.py` to compare the downloaded SHA-256 against the release digest when GitHub provides one, test ZIP CRC integrity, inventory every member, and inspect Android boot header fields for boot-image candidates.
4. Publishes the original downloaded ROM ZIP as a downloadable Actions artifact for 7 days (compression disabled to avoid wasting time on a pre-compressed ZIP).
5. Publishes a machine-readable JSON and Markdown audit report plus release metadata for 30 days.

This workflow does not alter the Release asset or commit the 1.16 GB ROM into Git. It downloads a fresh copy each run. ZIP integrity and boot header inspection are static evidence only; transfer lists are not partition images, ext4 mount and partition mapping still need actual image/device evidence, and physical boot is a separate gate.

The source-audit workflow now syntax-checks the Python auditor and verifies that the ROM workflow exists. First execution is still required to prove runner download, digest check, ZIP CRC test and artifact upload work end-to-end.


## ROM audit workflow correction — 2026-12-15

ROM Release Audit #1 (run 49627652350, commit 13cdab2b2c88394750bacf66a8ca80c21791a6f4) failed at the initial release metadata request. The job log proves both `RELEASE_TAG` and `ASSET_NAME` were empty because this run was triggered by `push`; `workflow_dispatch` input defaults are not populated for push events. The empty release-tag API path returned HTTP 404. No ZIP download, integrity test or ROM inspection took place.

Corrective change: the workflow now explicitly falls back to `Arrosos13` and `source-romarrow13.zip` when dispatch inputs are absent. It resolves the asset ID from release metadata and downloads via the GitHub Release Asset API with `Accept: application/octet-stream` and the Actions token. The branch push will trigger a new end-to-end attempt.

Source Audit #45 (run 49627652144, commit 13cdab2b2c88394750bacf66a8ca80c21791a6f4) passed. The workflow correction is not yet considered validated until the new run downloads all 1,166,800,305 bytes, verifies the published SHA-256 and ZIP CRC, inspects members, and uploads both artifacts.

The 34.68 MB user-uploaded `arrowos.zip` remains a separate limited evidence bundle: its boot ramdisk fstab declares ext4 first-stage mounts and its boot images are Linux 4.9.337, but it lacks system/vendor image payloads and vendor modules. It cannot substitute for the full release ZIP.

Current gates: baseline kernel build PASS (Build #26); source audit PASS (#45); full release ZIP audit pending; system-ext4 partition/runtime validation pending; physical POCO F1 boot NOT TESTED. Keep all additional feature work behind the ROM boot-chain audit.


## Full Arrosos13 release archive downloaded and verified — 2026-12-15

ROM Release Audit #4 (`49628484810`, commit `8a2ab79a2cf86eee66fe8791c0a89d947a8638f6`) completed successfully. The full 1,166,800,305-byte `source-romarrow13.zip` was downloaded by the workflow; its SHA-256 exactly matches the GitHub release digest (`fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`) and the ZIP CRC test passed. The archive has nine entries: two boot images, three Brotli-compressed block payloads (system/system_ext/vendor), three transfer lists and vbmeta. Both boot candidates have Android boot magic and 4096-byte pages. The initial report records boot kernel/ramdisk sizes and confirms no standalone dtbo.img, system.img or vendor.img.

Artifacts: original ROM ZIP ID `16922351438` (7-day retention); initial audit report ID `16922421435` (30-day retention). Source Audit #49 (`49628484982`) also passed on the same commit. These are workflow/source and archive-integrity successes, not ext4 compatibility or boot successes.

A second audit stage has been added: `tools/audit_rom_payloads.py` parses boot header geometry, extracts boot ramdisks, identifies gzip/LZ4/Zstd compression, inventories CPIO paths when gzip, and counts transfer-list commands. The ROM workflow publishes this report and extracted ramdisk bytes. The source-audit workflow syntax-checks both ROM audit scripts.

Important remaining gap: the three `.new.dat.br` payloads have not yet been decompressed/reconstructed into partition images, and the current ZIP does not expose a standalone DTBO. Need inspect actual ramdisk fstab/init, decode transfer payloads, determine ext4 image metadata and partition mapping, inspect vendor modules/firmware, then compare ABI against the pinned Linux 5.10 build. Do not add EROFS/dynamic partition assumptions or feature tuning before system-ext4 boot path is validated.

Current gates: SOURCE AUDIT PASS (#49); BASELINE BUILD PASS (#26); FULL ROM ZIP DOWNLOAD/HASH/CRC PASS (#4); BOOT RAMDISK/TRANSFER COMMAND AUDIT ADDED AND RUN PENDING; SYSTEM EXT4 PARTITION/ABI AUDIT PENDING; PHYSICAL POCO F1 BOOT NOT TESTED.


## Arrosos13 boot ramdisk and ext4 fstab evidence — 2026-12-15

Boot/payload audit run `49629207909` completed successfully. Artifact `16921812325` contains extracted ramdisk bytes and a report. Both boot images have valid Android v1 headers, 4096-byte pages and gzip CPIO ramdisks. Direct CPIO inspection found matching `fstab.qcom` entries in both ramdisks: `/dev/block/by-name/system` -> `/system` ext4; `/dev/block/by-name/cust` -> `/system_ext` ext4; `/dev/block/by-name/vendor` -> `/vendor` ext4. All three use `wait,first_stage_mount` and `ro,barrier=1,discard`. This supports the ext4-first approach and establishes `cust` as the declared system_ext block path. It does not prove the actual device partition map or runtime mounts.

The `boot-4.9-gua.img` ramdisk also has an `init.tuna.rc` line referencing an OMAP path for userdata; this appears unrelated to the Beryllium mount entries and must not be used as the board partition mapping.

Next stage added transfer-list v4 reconstruction for the three Brotli `.new.dat.br` payloads. First run `49629645979` failed closed on a range exceeding the transfer list's declared total blocks. The script now reports the exact command/range instead of accepting out-of-bounds writes. No reconstructed partition or filesystem type is claimed until the next run passes byte-count and range validation.

Current status: baseline kernel BUILD PASS (#26); source audit #49 PASS; release ZIP SHA-256/CRC PASS (#4); boot ramdisk/fstab extraction PASS (payload audit #3); system/system_ext/vendor declared ext4 first-stage mounts identified; partition image reconstruction PENDING; vendor ABI PENDING; physical POCO F1 BOOT NOT TESTED.


Partition reconstruction diagnosis: run `49629921559` failed closed on the `erase` transfer-list command `erase 4,379706,753152,754177,773491`; those ranges describe stale blocks from the previous partition geometry and exceed the new system image's 393,672-block extent. The reconstruction code now ignores erase ranges (output image is pre-zeroed) while retaining strict bounds checks for `new` and `zero` commands. Re-run is pending. This is an audit-script semantic correction, not evidence of corrupted ROM payloads.


## Arrosos13 partition reconstruction evidence — 2026-12-15

Run `49630386001` executed the revised reconstruction script successfully for all three payloads and printed filesystem probes before failing in the subsequent Markdown report formatter due to a stale `total_blocks` field name. The reconstruction JSON in the job log confirms:

- system: 786,432 target blocks (3,221,225,472 bytes / 3 GiB), 393,672 write blocks (385,627 new + 8,045 zero), decoded new data 1,579,528,192 bytes; blkid TYPE=ext4.
- system_ext: 212,992 target blocks (872,415,232 bytes / 832 MiB), 102,716 write blocks (97,193 new + 5,523 zero), decoded new data 398,102,528 bytes; blkid TYPE=ext4.
- vendor: 262,144 target blocks (1,073,741,824 bytes / 1 GiB), 173,278 write blocks (168,256 new + 5,022 zero), decoded new data 689,176,576 bytes; blkid TYPE=ext4.

All three decoded .new.dat byte counts match their new transfer ranges, and header write-block counts match new+zero ranges. The job conclusion is FAILURE only because the following report-generation step referenced the old key `total_blocks`; the transfer reconstruction and blkid operations had already completed. A corrected workflow run is underway to publish a complete artifact and report. These are reconstructed-image facts, not device partition geometry or physical mount proof.

Current gates: release ZIP SHA/CRC PASS; both boot ramdisks and ext4 first-stage fstab inspected; system/system_ext/vendor payload reconstruction and ext4 signature detection PASS in job output; report/artifact publication re-run pending; actual partition-size fit and vendor ABI pending; physical POCO F1 boot NOT TESTED.


## Latest verified state — firmware and ROM boot-chain evidence (2026-12-15)

### CI results
- Firmware audit #3: [run 49632485367](https://github.com/synarwars/SynThink-5.10/actions/runs/49632485367) — SUCCESS. Both Arrosos13 POCO F1 firmware ZIPs downloaded; size, GitHub SHA-256 and ZIP CRC checks passed; original ZIP and audit-report artifacts published.
- Source audit #71: [run 49632495784](https://github.com/synarwars/SynThink-5.10/actions/runs/49632495784) — SUCCESS on commit `7b24108ffd5c1b0c7dd8efe0931aa10fb5cfc45b`.
- ROM Release Audit #5: [run 49630401848](https://github.com/synarwars/SynThink-5.10/actions/runs/49630401848) — SUCCESS. It published the original ROM ZIP, boot/partition audit and report artifacts. All three reconstructed partition payloads were identified as ext4.
- Build #26: [run 49617678203](https://github.com/synarwars/SynThink-5.10/actions/runs/49617678203) — SUCCESS; produced Image.gz and Beryllium DTB. This is compile success only, not boot success.

### Firmware review
The two firmware packages both guard for `beryllium`, but they are different firmware sets. The MIUI Global V12.0.3.0 package declares 16 write operations over 15 unique payloads. The moded MIUI V12.0.1.0 package declares 17 operations over 16 unique payloads and includes logo.img. All 15 payloads shared between packages have different SHA-256 hashes. Installer scripts were parsed as text; no installer was run and no firmware was flashed. See `roms/beryllium-firmware-Arrosos13/README.md`.

### ROM boot-chain facts
The full Arrosos13 release has two Android boot v1 images with 4096-byte pages and gzip CPIO ramdisks. Both ramdisks declare ext4 first-stage mounts:
- system: `/dev/block/by-name/system` → `/system`.
- system_ext: `/dev/block/by-name/cust` → `/system_ext`.
- vendor: `/dev/block/by-name/vendor` → `/vendor`.

Static reconstruction found ext4 payloads with extents system 3 GiB, system_ext 832 MiB, vendor 1 GiB. These extents are not physical partition sizes. Vendor contains `lib`, `lib64`, `odm_dlkm` and `vendor_dlkm` roots, but module files and ABI have not yet been fully inventoried.

### Next blocking gate
The next task is boot-image compatibility, not optional kernel features: compare the full release boot image's kernel/ramdisk/DTB offsets and Beryllium DTB with Build #26; inventory vendor .ko modules and ABI; determine boot partition geometry from device evidence; then create a reversible kernel-only test image. The workflow must preserve the ROM ramdisk/fstab and avoid touching system/vendor/firmware.

Detailed gate and acceptance criteria: [docs/BOOT_CHAIN_BRINGUP.md](BOOT_CHAIN_BRINGUP.md).

Current objective remains unchanged: **get this Linux 5.10 kernel to boot on the POCO F1 ROM environment currently shipping Linux 4.9, with the existing system ext4 path first.** Physical device boot remains NOT TESTED. No flashable package is claimed or authorized yet.


## Boot compatibility scan findings — 2026-12-15

Boot Compatibility Audit #1 ([run 49634564809](https://github.com/synarwars/SynThink-5.10/actions/runs/49634564809)) passed and published artifact `16922953837`. Both full-release boot candidates are Android boot v1 with 4096-byte pages, gzip ramdisks and no second stage. The Build #26 Image.gz (14,359,873 bytes) plus standalone DTB (87,814 bytes) fits within the old kernel-region byte count for both candidates. This is not a boot-partition geometry check or repackaging approval.

The `boot-4.9-gua.img` kernel contains five concatenated Beryllium DTBs for board IDs 0x3e (P2), 0x3d (P1), 0x3c (P0), 0x45 (MP v2.1), and 0x3c (P0 v2.1). Build #26 DTB uses MSM ID 0x141/0x20001 and board ID 0x45, matching MP v2.1 only. The user's physical board ID is unknown; do not assume MP v2.1.

Important Android vendor ABI gap: the ROM DTB advertises Qualcomm KGSL/SDE interfaces (`qcom,kgsl-3d0`, `qcom,sde-kms`) while Build #26 advertises Adreno DRM/DPU (`qcom,adreno`, `qcom,sdm845-dpu`). Build config has `CONFIG_DRM_MSM=y`, no `CONFIG_QCOM_KGSL` entry. The two GPU/display interfaces are not interchangeable for the ROM's Android vendor userspace. IPA, camera, video and audio bindings also need comparison. This is a likely full-Android compatibility blocker, not proof that the kernel cannot reach early init.

New automated follow-up added:
- `tools/compare_device_trees.py` — compare ROM appended Beryllium DTBs with Build #26 by MSM/board IDs and compatible strings.
- `.github/workflows/boot-compatibility-audit.yml` — downloads the selected ROM release and successful build artifact, audits boot offsets, DTB placement and board-specific compatibility, and publishes reports.
- `tools/audit_android_boot.py` now preserves the original boot filename in report output.

Detailed results and next acceptance gates: [docs/BOOT_CHAIN_BRINGUP.md](BOOT_CHAIN_BRINGUP.md). The immediate objective remains Linux 5.10 boot on the existing Linux 4.9 POCO F1 ROM with ext4 first; no flashable image or physical boot PASS is claimed.


## Semantic DTB comparison CI result — 2026-12-15

Boot Compatibility Audit #2 ([run 49635867533](https://github.com/synarwars/SynThink-5.10/actions/runs/49635867533)) completed SUCCESS and published artifact `16923209307`. The comparison script matches Build #26's MSM ID/board ID to the ROM's Beryllium MP v2.1 FDT (board ID `0x45`) only. The user's actual device board revision is still unknown.

The static comparison shows stock Android vendor KGSL/SDE compatibles versus Build #26 Adreno DRM/DPU compatibles; `CONFIG_DRM_MSM=y`, no `CONFIG_QCOM_KGSL` config entry. UFS and TSENS compatible families overlap; the Build DTB's IPA node is disabled. Camera/VIDC/audio vendor interfaces remain unverified. This is a full Android userspace ABI gap to investigate, not a physical boot failure.

Next stage is vendor module and ABI inventory. ROM Release Audit has been extended to inspect module directories, module load/dependency files, vendor build properties, VINTF, init and firmware paths. The rerun is in progress. Physical POCO F1 boot remains NOT TESTED; no flashable image has been created.


## Vendor module and ROM firmware baseline — 2026-12-15

ROM Release Audit #8 ([run 49636666873](https://github.com/synarwars/SynThink-5.10/actions/runs/49636666873)) passed with expanded vendor module inventory; artifact `16923639525`. No standard `.ko` module directories, `modules.load`, `modules.dep` or separate DLKM payload images were found across system/system_ext/vendor. The stock ROM appears to rely on built-in drivers at these paths. This is a bounded finding; non-standard locations are not ruled out.

The vendor `build.prop` fingerprint is `V12.0.3.0.QEJMIXM`, exactly matching the V12.0.3.0 POCO F1 firmware candidate. This is the release-matched firmware candidate, not proof of the physical phone's current firmware state. The vendor image also contains Adreno 630 firmware and proprietary EGL/GLES/Vulkan, gralloc and hwcomposer libraries, confirming that the KGSL/SDE versus DRM/DPU gap affects Android userspace compatibility.

Next gate: run the pinned kernel GPU source audit to establish whether any KGSL implementation exists in the source tree, then choose a safe first-boot strategy. Keep ext4 first-stage mounts, no firmware flash, no system/vendor writes, and no optional performance features until kernel-only boot is validated.


## KGSL/SDE source reference stage — 2026-12-15

The source audit now checks the pinned 5.10 submodule for `drivers/gpu/msm`, `CONFIG_QCOM_KGSL`, KGSL UAPI and SDE display sources. Reference sources are pinned in `references/gpu/README.md`: Aozora Beryllium Linux 4.9.337 and Akedore-neo Beryllium Linux 5.4.302 both provide QCOM_KGSL; the latter also contains SDE and multiple Beryllium board DTS variants. These are references only, not merged into 5.10. The isolated backport plan is `docs/KGSL_BACKPORT_PLAN.md`.


## KGSL/SDE source comparison — 2026-12-15

[KGSL/SDE Reference Audit #1](https://github.com/synarwars/SynThink-5.10/actions/runs/49638598947) passed; artifact `16925693759`. The pinned target is Linux 5.10.3. The pinned 5.4.302 Beryllium reference contains 105 KGSL source files (~2.31 MB), 227 SDE display files (~5.11 MB), and seven Beryllium DTS/overlay variants. The target has DRM MSM but no `drivers/gpu/msm` or `techpack/display/msm`. This is a substantial backport task; no source has been copied. The dependency probe's first report included an ARM64 include false positive and a composite Kbuild object, so the script was corrected and the final rerun is pending.


## Dual KGSL/SDE donor audit — 2026-12-15

[Run 49639230650](https://github.com/synarwars/SynThink-5.10/actions/runs/49639230650) passed; artifact `16925509582`. The pinned target is Linux 5.10.3 and has no KGSL/SDE source directories. Akedore-neo 5.4.302 has 105 KGSL files, 227 SDE files, seven Beryllium DTS variants and 11 missing target headers. arter97 Linux 5.10.251 has 133 KGSL files with Adreno A630 support, no SDE/Beryllium DTS and 15 missing target headers. Decision: use Akedore as the Beryllium-specific KGSL/SDE/DTS base and arter97 as a same-major 5.10 A630/API reference. No code imported yet; next task is classify dependencies and prepare an isolated KGSL patch.


## Verified firmware and KGSL reference gates — 2026-12-15

Firmware audit #7 [run 49636705971](https://github.com/synarwars/SynThink-5.10/actions/runs/49636705971) — SUCCESS. Original ZIP artifact `16926505412`; reports `16926115473`. Both packages passed download, size, SHA-256, ZIP CRC and read-only installer analysis. Arrosos13 vendor fingerprint matches V12.0.3.0.QEJMIXM; V12.0.1.0 is an older distinct set. All 15 shared image hashes differ. No firmware flash was performed.

KGSL/SDE reference audit #2 [run 49638803629](https://github.com/synarwars/SynThink-5.10/actions/runs/49638803629) — SUCCESS; artifact `16926622490`. Target is pinned Linux 5.10.3, reference is Akedore-neo Linux 5.4.302. Reference contains 105 KGSL files, 227 SDE files and seven Beryllium DTS variants. Target has DRM MSM but no KGSL or SDE tree. Corrected scan finds 11 missing target headers and zero unresolved Kbuild objects. This is path/header inventory only, not API compatibility or compile proof. No KGSL/SDE code copied.

Next stage: per-API classification in [KGSL_API_DEPENDENCY_MATRIX.md](KGSL_API_DEPENDENCY_MATRIX.md), then isolated minimal KGSL/A6xx port and compile. Preserve ext4 first-stage mounts; no firmware/system/vendor writes. The objective remains booting Linux 5.10 on Arrosos13's POCO F1 Linux 4.9 environment. Physical boot remains NOT TESTED.


## Stage A — KGSL call-site classification — 2026-12-15

The dual-donor dependency report #2 and direct source inspection now classify the 11 missing headers. The full call-site matrix is in docs/KGSL_API_DEPENDENCY_MATRIX.md.

- Required core interfaces: Qualcomm clock helpers, QMP packet structure, KGSL internal kernel API, and KGSL userspace ioctl UAPI. The target 5.10.3 clock common.c does not export qcom_clk_set_flags; port the matching provider implementation and clock-regmap support, not only the declaration.
- Required vendor memory ABI: msm_ion.h and its transitive msm_ion_ids.h define ION_FLAG_CACHED / ION_FLAG_CP_PIXEL consumed by KGSL DMA-BUF import. Preserve their exact values and semantics.
- Secure-buffer path: hyp_assign_table is called by KGSL secure shared-memory handling under CONFIG_QCOM_SECURE_BUFFER. If the provider is disabled, the donor header returns an error for secure allocation; do not fake success.
- Optional interfaces with official config-disabled fallback: boot markers, minidump registration and MSM performance telemetry. Keep their configs disabled in the first minimal build if their providers are not ported.
- Optional component: QTEE shared-memory bridge is used only by the optional msm-adreno-tz devfreq governor; the first minimal KGSL build can omit that governor and use its configured fallback.
- Unused dependency: subsystem_restart.h is included by the pinned donor adreno.c but no symbol is referenced at that commit; verify and remove the stale include rather than importing an unused restart stack.

Stage A static classification is complete. Provider/API verification remains open for clocks, QMP transport, ION/DMA-BUF, and secure-buffer assignment. Stage B source import and compile have NOT STARTED. Build #26 remains the immutable baseline; no firmware, system or vendor partitions are changed.


## KGSL Kbuild validation — 2026-12-15

Detailed audit [run 49640721362](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362), artifact `16927802345`, confirms Akedore-neo 5.4.302 actively builds 11 A6xx KGSL objects and has A630 support. arter97 5.10.251 contains A6xx source files and an A630 symbol but its active Kbuild excludes A6xx and builds Gen7; it is only a same-major core/API reference. Build #26 already has most basic KGSL framework dependencies enabled (QFPROM, MDT loader, interval tree, TRACE_GPU_MEM, ARM_SMMU, SYNC_FILE, ION and DEVFREQ), but lacks QCOM_KGSL and MSM_SUBSYSTEM_RESTART. The next code stage is a Beryllium 5.4 KGSL/A6xx port with explicit SSR integration.


## KGSL Reference Audit #26 — A630 Kbuild suitability correction — 2026-12-15

[Audit #26](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) passed on commit 4f98305d3a2502677276912a7a98d63adfac9e00; artifact 16927802345.

- Akedore-neo 5.4.302: 105 KGSL files, 227 SDE files, seven Beryllium DTS variants, 18 A6xx source files, A630 GPU device symbol present, and A6xx objects are included in its Kbuild composite. It has 11 target-missing headers and zero unresolved standalone Kbuild objects.
- arter97 5.10.251: 133 KGSL files and A630 core/device definitions, but the audited Makefile includes no A6xx objects; it builds the Gen7 object set instead. It has 15 target-missing headers. Therefore its A630 table/source presence is not proof that its A6xx implementation is compiled or directly reusable for Beryllium.
- Correct donor decision: Akedore-neo 5.4.302 is the actual Beryllium A630 KGSL implementation base and includes SDE/DTS. arter97 5.10.251 is limited to same-major API/header patterns and selected code comparison; do not call it a ready A630 build donor.
- Both reports are static inventories only. Neither donor has been merged or compiled against the target 5.10.3 tree.


## Corrected KGSL dual-donor audit — 2026-12-15

[Run 49640721362](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) completed SUCCESS; artifact `16927802345`. The corrected Git-tree-backed Kbuild inventory reports zero unresolved source objects for both donors.

Akedore-neo 5.4.302 has 105 KGSL files, 227 SDE files, seven Beryllium DTS variants, 18 A6xx source files and 11 A6xx Kbuild objects including `adreno_a6xx`; A630 device symbol is present. Its missing target header count is 11. arter97 5.10.251 has 133 KGSL files and 19 A6xx-named source files, but zero A6xx Kbuild objects at this pinned commit; its 15 missing headers make it a source/API comparison only, not a verified active A630 donor. Akedore remains the Beryllium base.

The per-header triage is tracked in `docs/KGSL_DEPENDENCY_MATRIX.md`. Before Stage B, finish clock-provider API mapping, QMP controller/binding verification, ION import semantics and secure-buffer provider dependencies. No KGSL code has been imported or compiled. Build #26 remains the only baseline build PASS; physical boot remains NOT TESTED.


## ZAP loader dependency decision — 2026-12-15

The Beryllium 5.4 KGSL donor uses `subsystem_get(name)` to load the A630 ZAP shader. Rather than bulk-porting MSM subsystem restart/PIL, the plan is to adapt the 5.10.251 generic KGSL MDT/PAS loader (`qcom_mdt_load` + `qcom_scm_pas_auth_and_reset` + target `qcom_scm_pas_shutdown`). Those APIs exist in the pinned 5.10.3 source; Arrosos13 vendor contains `a630_zap.mdt` and its segment files. A reserved-memory DT region must be sized from MDT program headers before the code is enabled. This is a planned adaptation, not yet implemented.


## KGSL platform provider audit — 2026-12-15

[Run 49642399799](https://github.com/synarwars/SynThink-5.10/actions/runs/49642399799) passed; artifact `16928282591`. The target 5.10.3 source already has QCOM MDT loading and SCM PAS auth/shutdown APIs, allowing a planned ZAP loader adaptation without importing full SSR/PIL. It still lacks MSM QMP mailbox, Qualcomm clock helper APIs and the donor secure-buffer provider. The next implementation remains an isolated A6xx KGSL port; SDE is separate.


## Firmware baseline matched to ROM — 2026-12-15

Firmware audit confirms the V12.0.3.0.QEJMIXM package matches the Arrosos13 vendor fingerprint exactly (`Xiaomi/beryllium/beryllium:10/.../V12.0.3.0.QEJMIXM:user/release-keys`). The second `moded.mi.8.firmware.zip` package targets older V12.0.1.0 and is not interchangeable. Installer scripts were statically inspected only; no flashing or execution occurred. The vendor partition separately contains A630 GMU/SQE/ZAP firmware required for KGSL. V12.0.3.0 is the firmware compatibility reference; actual device partition state must be checked before any firmware operation.


## Compiled Arrosos13 Linux 4.9 KGSL UAPI layout audit — 2026-12-15

The corrected compiled-layout audit [run 49643989278](https://github.com/synarwars/SynThink-5.10/actions/runs/49643989278), artifact `16927633569`, successfully compiled all three UAPI probes (ROM Linux 4.9.337, Beryllium donor 5.4.302, same-major reference 5.10.251).

- ROM 4.9 → donor 5.4: all 55 common KGSL ioctl numeric values are unchanged; all 50 common ioctl-referenced structure sizes match.
- ROM 4.9 → 5.10.251: same 55/55 ioctl values and 50/50 common structure sizes match.
- Donor 5.4 → 5.10.251: 62/62 common ioctl values and 56/56 common structure sizes match.
- This is a compiled 64-bit size/value check only, not a 32-bit compat or semantic-field-layout proof. The 4.9 legacy ION UAPI differs materially and must be preserved/audited separately.
- The target 5.10.3 still lacks the vendor-facing KGSL and MSM ION UAPI headers. No driver or UAPI code has been imported yet.

Detailed report: `docs/KGSL_ROM_4.9_UAPI_COMPATIBILITY.md`. CI gate added to require all three probes to compile and the ROM common ioctl/structure checks to remain unchanged before KGSL backport proceeds.


## MSM QMP mailbox provider audit — 2026-12-15

The A6xx GMU needs the donor's `qcom,qmp-mbox` mailbox controller, not merely the target's existing AOSS QMP support. Akedore 5.4 provides `drivers/mailbox/msm_qmp.c`, `include/linux/mailbox/qmp.h`, `CONFIG_MSM_QMP`, and `msm_qmp.o` wiring. Target 5.10.3 has `CONFIG_MAILBOX=y` and `CONFIG_QCOM_AOSS_QMP=y`, but lacks the MSM QMP controller and packet header. The donor SDM845 DTS QMP AOP node uses shared memory at 0x0c300000, IRQ register 0x1799000c, GIC SPI 389, IRQ mask 1 and descriptor offset 0; target DTS lacks this node. Its APSS shared mailbox node is not proof of AOP QMP support.

The donor QMP controller's IPC logging calls are diagnostic-only. The minimal port can replace them with standard kernel logging instead of importing IPC logging, while preserving QMP protocol behavior. Exact DTS register/IRQ mapping still requires board-level confirmation. See `docs/KGSL_QMP_MAILBOX_AUDIT.md`. No source or DT changes have been applied yet.


## 32-bit KGSL compat dispatch gap found — 2026-12-15

The ROM 4.9.337 and Akedore 5.4.302 Beryllium trees both enable `CONFIG_COMPAT=y`, and the pinned 5.10.3 target defconfig also enables it. Their KGSL compat dispatch tables are not functionally interchangeable without review.

The ROM 4.9 KGSL compat table maps handlers for seven sparse/GPU-object ioctl IDs that the 5.4 donor table lists with `NULL` handlers:
- `IOCTL_KGSL_GPUOBJ_SET_INFO`
- `IOCTL_KGSL_SPARSE_PHYS_ALLOC`
- `IOCTL_KGSL_SPARSE_PHYS_FREE`
- `IOCTL_KGSL_SPARSE_VIRT_ALLOC`
- `IOCTL_KGSL_SPARSE_VIRT_FREE`
- `IOCTL_KGSL_SPARSE_BIND`
- `IOCTL_KGSL_GPU_SPARSE_COMMAND`

This is a known 32-bit compatibility gap, even though the compiled 64-bit ioctl numbers and common structure sizes match. Do not silently map these to native 64-bit handlers. Inspect the compat structure definitions, pointer/size conversion and native ioctl implementations; either port correct compat wrappers or prove the ROM's 32-bit userspace never uses the affected calls. An automated dispatch-table audit has been added to the KGSL workflow. KGSL import remains blocked until this gap is explicitly resolved.


## Refined 32-bit/native KGSL ioctl gap — 2026-12-15

The automated compat dispatch report [run 49644712865](https://github.com/synarwars/SynThink-5.10/actions/runs/49644712865), artifact `16928778759`, confirms `CONFIG_COMPAT=y` in the target. The ROM 4.9 table has 36 entries; the 5.4 donor has 43. All 36 ROM command IDs are present in the donor table, but seven entries are NULL in the donor compat table.

The seven are not one uniform issue:
- `IOCTL_KGSL_GPUOBJ_SET_INFO`: donor has a native 64-bit handler, but its compat table is NULL; the 4.9 ROM maps a compat call. A correct 32-bit structure/pointer translation is still needed.
- Six sparse commands (`SPARSE_PHYS_ALLOC/FREE`, `SPARSE_VIRT_ALLOC/FREE`, `SPARSE_BIND`, `GPU_SPARSE_COMMAND`) are NULL in both donor native and compat tables. The 4.9 ROM has native and compat handlers. This is missing functionality, not just a compat wrapper omission.

All four Adreno-specific compat handlers match between ROM and donor. The KGSL workflow now asserts the exact known seven-entry delta so it cannot be silently overlooked. Do not claim full 32-bit or sparse ioctl compatibility until the missing behavior is ported or vendor usage is proven absent. See `docs/KGSL_ROM_4.9_UAPI_COMPATIBILITY.md` and generated `KGSL_COMPAT_DISPATCH.md`.


## Arrosos13 vendor GPU/display ABI audit — 2026-12-15

ROM Release Audit [run 49645277855](https://github.com/synarwars/SynThink-5.10/actions/runs/49645277855), artifact `16928739841`, inspected vendor ELF binaries and Adreno firmware. It confirms 32-bit ARM and 64-bit AArch64 `libgsl.so`, GLES/Vulkan, hwcomposer and gralloc. Both libgsl variants export legacy sharedmem phys/virt allocation, bind, GPU command and GPUOBJ import routines; strings include sparse ioctl identifiers. This is a strong warning that the donor's six disabled sparse ioctl paths cannot be assumed unused. Static symbols/strings do not prove runtime calls, so inspect call sites and validate before deciding.

The vendor hwcomposer depends on SDM/SDE user libraries. The current baseline uses upstream DRM/MSM DPU, not the vendor SDE/MDSS ABI. A separate SDE/MDSS dependency audit is required for full display boot. Details: `docs/KGSL_VENDOR_GPU_ABI.md`.

The refreshed audit now parses raw ELF32 MDT program-header flags to identify `QCOM_MDT_RELOCATABLE` and compute the loader's page-aligned size. The resulting ROM audit run is pending; do not size or add the reserved-memory node until that evidence is available.


## SDM845 SDE/MDSS audit stage opened — 2026-12-15

The Arrosos13 vendor ELF audit confirms the SDM845 HWC/gralloc/SDM user stack, while the ROM DTB advertises the Qualcomm SDE/MDSS binding. The pinned 5.10 baseline has upstream DRM/MSM DPU instead; no drop-in ABI equivalence is assumed. A separate static source/Kbuild/include audit is now wired into the KGSL reference workflow via `tools/audit_sde_reference.py`, with the SDE plan in `docs/SDE_BACKPORT_PLAN.md`. No SDE code has been imported or enabled. The ext4-first boot objective remains unchanged.


## SDE audit workflow trigger correction — 2026-12-15

The KGSL/SDE reference audit workflow path filters previously contained a single quoted entry combining `tools/audit_kgsl_compat.py` and `tools/audit_sde_reference.py`. GitHub Actions treats that as one literal path, so edits to either individual script would not reliably trigger the audit. The filter is now split into separate paths and `docs/SDE_BACKPORT_PLAN.md` is included. Change committed as `53a9599758080f700950af152342f0d1e8fb1002`. Validation is pending in KGSL/SDE audit run #78 and source audit run #275.

The latest completed KGSL/SDE audit #77 passed all existing static donor, provider, UAPI and compat checks. This remains an inventory/ABI audit only: no SDE or KGSL source has been imported or compiled into the target kernel. Linux 5.10 Image.gz build and physical POCO F1 boot are still not verified. Keep ext4 as the first-stage filesystem target and preserve the Arrosos13 Linux 4.9 userspace/vendor ABI.


## KGSL/SDE audit #78 findings and audit corrections — 2026-12-15

KGSL/SDE audit #78 completed successfully (run 49647435850, commit 53a9599758080f700950af152342f0d1e8fb1002). The static donor comparison confirms the Beryllium 5.4.302 reference contains 227 techpack/display files and 52 SDE core objects gated by CONFIG_DRM_MSM_SDE. It also confirms the target baseline currently has upstream DRM/MSM DPU, no techpack/display tree, CONFIG_DRM_MSM=y and CONFIG_DRM_MSM_SDE unset. The report is inventory only, not proof of source compatibility or a successful build.

Review of the emitted report exposed two audit blind spots before any source port: (1) Kbuild object paths such as rotator/* and hdcp/* are relative to the MSM display directory but their source files can live in sibling techpack/display/rotator and techpack/display/hdcp directories; (2) the target sparse checkout omitted include/drm, making DRM header availability checks incomplete. The SDE audit now searches both the MSM subtree and sibling display root for object sources and expands local include candidates. The KGSL/SDE workflow now checks out include/drm for the target. These are audit-quality fixes only; no kernel source or config was changed.

Commits: 6b7d9a86004fb08bec2f35ea1dd617181b93d821 (SDE object/include audit); 36302d95ff2910af2bb1c510c37ef73d780aa703 (target include/drm sparse path). Validation is pending in the newly triggered workflow runs. Do not begin SDE source import until the corrected audit reports zero unexplained Kbuild objects and every missing header/local include is classified. Preserve the ext4-first boot plan and Linux 4.9 ROM/vendor ABI. No Image.gz build or physical device boot has yet been demonstrated.


## SDE audit follow-up — Git-tree based header resolution — 2026-12-15

The corrected SDE audit in run #79 now resolves all 139 ordinary Kbuild object entries (0 unresolved); the 52 SDE core objects remain explicitly inventoried. It still reported two HDCP local includes unresolved because the donor header is actually under `techpack/display/include/uapi/display/hdcp/`. Run #80 also showed 41 target headers as missing, but the audit was still relying on sparse working-tree files for existence checks, so that result could be contaminated by sparse-checkout scope. The audit has now been changed to query Git tree path inventories for both target and donor, independent of checked-out blobs, and its local include resolver now checks the exact `include/uapi/display` location. This is a measurement correction only; no driver source has been ported. Commit: `07f1401b054297c525a9576ec1e1bd397a1396a0`. Await the next KGSL/SDE run before treating the header inventory as authoritative.


## Latest source/ROM compatibility checkpoint — 2026-12-15

- Full source tree audit #283 ([run 49649176347](https://github.com/synarwars/SynThink-5.10/actions/runs/49649176347)): SUCCESS. Pinned Linux 5.10.3 source/submodules, GPU/Android ABI source inventory, AnyKernel3 template, build-script syntax, audit-script syntax, KVM patch dry-run and source manifest checks passed. This is not a new kernel build.
- KGSL/SDE reference audit #82 ([run 49649113363](https://github.com/synarwars/SynThink-5.10/actions/runs/49649113363)): SUCCESS. KGSL 64-bit UAPI: 55 common ioctl numbers and 50 common structure sizes match ROM 4.9.337 and both donors. Seven KGSL compat/sparse dispatch gaps are detected explicitly, not treated as passed functionality.
- KGSL/SDE reference audit #83 ([run 49650857425](https://github.com/synarwars/SynThink-5.10/actions/runs/49650857425)): SUCCESS. Pinned SDE donor inventory and exact 30 missing target headers are validated; 139 donor Kbuild objects and 52 SDE core objects resolve; no SDE code is imported or enabled.
- SDE missing-header triage: `docs/SDE_DEPENDENCY_CLASSIFICATION.md`. The classification remains preliminary until exact config guards/call sites are verified.
- New ION blocker: ROM 4.9 generic ION ioctl/structure ABI differs from target 5.10.3. The KGSL UAPI pass does not imply ION compatibility. See `docs/KGSL_ROM_4.9_UAPI_COMPATIBILITY.md`; a compiled 32/64-bit ION probe and vendor caller inventory are required before KGSL memory import.

### Current implementation boundary

- Build #26 remains the immutable Linux 5.10 baseline; do not replace its pinned kernel source.
- No KGSL or SDE driver source has been ported into the target yet.
- No secure-buffer/QTEE success stubs, firmware writes, or system/vendor partition writes are allowed.
- The boot goal remains Linux 5.10 on the Arrosos13 ROM with its Linux 4.9-era boot/vendor environment and ext4 first-stage mounts.
- Physical POCO F1 boot: **NOT TESTED**. Build pass, source-audit pass, and boot pass are separate milestones.


## ION ABI verification framework — 2026-12-15

- Added `tools/audit_ion_uapi_layout.py` to cross-compile legacy ION UAPI declarations for ARM32 and ARM64 across the pinned ROM 4.9, Beryllium 5.4 donor and Linux 5.10.3 target.
- Added the probe to KGSL/SDE CI and artifact reporting. The CI result is pending; do not call this gate passed until both ROM and donor compile for both ABIs and the report is inspected.
- The probe is intentionally audit-only. It does not port ION, enable KGSL imports, or prove proprietary vendor ioctl semantics.
- Current verified milestones remain Build #26 PASS and source audits #283 / KGSL-SDE #83 PASS. Physical POCO F1 boot remains NOT TESTED.


## ION ABI probe status — 2026-12-15

- First ARM32/ARM64 ION probe attempt: KGSL/SDE run [49651731157](https://github.com/synarwars/SynThink-5.10/actions/runs/49651731157) — FAILED at the new ION cross-compile step. The preceding KGSL UAPI checks passed; the ION probes did not compile, so no ION ABI comparison is accepted.
- The probe now prints captured compiler diagnostics, and the workflow fetches full ARM architecture include trees. These corrective changes are committed, but a new successful run has not yet been verified.
- Do not proceed to KGSL memory-import or SDE source integration based on this failed probe. Keep the ION ABI gate closed; no fake-success stubs or secure allocation paths.
- Baseline Build #26 remains unchanged and passed. Physical POCO F1 boot remains NOT TESTED.


## Structural completeness stage — 2026-12-15

- User priority updated: defer Image.gz, repackaging and flashable packaging until the full kernel/board/Android dependency structure is audited.
- Added [KERNEL_STRUCTURE_COMPLETENESS.md](KERNEL_STRUCTURE_COMPLETENESS.md), a subsystem matrix for ARM64/SDM845 core, board/DTB and reserved memory, UFS/ext4/dm-verity, Qualcomm clocks/regulators/interconnect/RPMh/SMMU, Binder/ashmem, GPU/display, touch/input, USB, thermal/power, connectivity, audio, camera/media and module/firmware delivery.
- Added tools/audit_kernel_structure.py and source-audit CI invocation to check pinned source paths, selected beryllium defconfig options, and board/SoC DTS declarations. This is a static completeness gate, not a build or runtime probe test.
- Initial ION probe failures were audit-tool issues (missing generic UAPI headers, macro filtering and ELF extraction) and are superseded by the stricter successful ARM32/ARM64 run #49654887737. The pinned kernel sources remain untouched.
- Current hard blockers: physical board revision/DTB choice; exact reserved-memory map comparison; legacy ION + KGSL/SDE vendor ABI; SDE dependency closure; runtime verification of UFS/PMIC/clocks/interconnect/SMMU/ext4 and Android init.
- Build #26 remains the compile baseline. Image.gz is deliberately deferred in this stage; physical boot remains NOT TESTED.


## Verified ION ABI and Android 13 source gap — 2026-12-15

- KGSL/SDE audit [#49654887737](https://github.com/synarwars/SynThink-5.10/actions/runs/49654887737) passed all steps, including a compiled ARM32/ARM64 ION ABI probe with assertions for the actual ROM legacy ioctl set and donor 5.4 modern ioctl set.
- Confirmed ION layout mismatch: ROM 4.9 versus donor 5.4 allocation-data sizes are 20 vs 24 bytes (ARM32) and 32 vs 24 bytes (ARM64); prefetch-data sizes are 16 vs 24 and 32 vs 24 bytes. ION_IOC_ALLOC numeric values differ on both ABIs. ROM legacy FREE/MAP/SHARE/IMPORT/CUSTOM/SYNC and MSM cache/prefetch operations are not supplied by the donor's modern UAPI.
- KGSL/SDE static source/Kbuild audits passed, but GPU memory integration remains BLOCKED pending proprietary vendor call-site inventory and a real legacy ION compatibility implementation. No fake-success ioctl stubs.
- New structural review identifies the target base as Linux 5.10.3, while AOSP Android 13 ACK has a 5.10.257 maintenance reference. ACK delta audit is required for Android core patches; no wholesale rebase is authorized yet.
- Boot compatibility audit #49653499413 passed and published the ROM/Build #26 reserved-memory comparison report. The actual carveout ranges still need review; report-generation success is not range-compatibility proof.
- Image.gz and repackaging remain deferred. Build #26 is unchanged; physical POCO F1 boot remains NOT TESTED.


## BakaSU / ReSukisu root integration gate — 2026-12-15

- Added `docs/BAKASU_INTEGRATION_AUDIT.md` for the requested BakaSU `v4.2.0-rc3` release (release page identifies commit `239e1e8`).
- Upstream documents non-GKI integration through `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`; GKI2 Tracepoint Syscall Redirect is not selected for this custom non-GKI Beryllium kernel.
- BakaSU is the current downstream name of ReSukiSU; treat these as one root lineage. Magisk remains a separate boot/ramdisk validation path.
- SUSFS is not included in the base root stage: upstream warns that Non-GKI SUSFS needs a separately audited backport.
- No BakaSU source has been copied or enabled yet. Exact release kernel tree, setup script, hook call sites, Kconfig/Kbuild closure and manager UAPI handshake remain pending.
- Root integration is deliberately isolated from UFS/DT/GPU/display/thermal changes and waits for a known-good baseline build/boot.


## Build verification correction — 2026-12-15

- Main-branch Build #164 ([run 49671857413](https://github.com/synarwars/SynThink-5.10/actions/runs/49671857413)) completed kernel compilation and generated `vmlinux`, the Beryllium DTB, resolved config, module inventory and SHA256 manifest. The failure was in the final custom FDT identity verifier, not in compilation: the Python parser searched for the two-byte text sequence `\\0` instead of the NUL byte terminator, producing `Malformed FDT node name`.
- Minimal correction committed to main as `70c68bc71be2badfa5e4bcc01ac9a342b9af376b`: change both FDT node-name and strings-block terminator searches to the actual NUL byte literal. No kernel source, config, DT or driver code was changed.
- Validation rerun #165 ([run 49673989226](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226)) was started automatically; result is pending at this checkpoint. Do not mark the correction verified until the rerun completes.
- Build #164 reported zero loadable modules. The current workflow permits an empty module list when selected drivers are built-in; still verify the resolved config and boot-critical driver coverage rather than interpreting zero modules as full driver completeness.
- The current workflow step is labeled Image.gz deferred and checks vmlinux + DTB only. Keep the explicit user constraint: no Image.gz, repackaging or flashable ZIP until structural/ABI gates are accepted.


## Staging build guard — Image.gz remains deferred — 2026-12-15

- Updated the staging `work/full-source-bootstrap` build workflow to be manual-dispatch only; source/doc pushes no longer start a kernel build unexpectedly.
- Changed the staging compile target from `Image.gz dtbs` to `vmlinux dtbs`. The workflow now verifies and collects `vmlinux`, the Beryllium DTB, config and checksums only.
- Removed stale Image.gz assertions and artifact-copy logic from the staging build script/workflow. This is a guard against accidentally producing or publishing Image.gz before the user's structural/ABI audit gate is accepted.
- These are build-framework changes only. No kernel source, defconfig, DTS or driver code was modified. The staging workflow has not been manually dispatched or compile-verified after this edit.


## Build #165 verified and next closure gate opened — 2026-12-15

- Corrected the previous pending status: Build #165 [run 49673989226](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226) is **SUCCESS**; all 10 main steps completed, including toolchain, pinned source checkout, compile, config/output/FDT/checksum verification and artifact upload.
- Exact source commit used by CI: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- Actual build command in the successful run: `vmlinux modules dtbs`. Verified Beryllium DTB size 87,818 bytes; board ID `(69,0)` = MP v2.1; MSM ID `(321,131073)`.
- Resolved config checks passed for ext4, initramfs, Android, DWC3/Type-C, I2C/QUP, NT36XXX, Tianma NT36672A panel, thermal, CPUFreq, PSI/cgroups, LLCC/RPMh/GENI/SMEM/SMP2P and other required baseline symbols.
- Module inventory: zero loadable modules. This means this output is built-in-only; it does not prove the full Arrosos13 hardware set is implemented or probes successfully.
- The successful #165 run did not generate Image.gz, boot.img or flashable ZIP. Image.gz remains deferred. Build #26 remains a separate historical Image.gz baseline.
- Added `docs/ARROSOS13_BOOT_CRITICAL_CLOSURE.md` with the next audit work packages: physical board ID + reserved memory; UFS/ext4/Android core; KGSL/SDE/ION; NVT/FTS/panel; thermal/CPU/USB/charging; camera/audio/connectivity; BakaSU and Magisk.
- Important known blockers remain: physical board revision unknown; reserved-memory range acceptance pending; KGSL/SDE vendor ABI mismatch; legacy ION incompatibility; KGSL compat/sparse ioctl gaps; runtime probe and physical boot not tested.
- BakaSU release tag is pinned to exact GitHub tag commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. The exact release kernel tree/hook sites still need auditing; no root code is integrated. Magisk is a separate ramdisk path.
- Current stage is audit/closure only. No Image.gz, repackaging, flashable ZIP, firmware write or system/vendor write.


## Verified current checkpoint — 2026-12-15 (session continuation)

- Main Build #165 ([run 49673989226](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226)) is now confirmed COMPLETED / SUCCESS. Steps 1–10 all passed: source checkout, pinned toolchain, Linux 5.10.3 compilation, Beryllium DTB, resolved config/output verification, diagnostics and artifact upload. This build outputs `vmlinux` + DTB only; no Image.gz and no boot image.
- Staging source audit #339 ([run 49674205164](https://github.com/synarwars/SynThink-5.10/actions/runs/49674205164)) COMPLETED / SUCCESS. It passed pinned source-tree completeness, GPU/Android ABI static inventory, kernel structure audit, upstream AnyKernel3 template validation, build-script syntax and KVM patch dry-run.
- Staging source-audit runs #340–#342 were cancelled by newer pushes under the workflow's `cancel-in-progress` policy. Run #343 is queued for the newer documentation/source-manifest commits. These are not kernel build failures.
- Current staging HEAD when checked: `5c2fde7f4373147a1f8d4fd9f660adcfc0296cb9`.
- The Arrosos13 boot-critical closure document now records the critical unresolved risks: physical board ID, reserved-memory range review, UFS/PHY/provider runtime validation, KGSL/SDE versus DRM/DPU vendor ABI, legacy ION semantics, FTS driver evidence, Magisk/BakaSU and physical boot. Build success does not close these gates.
- Source manifest corrected to reflect the actual staging target `vmlinux dtbs` (not `modules`) and the actual host/target compiler split.
- BakaSU audit formatting corrected; exact tag commit remains pinned at `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. No BakaSU kernel code is integrated.
- No kernel source, defconfig, DTS, firmware or ROM partition was modified in this continuation. Image.gz, boot repacking and flashable ZIP remain deferred.


## Latest cross-branch verification — 2026-12-15

- Main Build #165 ([run 49673989226](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226)) completed successfully. It verified AArch64 `vmlinux`, the MP v2.1 Beryllium DTB/FDT identity, resolved config and checksums; the run uploaded diagnostics. This is compile/DTB verification, not a physical boot.
- Main Build #165 reports zero loadable modules. Treat this as a built-in-driver model only for the selected config; it is not evidence that every vendor hardware driver is implemented.
- Staging Run #166 ([run 49674140979](https://github.com/synarwars/SynThink-5.10/actions/runs/49674140979)) failed after `vmlinux` linked because that commit still asserted `Image.gz` existed. The user explicitly deferred Image.gz, so this was a stale workflow assertion, not a kernel compile failure.
- The staging branch subsequently removed the `Image.gz` assertion and artifact logic, changed the target to `vmlinux dtbs`, and made the workflow manual-dispatch only. The current staging head has not yet been manually dispatched; its correction is pending validation.
- Main and staging are separate branches with different workflow histories. Do not treat the staging Run #166 failure as a regression of main Build #165.
- Next priority remains board revision + reserved-memory + bootloader DTB contract, followed by the ION/KGSL/SDE vendor ABI blockers. No boot image, flashable package, or physical boot has been validated.


## Next compatibility gate findings — reserved memory and touchscreen — 2026-12-15

- Added `docs/RESERVED_MEMORY_RECONCILIATION.md` with exact ROM/Build #26 ranges from boot compatibility artifact 16933861045. Fourteen exact ranges match; the ROM XBL range starts 1 MiB earlier than Build #26's range; Build #26's split removed-region reservation extends 2 MiB beyond the ROM's removed_region. ROM-only splash/ramdump/ramoops and Build-only RMTFS require ownership review. Reserved-memory gate is BLOCKED; no DTS edits made.
- Added `docs/TOUCHSCREEN_PANEL_AUDIT.md`. Pinned defconfig enables NVT NT36XXX, whose chip table includes NT36672A, but its OF match is novatek,nt36525 while ROM selected FDT advertises novatek,NVT-ts. The Beryllium DTS contains a TODO questioning the controller compatible.
- ROM selected FDT also advertises focaltech,focal. Pinned source has generic EDT-FT5x06 support, but it is not selected in beryllium_defconfig and its binding does not match focaltech,focal. STMFTS is STMicroelectronics and must not be mistaken for FocalTech.
- Actual physical board ID, panel ID and touch IC ID remain unknown. No panel, touchscreen, DTS, reserved-memory or kernel source changes were made.
- Build #165 remains the verified compile checkpoint; no physical boot result exists. Image.gz and boot packaging remain deferred.


## Session continuation — board and BakaSU release audit — 2026-12-15

- Main Build #165 remains confirmed SUCCESS: run 49673989226, pinned Linux 5.10.3, vmlinux + Beryllium DTB + resolved config + diagnostics/checksums. This is not a physical boot.
- At the last check, main Build #167 (run 49677057384) was IN PROGRESS during Neutron Clang setup; Build #168 (run 49677076629) was QUEUED. These must be rechecked before claiming current main is green.
- Staging source audit #348 (run 49676858070) had passed pinned Linux 5.10 source completeness and was running the GPU/Android ABI source audit; final artifact/AnyKernel3/script gates were pending. Subsequent pushes may cancel it under concurrency policy; cancelled audit runs are not kernel compile failures.
- Added `docs/BERYLLIUM_BOARD_RESERVED_MEMORY_AUDIT.md`: P2 v2.1 board/MSM identity matches between supplied Beryllium ROM DTB candidate and Build #165 generated DTB, but physical board selection remains unknown. XBL 2 MiB reservation is corroborated by an upstream Beryllium-specific patch; the current SynThink generic sdm845.dtsi patch placement requires review.
- Re-fetched exact BakaSU v4.2.0-rc3 release `kernel/setup.sh` and `kernel/Kconfig` at commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. The release setup script still clones the old ReSukiSU URL, pulls moving branch state and edits Makefile/Kconfig; do not run it unreviewed. Release Kconfig defaults the hook choice to Tracepoint, so Manual Hook must be selected explicitly for this non-GKI kernel.
- BakaSU kernel source is not integrated. Magisk boot/ramdisk is not tested. SUSFS remains a separate non-GKI backport gate.
- No kernel source, defconfig, DTS, firmware, boot image or ROM partition was changed in this continuation. Image.gz remains deferred.


## Vendor XBL reserved-memory port — 2026-12-15

- Pinned Aozora Linux 4.9.337 reference `sdm845.dtsi` confirms `xbl_region@85d00000` with `reg = <0 0x85d00000 0 0x200000>`; the adjacent hyp reservation ends at 0x85d00000.
- The selected 5.10 base DTSI had `xbl_mem@85e00000` with only 0x100000, leaving the first MiB of the vendor XBL range unreserved.
- Added `patches/beryllium/0002-match-xbl-reservation-to-vendor-dtb.patch` and wired the staging build script to apply it idempotently, then verify the exact node and range.
- Patch hunk syntax/context passed a synthetic `git apply --check` fixture. Full pinned-source application and compiled-DTB verification remain pending a manual staging build.
- Corrected the earlier audit arithmetic: vendor `removed_region` is 0x85fc0000 + 0x4b40000. The AOP/CMD-DB/SMEM/TZ split in the Beryllium 5.10 DTS sums to the same total. This is an audit-text correction; do not change the TZ size based on the previous typo.
- No Image.gz target, assertion or artifact is added to this staging workflow. Physical boot remains NOT TESTED.


## Candidate compatibility patches and CI correction — 2026-12-15

- Main branch has experimental, isolated patch candidates for the NVT controller compatible and the XBL reserved range. They are applied only in the CI build workspace, not committed into the pinned kernel submodule:
  - NVT: add novatek,nt36672a OF match, change the Beryllium DTS node to that compatible, and extend the NT36xxx binding schema while retaining novatek,nt36525.
  - XBL: change the shared SDM845 XBL reservation from 0x85e00000 + 0x100000 to 0x85d00000 + 0x200000, matching the selected ROM MP v2.1 FDT.
- The first patch attempts (main build #173–#176) failed at the early patch-format validation step with "corrupt patch" at the NT36xxx binding hunk. This was patch metadata/hunk-count formatting, before kernel source checkout or compilation; it is not a kernel compile failure.
- Corrected hunk counts and synchronized the active .github/patches copy with the reference patches/ copy. Validation builds #177–#180 are in progress at this checkpoint; no patch is accepted until a full build/DTB audit passes.
- Main build workflow is now manual-dispatch only and fetches the pinned Linux commit 8675b51ec28a3feafed4e230dd9f62f11b3d8903 by exact SHA. This prevents repeated expensive builds from every patch push and avoids moving-branch source drift.
- The NVT candidate does not resolve the ROM's separate novatek,NVT-ts compatible string; the exact vendor controller binding still needs device evidence. The XBL candidate does not resolve the other reserved-memory differences (removed_region, splash, ramoops, ramdump and RMTFS).
- No physical boot, Image.gz, boot image, firmware write or system/vendor write is claimed.


## Evidence correction and latest validation queue — 2026-12-15

- Added `docs/ARROSOS13_UFS_EXT4_BOOT_PATH_AUDIT.md`: Arrosos13 boot command line selects `soc/1d84000.ufshc`; first-stage fstab declares system/system_ext/vendor ext4; pinned Beryllium DTS enables UFS controller/QMP PHY and required PMIC rails; Build #165 resolved config has UFS core/QCOM/ICE, QMP PHY, reset/SCM, inline crypto and ext4 dependencies. This is static closure only; UFS link, ICE and actual mounts are not runtime-tested.
- Added `docs/BAKASU_MANUAL_HOOK_SOURCE_AUDIT.md`: exact v4.2.0-rc3 Manual Hook site names were checked against the pinned 5.10.3 source. Hook patches/prototype comparison, auto-hook validation, manager handshake and device tests remain pending. No BakaSU code is integrated.
- Downloaded Build #165 diagnostics and parsed its actual DTB against the Arrosos13 MP v2.1 candidate. Board/MSM identity matches, but Build #165 still contains XBL 0x85e00000 + 0x100000. It predates the XBL patch; do not claim the 2 MiB correction has passed until a newer build artifact proves it.
- Correct arithmetic from Boot Compatibility Audit #7: ROM `removed_region` is `0x85fc0000 + 0x4940000`, ending at `0x8a900000`. Build-side split reservations are contiguous through `0x8ab00000`; the Build-side aggregate span is `0x4b40000`. Do not assign the Build aggregate size to the ROM node. This remains a 2 MiB endpoint difference and the reserved-memory gate remains BLOCKED.
- Main Build #168 and #169 failed before compilation because the XBL patch path was one directory too shallow. Main commit `6af10b2f56df5d29d79aea16f34b6841f979d646` corrected it to `$SCRIPT_DIR/../../patches/beryllium/...`.
- Later main validation run #177 passed patch-format validation, dependency/toolchain installation and pinned source checkout; compile was in progress at the last check. Run #180 was in source checkout. Neither is a successful build yet. Main build workflow was changed to manual-dispatch only to prevent repeated expensive builds on every push.
- No physical boot, Image.gz, boot image repacking, flashable ZIP, firmware or ROM partition write is claimed.


## Device-specific XBL correction and fast patch gate — 2026-12-15

- Revised the main XBL patch to the upstream Beryllium-specific method: delete the generic xbl_mem node only from sdm845-xiaomi-beryllium.dts and add the 0x85d00000 + 0x200000 node there. The shared sdm845.dtsi remains unchanged.
- Added .github/workflows/beryllium-patch-check.yml on main. It fetches exact Linux 5.10.3 SHA, applies NVT + XBL patches, checks binding/DTS symbols, and asserts the generic SDM845 DTSI has no diff. This is a quick patch-validation gate, not a kernel compile or boot.
- Main kernel build remains manual-only and Image.gz remains deferred. A new full compile using the revised device-specific XBL patch must be manually dispatched after the lightweight patch gate passes.


## Latest device-specific patch gate — 2026-12-15

- Main XBL patch was revised to delete the generic xbl_mem node only in the Beryllium DTS and add xbl-mem@85d00000 (2 MiB), leaving shared sdm845.dtsi unchanged. This follows the upstream Beryllium device-specific fix pattern.
- Added main workflow beryllium-patch-check.yml. It fetches exact Linux 5.10.3 commit and applies the NVT and XBL patches, checks schema/OF/DTS content and confirms generic SDM845 DTSI unchanged. Run #1 is pending at this checkpoint.
- Full kernel build is manual-only. Existing #177–#180 builds predate the latest device-specific XBL revision and cannot close it. The next full build must be manually dispatched after patch-check passes.
- Main build source is now pinned by exact SHA 8675b51ec28a3feafed4e230dd9f62f11b3d8903; target is vmlinux + modules + DTBs; Image.gz remains deferred.


## Exact 4.9 vendor touchscreen source found — 2026-12-15

- Pinned Aozora v10 donor commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66. It has the exact focaltech,focal driver (FT8719, e10, embedded firmware/pramboot) and novatek,NVT-ts driver, both enabled in its Beryllium defconfig.
- Donor Beryllium P0 DTS includes NVT at I2C 0x62 and FTS at 0x38, both using GPIO 31 IRQ / GPIO 32 reset, and both share the same panel-rail and pinctrl groups. It carries Tianma NT36672A and EBBG FT8719 panel variants; Tianma is the default. These should be treated as alternative hardware/panel paths until actual phone ID is known.
- The target 5.10.3 has a generic NT36xxx driver with NT36672A chip support, but the OF compatible and reset-gpios mismatch are being corrected in the isolated main patch. It does not replace the vendor NVT firmware/gesture path.
- FTS vendor driver is not yet ported. Donor drivers depend on Xiaomi DRM notifier APIs absent from target 5.10.3. The 5.4 donor notifier shim uses another DRM panel notifier API also absent from target.
- NVT vendor driver requires external novatek_nt36672_e10.fw and hardware-version firmware blobs; these were not found in the inspected Arrosos13 vendor firmware listing or supplied firmware package inventory. The actual device firmware partition remains uninspected.
- Added docs/TOUCHSCREEN_BACKPORT_PLAN.md with full source inventory, API gaps and staged integration sequence. No touchscreen vendor source was copied or enabled in 5.10.


## Latest verified CI checkpoint — 2026-12-16

- Main full kernel Build #180 ([run 49677600669](https://github.com/synarwars/SynThink-5.10/actions/runs/49677600669)) completed SUCCESS. It produced vmlinux, Beryllium DTB, resolved config, module inventory and SHA256 manifest; Image.gz was not built.
- Build #180 used an earlier candidate patch set. It predates the latest Beryllium-only XBL override and the NVT reset-gpios correction. Do not use #180 to claim the latest patches are compile-verified.
- Build #180 resolved config confirms CONFIG_MODULES=y, CONFIG_TOUCHSCREEN_NT36XXX=y, CONFIG_DRM_MSM=y, CONFIG_EXT4_FS=y, CONFIG_F2FS_FS=y, CONFIG_KALLSYMS=y and CONFIG_KALLSYMS_ALL=y. modules.count is 0 because no selected option is =m; the ROM audit found no modules.load file and no vendor_dlkm/odm_dlkm modules. This is not a missing-driver failure; selected drivers are built-in. Module unload is not enabled and needs separate review if any external .ko is later required.
- Build #180 log contains warnings but no compile/link errors. No kernel modules were produced.
- Latest patch validation #11 ([run 49679682248](https://github.com/synarwars/SynThink-5.10/actions/runs/49679682248)) completed SUCCESS against exact pinned Linux 5.10.3 commit 8675b51ec28a3feafed4e230dd9f62f11b3d8903. It applied the NVT driver/schema patch and the Beryllium-specific XBL patch, verified the NVT reset-gpios property, and confirmed shared sdm845.dtsi remains unchanged.
- Latest full-source audit #380 ([run 49679428300](https://github.com/synarwars/SynThink-5.10/actions/runs/49679428300)) completed SUCCESS.
- The latest patch set is now patch-application verified, not yet compile-verified. Main full-build workflow is manual-only; next action is a manual full build with the current patch set. Image.gz remains deferred.
- FTS vendor driver is not yet ported. Exact Aozora v10 4.9.337 FTS/NVT sources are pinned in TOUCHSCREEN_BACKPORT_PLAN.md; FTS remains blocked on a real target DRM panel notifier and panel-specific doze integration.
- BakaSU v4.2.0-rc3 Manual Hook and Magisk remain separate, unintegrated root workstreams. No physical boot is claimed.


## Build artifact completeness correction — 2026-12-16

- Build #180 verified out/vmlinux in the runner and generated its checksum manifest, but the uploaded diagnostic ZIP did not include the vmlinux file because the workflow collector copied only config, DTB, module inventory and SHA256SUMS.
- Fixed main workflow in commit a3160d215cc4536ce05809c1502238cefba1eddd: the verification step now requires out/dist/vmlinux and the artifact collector includes kernel/out/dist/vmlinux. This keeps the uploaded vmlinux available for independent checksum verification.
- The fix is workflow-only and manual-dispatch remains enabled. It has not yet been exercised by a new full build.


## 2026-12-16 — cross-source audit checkpoint

Latest verified source/audit runs on this branch:

- Source audit #393, run 49681428282 — SUCCESS. Pinned Linux 5.10 source completeness, GPU/Android ABI audit, AnyKernel3 template, build scripts and source manifest passed.
- SynThink 5.4.302 reference audit #3, run 49681428281 — SUCCESS. The pinned release source archive and boot references were downloaded and inspected. This donor remains reference-only: user-reported persistent stuttering and non-responsive FTS must not be inherited.
- KGSL/SDE audit #107, run 49655201004 — SUCCESS. The audit compared the Arrosos13 Linux 4.9 UAPI baseline, Beryllium Linux 5.4.302 implementation and same-major Linux 5.10 API reference. This is static source/ABI evidence only; no KGSL or SDE implementation has been merged into the target.
- Baseline builds #177 (run 49677565089) and #180 (run 49677600669) — SUCCESS for their configured compile/DTB validation scope. Build #180 generated DTB verifies XBL reservation 0x85d00000 + 0x200000. It produced zero loadable modules; this remains an explicit packaging/vendor-module gap. No physical boot has been performed.

### BakaSU v4.2.0-rc3 source verification

The requested release tag resolves to exact commit 239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb. The release source confirms Manual Hook is the compatibility path for non-GKI; the default Tracepoint hook is documented as GKI2-only. The release setup script performs moving-branch clone/pull behavior and edits drivers/Kconfig and drivers/Makefile, so it must not be run unmodified. BakaSU kernel source is not integrated; SUSFS remains a separate optional backport. Magisk remains a separate ramdisk/install validation path.

### Current engineering truth

The detailed subsystem state and exact next gates are tracked in `docs/MASTER_HARDWARE_COMPATIBILITY_MATRIX.md`. In short: boot/DTB and UFS/ext4 are partial; vendor Android ABI, KGSL/SDE, FTS/NVT validation, LMK/MGLRU, USB dual-role/charging, camera, audio, modem, BakaSU, Magisk and physical boot remain incomplete or untested. A successful compile is not a boot pass.

Image.gz packaging remains deferred. Preserve the known-good source/build baseline, do not flash firmware or vendor partitions, and require an actual POCO F1 + exact Arrosos13 test before claiming runtime compatibility.


### BakaSU release-source closure update — 2026-12-16

The exact `v4.2.0-rc3` kernel Kbuild, Kconfig, sucompat implementation, setuid hook, LSM hooks and Manual Hook checker were inspected at commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. The release's checker requires explicit hook call names in `fs/exec.c`, `fs/open.c`, `fs/stat.c` and `kernel/reboot.c`; all mandatory call names are currently absent from the pinned Linux 5.10.3 target. Setuid, initrc/read and input hook checks are conditional on their automatic-hook Kconfig options. Underlying target syscall functions exist, but they are only insertion points and are not working BakaSU hooks.

The exact requirements, per-file findings and remaining gates are recorded in `docs/BAKASU_MANUAL_HOOK_SOURCE_AUDIT.md`. No BakaSU code was merged. Do not enable `CONFIG_KSU` until a reviewed patch series satisfies the release checker and a separate build passes. Keep BakaSU built-in Manual Hook, SUSFS separate, and Magisk ramdisk integration independent.


### KGSL Stage B provider audit — 2026-12-16

The next KGSL framework was advanced from donor inventory to direct provider inspection. Target Linux 5.10.3 has SDM845 clock-controller, AOSS QMP, MDT/PAS, Qualcomm SMMU, generic ION and DMA-BUF/fence foundations. It does not have the donor's `qcom_clk_set_flags` / `qcom_clk_dump` API, `struct qmp_pkt`, legacy `msm_ion.h` / CP_PIXEL interface, or secure-buffer `hyp_assign_table` provider. Target `qcom_scm_assign_mem` is not equivalent to the donor secure-buffer API. The target MDT/PAS loader and SCM auth/shutdown APIs may support a carefully verified A630 ZAP-loader adaptation.

Detailed evidence is in `docs/KGSL_STAGE_B_PROVIDER_AUDIT.md`; the dependency matrix was updated. Stage B is PARTIAL and no KGSL/SDE/provider code has been imported. Next gates are clock helper API mapping, AOP mailbox contract, secure VMID assignment design, KGSL SMMU context-bank comparison, legacy ION compat, and ZAP firmware/reserved-memory validation. Do not compile a pretend KGSL by adding headers or fake-success stubs.


## 2026-12-16 — build-script recovery

- Failure source confirmed from Actions job 153075821060: `.github/scripts/build-beryllium.sh` had repeated, corrupted config-check/build blocks and unterminated grep patterns. The reported EOF at line 190 was a symptom of this file corruption.
- Replaced the malformed script with one coherent source-stage sequence: validate pinned kernel/device inputs, apply KVM and Beryllium XBL patches idempotently, prepare pinned BakaSU, configure Android memory prerequisites, verify ext4/BakaSU/ARM32 config, then build `vmlinux` and DTBs only.
- Commit: `989c95c8638cc253c4beca6b6187a662f0bf8514`.
- Explicitly defers `Image.gz`; this script does not create it.
- Next gate: rerun source audit and inspect the complete build job. Config symbol resolution and actual compile remain unverified until CI finishes.


## 2026-12-16 — Build #185 and source audit #455 passed

- Build #185: https://github.com/synarwars/SynThink-5.10/actions/runs/49695319280 — SUCCESS.
- Source audit #455: https://github.com/synarwars/SynThink-5.10/actions/runs/49695334474 — SUCCESS.
- Build commit: `989c95c8638cc253c4beca6b6187a662f0bf8514`; audit commit: `9da8213fb3deaaca923988e4aac2ed751c909efe`.
- Build log confirms final `LD vmlinux`, Beryllium DTB output, `CONFIG_EXT4_FS=y`, `CONFIG_KSU=y`, and `CONFIG_KSU_MANUAL_HOOK=y`.
- Output sizes: vmlinux 324 MiB; Beryllium DTB 86 KiB. The source-stage build explicitly deferred Image.gz.
- Diagnostic artifact: `SynThink-5.10-beryllium-build-diagnostics`, ID `16954165149`, 150,095,875 bytes; SHA-256 `4bea7ce246e804157d1e742e311981dbc82fadf5d4bfcf34a9b972404069f050`.
- Full details: `docs/BUILD_185_SOURCE_STAGE_AUDIT.md`.
- Source audit #455 passed recursive submodule checkout, Linux 5.10 source completeness, BakaSU Manual Hook preparation, GPU/Android ABI source audit, AnyKernel3 validation and build-script/manifest checks.
- This is a source-stage compile pass only. No Image.gz, boot image, physical boot, Android ext4 mount, hardware runtime test, Magisk root test or BakaSU manager/root-grant test is claimed.

## 2026-12-16 — touchscreen upstream reference cross-check

- Added current evidence and upstream references to `docs/TOUCHSCREEN_PANEL_AUDIT.md`.
- Upstream Beryllium work separates shared QUP/GPI-DMA/pinctrl setup from panel-specific Tianma/NT36672A and EBBG/FT8719 touchscreen nodes.
- This reinforces the need to identify the actual panel and controller before enabling or porting either driver. Vendor ROM compatibles `novatek,NVT-ts` and `focaltech,focal` are not automatically covered by upstream compatibles.
- No touchscreen driver, DTS or firmware code was changed. Runtime support remains unverified.

## Current next gate

Continue Arrosos13/Linux 4.9 boot-critical closure, not performance tuning: selected appended FDT and board revision, full reserved-memory ownership/overlap, UFS/ext4 first-stage boot path, legacy vendor ABI, KGSL/SDE/ION dependency providers, panel/touch controller identification, firmware dependencies, and Magisk/BakaSU boot integration. Image.gz remains deferred until each boot-critical blocker has an evidence-based disposition and rollback plan.


## 2026-12-16 — Build #185 DTB artifact independently inspected

- Downloaded diagnostic artifact 16954165149 and inspected the actual generated FDT, not just the build log.
- Recomputed SHA-256 values match the artifact manifest: DTB `aabfaec7dd6852df1d81393b795a48429edfe2fa7b19b59542a33521d72da540`; vmlinux `00cc24588546034c4a152b0b0ece5999c23294f7e3786a8b3f7a9e4b7ec6c9cb`.
- Generated DTB board/MSM IDs match the Arrosos13 Beryllium P2 v2.1 candidate. The patched XBL range `0x85d00000 + 0x200000` is present.
- Parsed 21 reserved-memory `reg` intervals; no pairwise overlaps were found within the generated DTB.
- This does not resolve firmware ownership or ROM-vs-target differences, and it does not prove the bootloader selects this exact appended FDT. Reserved-memory gate remains BLOCKED pending complete ROM FDT reconciliation and physical board evidence.
- Detailed result: `docs/BERYLLIUM_BOARD_RESERVED_MEMORY_AUDIT.md`.


## 2026-12-16 — resolved-config gap audit

- Added `docs/BUILD_185_CONFIG_GAP_AUDIT.md`, based on the actual Build #185 `kernel.config`, not assumed defconfig values.
- Confirmed enabled: ext4/F2FS, Binder/ashmem, PSI/memcg/zRAM, BakaSU Manual Hook, Qualcomm CPUFreq HW, generic thermal, DRM/MSM DSI, UFS/QCOM and USB gadget/Type-C frameworks.
- Confirmed unresolved: vendor KGSL/SDE/legacy ION ABI (DRM/MSM is not a drop-in replacement); QCOM_TSENS unset; DWC3 host/dual-role and Qualcomm PMIC Type-C not selected; charger/gauge provider unresolved; camera ISP/ICP/vendor ABI unproven; FTS not selected; NVT selected but unproven at runtime.
- No Kconfig or driver changes were made. The audit records gaps and next source/DTS/firmware checks; do not enable missing symbols without dependency closure.
- Current priority remains graphics/vendor ABI, then board thermal/charger/USB, camera, and panel-specific touch.


## 2026-12-16 — Build #187 and Source Audit #467 verified

- Build #187: https://github.com/synarwars/SynThink-5.10/actions/runs/49697748464 — SUCCESS. Diagnostic artifact ID 16954341472; ZIP SHA-256 `7e928cfbe7f41cbbd69ebf136d135bccfc9ea9cb9d98017f02fccaae6c5ca33e`.
- Source Audit #467: https://github.com/synarwars/SynThink-5.10/actions/runs/49697748383 — SUCCESS. GPU/ABI source-audit artifact ID 16953941874.
- Build log confirms the artifact collector copied `vmlinux`, Beryllium DTB and resolved config and uploaded seven diagnostic files. Image.gz was not generated.
- Added `docs/BUILD_187_SOURCE_STAGE_AUDIT.md` with verified results, remaining blockers and next work order.
- LZ4 audit #7 (49697604599) and #8 (49697748381) both SUCCESS; recorded in `docs/LZ4_COMPATIBILITY_PLAN.md`. This is host CLI/round-trip validation only; kernel in-tree LZ4 remains unchanged.
- The next technical stage remains KGSL Stage B provider closure (clock-regmap, MSM QMP/AOP ownership, secure VMID, SMMU, ION compat and A630 ZAP memory). Do not import KGSL/SDE source or add stubs until provider semantics are closed.
- Other open gates: FTS vendor driver/notifier and exact NVT binding/firmware; TSENS/PMIC charger/gauge; USB host/dual-role and Type-C; camera ISP/ICP; memory pressure/stutter; BakaSU hook integration and Magisk ramdisk; exact board/FDT/reserved-memory ownership.
- Build/source audit success is not physical boot. POCO F1 + exact Arrosos13 boot, ext4 mount, graphics, touch, thermal, charging, camera, USB transfer, suspend/resume and root tests remain NOT TESTED.
- Image.gz, boot image repackaging, flashable ZIP and partition writes remain deferred.


## 2026-12-16 — KGSL A630 / SDE / ION source audit

- Added `docs/KGSL_A630_SDE_ION_VENDOR_ABI_AUDIT.md`.
- Checked the pinned Linux 5.10.3 source directly: `drivers/gpu/msm/Kconfig`, `drivers/gpu/msm/Makefile` and `drivers/gpu/msm/kgsl.h` are absent. The GPU Makefile only wires DRM/VGA paths; `drivers/gpu/drm/msm/Kconfig` is the separate DRM/KMS implementation.
- Compared the Linux 4.9.337 Aozora Beryllium donor: it has `QCOM_KGSL`, a multi-object KGSL core/A6xx driver, GMU/HFI, MMU, power-control and devfreq governor dependencies, plus `msm_kgsl.h` ABI headers.
- Target Beryllium DT describes Adreno 630 + GMU + SMMU + OPP/interconnect + A630 ZAP firmware. Hardware description does not supply the missing KGSL driver or guarantee userspace compatibility.
- Decision: KGSL/SDE/ION compatibility remains BLOCKED. No source, config, firmware or DTS was changed. No stubs or blind Kconfig enables.
- Next: capture exact Arrosos13 graphics userspace, compare KGSL UAPI/ioctls and ION heap ABI, close GMU/SCM/secure VMID/SMMU/firmware/clock/interconnect dependencies, then plan a staged 5.10 port.
- Build #187 and Source Audit #467 are SUCCESS; they do not close this graphics ABI gap or prove physical boot. Image.gz remains deferred.


## 2026-12-16 — Build #214 and Source Audit #580 verified

- Build #214: https://github.com/synarwars/SynThink-5.10/actions/runs/49721318188 — SUCCESS on commit `bfdeb8818e43c33cd0dc0017e62d0251d33899e1`.
- Source Audit #580: https://github.com/synarwars/SynThink-5.10/actions/runs/49721271179 — SUCCESS on commit `0e8bf72f70996bcacb09ed7378cfbe69d5188041`.
- Build job 153165325340 completed all steps: pinned recursive source checkout, source verification, Neutron Clang setup, `vmlinux` link, Beryllium DTB generation, config/DTB checks and artifact upload.
- Artifact: `SynThink-5.10-beryllium-build-diagnostics`, ID `16964043440`, 150,218,338 bytes. ZIP SHA-256: `78b968286d85c3209fb194f26061367b42f981af2a212ed6cbe6fe4f2c51bc51`. Contents include vmlinux (324 MiB), Beryllium DTB (86 KiB), resolved kernel.config, source/submodule metadata and build diagnostics.
- Build log explicitly shows `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_SETUID_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_INITRC_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y`; BakaSU objects were compiled and included in `drivers/kernelsu/built-in.a`, and the final `vmlinux` link succeeded. This is a meaningful compile integration pass, not proof of manager handshake, root grant, module behavior or physical boot.
- Both touchscreen objects `nt36xxx.o` and `edt-ft5x06.o` were compiled. This does not validate the selected physical panel, ROM-compatible binding, firmware, power sequencing, suspend/resume or DT2W/DT2S.
- Source Audit #580 checked NVT applicator source context, pinned BakaSU release preparation/config/Kbuild checks, full kernel source structure and GPU/Android ABI. GPU audit still reports no `QCOM_KGSL` Kconfig symbol or KGSL source/Makefile entries; DRM/MSM is not an equivalent vendor KGSL ABI.
- Build emitted non-fatal warnings including existing IPv6 default-init warnings, touchscreen `finger_cnt` unused, and several unused-variable warnings. They did not stop this build; they remain candidates for a separate warning triage after the boot-critical compatibility work.
- Image.gz was not generated, as requested. No boot image, flashable ZIP, partition write or physical device test was performed.
- Next work order: (1) reconcile exact Arrosos13 boot FDT, board revision, reserved-memory/firmware ownership and first-stage storage/mount path; (2) close KGSL A630/GMU/SMMU/QMP/secure-buffer/ION/SDE provider dependencies; (3) port/validate panel-specific NVT and vendor FTS including DT2W/DT2S; (4) audit USB host/dual-role, Type-C, charging/gauge, thermal/TSENS, camera ISP/ICP, CPUFreq/devfreq and memory pressure; (5) run Magisk ramdisk and BakaSU runtime tests separately; then proceed to boot image generation and controlled boot validation.
- Build and source-audit PASS are not boot PASS. The 4.9 ROM compatibility objective remains OPEN until the actual Arrosos13 FDT/vendor ABI and hardware are validated on device.

## Resolved Build #214 config/DTB inspection — 2026-12-16

Build #214 diagnostic artifact was independently inspected from the extracted local copy in /mnt/data/SynThink-5.10-audit/build214/.

- Pinned source commit: 8675b51ec28a3feafed4e230dd9f62f11b3d8903.
- Artifact SHA-256: vmlinux = 64a76c6b26283dedf48f414d3ae7ad8dfcbba26c3cc60dabbd0ed7b72d0fab89; Beryllium DTB = cbadeeeb74eaaca484b7214807b25f6edb55264bdc2e55ceb4b54e9bc5a79f8a.
- Resolved config has Android/Binder, KSU Manual Hook, CPUFreq schedutil, thermal/TSENS, PSI/MEMCG, zRAM/zsmalloc, ext4/F2FS, ION, ARM SMMU, USB DWC3/QCOM + gadget + role-switch + Type-C and generic V4L2 framework enabled.
- DTB contains Beryllium/SDM845, Adreno 630.2 GPU node, GPU ZAP memory-region reference, reserved-memory entries, Novatek node novatek,nt36672a, and DSI panel tianma,nt36672a.
- Critical missing integration: CONFIG_QCOM_KGSL/KGSL source absent; current GPU config is DRM/MSM, not Android vendor KGSL. No Qualcomm camera ISP/ICP/CSIPHY/CSID driver config found (only generic V4L2). No dedicated battery/charger/fuel-gauge driver config found (PMIC SPMI/regulator and generic power_supply alone are not a full charging stack).
- USB host/device framework is enabled in config, but role-switch/PHY/Type-C/charger behavior still needs exact DTS and runtime validation. A config symbol alone is not evidence of correct board wiring.
- The generated touch DTB uses novatek,nt36672a; the known Arrosos13 vendor FDT candidate previously inspected advertises novatek,NVT-ts. The actual installed ROM FDT has not yet been supplied/compared byte-for-byte. Do not infer that generated DTB will bind to the ROM panel just because NVT object compiles.
- These findings are recorded in docs/BUILD_214_RESOLVED_CONFIG_DTB_AUDIT.md and docs/ARROSOS13_BOOT_CHAIN_COMPAT_AUDIT.md.


See [SUBSYSTEM_BOOT_READINESS_MATRIX.md](SUBSYSTEM_BOOT_READINESS_MATRIX.md) for the subsystem-by-subsystem status and remaining gates.
\n\nVendor donor source audit and subsystem port sequence: [VENDOR_DONOR_4.9_5.4_AUDIT.md](VENDOR_DONOR_4.9_5.4_AUDIT.md). The exact active panel/runtime evidence is recorded in TOUCHSCREEN_PANEL_AUDIT.md.\n
## 2026-12-16 — Build #217 and Source Audit #595

- Build #217: https://github.com/synarwars/SynThink-5.10/actions/runs/49725619776 — SUCCESS on commit 470ed0786988129aba388d250110031e172b90f9.
- Source Audit #595: https://github.com/synarwars/SynThink-5.10/actions/runs/49725815416 — SUCCESS on commit bb8768f55a8090dd93b791ef7a583313d4bfe256.
- Build #217 compiled vmlinux and the Beryllium DTB, then executed the new tools/audit_beryllium_dtb.py step. All six structural checks passed: Beryllium root, SDM845 root, Adreno 630 node, reserved-memory present, NVT node present and DSI panel node present.
- The generated DTB audit intentionally reports warnings: no novatek,NVT-ts compatible (generated tree currently uses novatek,nt36672a) and no FTS-compatible node. These warnings are expected evidence of remaining vendor-DTS integration work, not build failures.
- Artifact ID 16966431629, diagnostics archive 150,217,426 bytes. Image.gz was not generated.
- Source Audit #595 passed source completeness, BakaSU Manual Hook preparation, GPU/Android ABI audit, AnyKernel3 template and source-manifest checks.
- New donor inventory docs compare target Linux 5.10.3 with the exact Beryllium vendor Linux 4.9.337 source and a Linux 5.4.302 donor. See VENDOR_DONOR_4.9_5.4_AUDIT.md.
- Important new source gap: target 5.10.3 is an upstream-style tree missing vendor NVT E10 firmware/gesture integration, FocalTech vendor firmware, KGSL/SDE, camera-sdm845, SMB1355/QPNP charger/fuel-gauge and audio techpack. These must be ported from the 5.4.302 donor with 4.9.337 DTS/ABI as reference; no blind directory copy.
- Current active hardware evidence from saved 5.4.302-SynThink logs: NT36672 E10 NVT panel (vendor 0x46, HW1/HW2), missing NVT firmware file in firmware search path, wake gesture reports invalid ID 31, FTS init but no probe, SMB1355/QCOM-BATT callback -22, and camera ICP firmware load. This is not proof of the exact Arrosos13 4.9 boot image.

## Build #215 — 2026-12-16

Build #215 completed successfully on commit 470ed0786988129aba388d250110031e172b90f9: vmlinux linked, Beryllium DTB generated, config/DTB verification passed, and generated-DTB audit completed. Artifact SHA-256 and all scope limitations are in BUILD_215_VERIFIED_SOURCE_DTB_AUDIT.md.

Important: structural DTB audit reports NVT compatible novatek,nt36672a and no FTS-compatible node. Source inspection confirms neither the current NVT nor generic EDT FT5x06 path implements the complete double-tap gesture + IRQ wake chain. NVT/FTS DT2W/DT2S remain blocked. KGSL, Qualcomm camera ISP, dedicated charger/fuel-gauge, runtime Magisk/BakaSU and exact Arrosos13 ROM boot compatibility remain unverified or blocked. Image.gz remains deferred.

## NVT E10 vendor port planning gate — 2026-12-16

Pinned Beryllium Linux 4.9.337 DTS and 5.4.302 donor source were inspected. Exact E10 wiring and firmware selection are now recorded in NVT_E10_PORT_STAGE_AUDIT.md. The vendor driver cannot be copied wholesale: it depends on DRM notifier/touch-common headers absent from the 5.10 tree, has legacy global/resource handling, and needs balanced IRQ-wake handling. Firmware blobs are missing and the saved device logs report invalid gesture_id 31. NVT E10 vendor port has not yet been implemented; gesture support remains blocked. This is the next implementation priority before FTS.


## Touchscreen wake-path audit added — 2026-12-16

Build #217 source-stage compile and DTB structural audit passed. A new read-only CI audit, tools/audit_touchscreen_wake_paths.py, is being added to inspect target NVT/FTS gesture parser and IRQ-wake markers and attach the result to build diagnostics. It deliberately reports known gaps without failing the source-stage build. Current NVT/FTS DT2W and DT2S acceptance remains BLOCKED; compatible aliases and driver object compilation are not runtime support.


## Source Audit #611 verification — 2026-12-16

Source Audit run 49730014074 completed successfully on commit 77690973c55622c98306bfd4cce066c0a5699618. Linux 5.10 source completeness, BakaSU Manual Hook preparation, pinned GPU/Android ABI source audit, AnyKernel3 template, build scripts and source manifest all passed. This remains static/source validation only; it does not prove runtime root, GPU, display, camera, charging or physical boot. Build #218 run 49730014018 remains in progress at the vmlinux/DTB compile step, with the new touchscreen wake-path audit still to run.
