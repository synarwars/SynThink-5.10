# BakaSU / ReSukisu integration audit — POCO F1 Linux 5.10

Last updated: 2026-12-15

## Requested target

- BakaSU release: `v4.2.0-rc3`
- Release commit shown by GitHub: `239e1e8` (verified release signature).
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

## Current project status

- [x] Requested release tag and release commit identified.
- [x] Non-GKI Manual Hook path identified from upstream documentation.
- [x] GKI2 tracepoint path excluded from the initial Beryllium integration plan.
- [x] SUSFS separated from the base BakaSU integration.
- [ ] Fetch and pin the exact v4.2.0-rc3 kernel-side source commit/tree (release page's short commit identifies the release metadata; do not substitute moving main).
- [ ] Audit BakaSU setup script, Kconfig, Kbuild, hook patch files and all referenced symbols against the pinned 5.10.3 source.
- [ ] Confirm existing KSU/KSU forks are absent or resolve conflicts before applying anything.
- [ ] Compile-only integration with Manual Hook after the baseline kernel passes its build and boot gates.
- [ ] Verify ARM64 kernel + ARM32 userspace behavior and manager UAPI/version handshake.
- [ ] Physical device test, uninstall/recovery path, SELinux and module-system checks.

## Safety / sequencing

Do not integrate root patches into the current boot-critical compatibility work in the same patch set as UFS, DT, thermal, GPU or display changes. First finish the source/board ABI audit and recover a known-good baseline. Then integrate BakaSU in a separate, revertible patch series. Magisk support is validated separately at the boot-image/ramdisk layer.

No BakaSU code has been copied into the kernel source yet. No root functionality is claimed as working.
