# BakaSU / ReSukisu integration audit — POCO F1 Linux 5.10

Last updated: 2026-12-15

## Requested target

- BakaSU release: `v4.2.0-rc3`
- Release commit shown by GitHub: `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb` (GitHub tag ref resolves directly to this commit; release signature is verified).
- Upstream: https://github.com/Baka-SU/BakaSU
- Release: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- Target kernel: pinned Beryllium Linux 5.10.3, non-GKI custom kernel.
- Device ABI: ARM64 kernel with ARM32 userspace compatibility to be preserved.

## Important naming / scope

BakaSU is the current downstream name of ReSukiSU. Treat the requested BakaSU v4.2.0-rc3 and ReSukisu as the same root project lineage, not two independent kernel root implementations. The manager APK and the kernel-side KSU integration are separate deliverables.

Magisk remains a separate root path. Do not assume Magisk and BakaSU should be enabled simultaneously in one default build; keep root choices isolated and validate each boot-image/ramdisk path independently.

## Upstream integration requirements

The upstream BakaSU documentation says non-GKI kernels can be integrated manually, but requires a bootable kernel baseline first. Its documented manual integration uses:
- `CONFIG_KSU=y`
- `CONFIG_KSU_MANUAL_HOOK=y`
- The required manual hook call sites from the BakaSU integration guide.

The BakaSU Kconfig describes Tracepoint Syscall Redirect as GKI2-only, while Manual Hook is the compatibility path for non-GKI kernels. Therefore this custom Beryllium kernel must not enable the GKI2 tracepoint hook by assumption.

Upstream SUSFS guidance explicitly warns that SUSFS is no longer supported as a ready-made Non-GKI integration. A matching kernel-side backport from the documented Android 12 5.10 branch would be a separate, optional workstream. Do not enable SUSFS until its exact patch series, hook dependencies, Kconfig closure and runtime behavior are audited.

References:
- https://bakasu.org/guide/build
- https://github.com/Baka-SU/BakaSU/blob/main/kernel/Kconfig
- https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3

## Setup-script caution

The exact `kernel/setup.sh` fetched from the requested release commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb` defaults to cloning the old `ReSukiSU/ReSukiSU` URL, then performs `git pull` (moving branch state) before checkout and automatically edits the target `drivers/Makefile` and `drivers/Kconfig`. It must not be run unreviewed in this pinned source tree. Prefer a detached checkout of the exact verified BakaSU tag commit and a reviewed, minimal Kconfig/Kbuild integration.

The pinned `beryllium_defconfig` currently contains no `CONFIG_KSU*` options. If/when the integration stage is approved, explicitly select Manual Hook and ensure the GKI2 tracepoint choice is off; audit each required hook site against this exact 5.10.3 tree rather than assuming the auto-hook options are safe.

## Current project status

- [x] Requested release tag and release commit identified.
- [x] Non-GKI Manual Hook path identified from upstream documentation.
- [x] GKI2 tracepoint path excluded from the initial Beryllium integration plan.
- [x] SUSFS separated from the base BakaSU integration.
- [x] Resolve the exact v4.2.0-rc3 tag ref to commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`; do not substitute moving main.
- [x] Fetch the exact release-tag `kernel/setup.sh` and `kernel/Kconfig` at commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.\n- [ ] Audit the exact tagged kernel-side source tree, hook patch files, manual hook call sites and all referenced symbols.
- [x] Inspect release Kconfig: its hook choice defaults to Tracepoint; the Beryllium config must explicitly choose Manual Hook.\n- [ ] Audit BakaSU Kconfig, Kbuild, hook patch files and all referenced symbols against the pinned 5.10.3 source.
- [ ] Confirm existing KSU/KSU forks are absent or resolve conflicts before applying anything.
- [ ] Compile-only integration with Manual Hook after the baseline kernel passes its build and boot gates.
- [ ] Verify ARM64 kernel + ARM32 userspace behavior and manager UAPI/version handshake.
- [ ] Physical device test, uninstall/recovery path, SELinux and module-system checks.

## Safety / sequencing

Do not integrate root patches into the current boot-critical compatibility work in the same patch set as UFS, DT, thermal, GPU or display changes. First finish the source/board ABI audit and recover a known-good baseline. Then integrate BakaSU in a separate, revertible patch series. Magisk support is validated separately at the boot-image/ramdisk layer.

The repository now pins BakaSU v4.2.0-rc3 as a submodule and prepares the reviewed Manual Hook integration in the build workspace. Source-audit Kconfig resolution and the release Kbuild Manual Hook dry-run checks passed in run 49688261779. No BakaSU object compile, manager handshake, root grant or physical-device behavior is claimed as working.

## 2026-12-16 — source preparation validated

- Pinned BakaSU source: `third_party/BakaSU` at `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- `tools/prepare_bakasu.py` prepares the Kbuild symlink, Kconfig/Kbuild wiring, native/compat syscall hooks and built-in Manual Hook defconfig.
- Source audit run [49688261779](https://github.com/synarwars/SynThink-5.10/actions/runs/49688261779) passed the config-resolution and BakaSU release Kbuild dry-run checks.
- Full `vmlinux`/DTB compile and runtime root tests remain pending. Magisk remains a separate boot ramdisk workstream; no simultaneous-root compatibility is assumed.
## Version selection clarification — 2026-12-16

- Kernel integration uses the immutable BakaSU tag `v4.2.0-rc3`, resolved to commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- The external workflow run [47363854843](https://github.com/Baka-SU/BakaSU/actions/runs/47363854843) is a `Build Manager` workflow on branch `main`, commit `8b98ae9133db451b18069e162fd888742f7d2dd3`. It is not the v4.2.0-rc3 kernel integration source pin and its SUCCESS result is not evidence that our kernel build or BakaSU runtime integration works.
- Do not move the kernel submodule to `main` or infer a kernel source version from that workflow run. Change the pin only after a deliberate compatibility review and new source/build audit.

## Updated integration and compile evidence — 2026-12-16

The earlier NOT INTEGRATED checklist above is historical and is superseded by the current branch state below.

- BakaSU is pinned as submodule third_party/BakaSU at v4.2.0-rc3 commit 239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb.
- tools/prepare_bakasu.py wires the pinned source into drivers/kernelsu, applies guarded Manual Hook call sites and selects built-in KSU + Manual Hook. Tracepoint and SUSFS remain disabled; automatic setuid/initrc/input routes are enabled as selected by the pinned release config.
- Full kernel build run [49688813856](https://github.com/synarwars/SynThink-5.10/actions/runs/49688813856) completed SUCCESS on kernel source framework commit 4e663d24535d162a5489d92cc3fbb8bc7b9e09ad. Its job log confirms BakaSU objects compiled into drivers/kernelsu/built-in.a, drivers/built-in.a was assembled, and vmlinux linked with --no-undefined. The generated beryllium DTB was also present. Image.gz remained intentionally deferred.
- Source framework audit [49693535111](https://github.com/synarwars/SynThink-5.10/actions/runs/49693535111) completed SUCCESS on commit e25cffe84cbd31a718324c895e02e0b618bfcedc. It passed pinned source checkout, Linux 5.10 completeness, BakaSU Manual Hook preparation/checks, GPU/Android ABI source audit, AnyKernel3 template and build-script/source-manifest checks. Artifact: SynThink-5.10-GPU-ABI-source-audit (16952516747).

### Current evidence level

- [x] Pinned BakaSU source and deterministic preparation.
- [x] Mandatory Manual Hook source checks in CI.
- [x] BakaSU kernel objects compiled and archived in built-in.a.
- [x] vmlinux link and DTB generation succeeded in the full build run.
- [ ] Manager APK / kernel UAPI handshake on device.
- [ ] Actual su grant, policy persistence, app profiles and metamodule behavior.
- [ ] SELinux behavior, reboot path, ARM32 userspace and recovery/uninstall test.
- [ ] Physical POCO F1 boot and root operation on the exact Arrosos13 ROM.

Magisk is a separate boot/ramdisk installation path and is not proven by BakaSU compilation. Validate Magisk separately when boot-image handling is scheduled. Do not claim Magisk and BakaSU can coexist or be selected simultaneously until tested.


## Root/installer checkpoint — 2026-12-16

Build #205's actual generated config and build log now confirm:
- BakaSU v4.2.0-rc3 Manual Hook objects compiled into `drivers/kernelsu/built-in.a` and the final `vmlinux` link succeeded.
- `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KALLSYMS_ALL=y`, `CONFIG_COMPAT=y`, `CONFIG_SECURITY_SELINUX=y`, `CONFIG_OVERLAY_FS=y`, `CONFIG_TMPFS=y`, `CONFIG_FUSE_FS=y`.
- `CONFIG_MODULES` is not set. This does not block BakaSU root or filesystem-based systemless modules, but prevents loading external `.ko` modules. Do not expect 4.9 vendor kernel modules to load into 5.10.

Magisk remains a separate ramdisk path. The pinned AnyKernel3 core (submodule commit `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`) dumps and repacks the existing boot ramdisk, detects Magisk state with magiskboot, and retains its backup metadata. This is a source-level compatibility path only. The device overlay hardcodes the candidate A-only `boot` block path; verify on the actual recovery/phone before packaging. No flashable ZIP or boot image has been generated because `Image.gz` remains deferred.

Do not infer Magisk+BakaSU coexistence from `KSU_MULTI_MANAGER_SUPPORT`; test each root path separately. Manager handshake, root grants, SELinux behavior, Magisk patched boot preservation and physical boot remain pending. Full details: `docs/ROOT_BAKASU_MAGISK_INSTALLER_AUDIT.md`.
