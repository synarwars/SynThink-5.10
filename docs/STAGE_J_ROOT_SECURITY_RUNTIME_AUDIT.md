# Stage J — root, security, suspend/resume and runtime stability audit

Date: 2026-12-16  
Target: Beryllium Linux 5.10.3, ROM vendor baseline Linux 4.9  
BakaSU requested baseline: `Baka-SU/BakaSU@v4.2.0-rc3`

## Verdict

**Stage J initial audit: PARTIAL. Build-time KernelSU/BakaSU integration is present in the last confirmed build; runtime root, Magisk boot-image patching, SELinux policy, module operation, suspend/resume and long-run stability are not verified.**

No kernel source, defconfig, ramdisk, boot image, SELinux policy or DTS was modified in this documentation checkpoint.

## J.1 BakaSU / ReSukiSU / KernelSU

The last confirmed Build #205 included:
- `CONFIG_KSU=y`
- `CONFIG_KSU_MANUAL_HOOK=y`
- BakaSU built-in objects in the build log.
- Manual Hook was selected for the non-GKI kernel integration path.

This establishes compilation only. It does not establish:
- BakaSU manager handshake or root grant;
- su request and namespace behavior;
- module install/uninstall and post-fs-data/service execution;
- mount namespace and overlay behavior;
- SELinux domain transitions and policy compatibility;
- reboot persistence, OTA/reflash behavior or recovery from failed module;
- compatibility with the exact requested ReSukiSU userspace/fork build.

Pin the exact BakaSU/ReSukiSU source and userspace manager version together. Do not mix patches from unrelated KernelSU forks without checking hook ABI and manager expectations.

## J.2 Magisk

Magisk is a separate boot/ramdisk integration path and is not proven by `CONFIG_KSU`. It requires the correct boot image format, ramdisk/init handling, fstab, AVB/vbmeta and vendor boot layout. The current project has deliberately deferred final `Image.gz`/boot packaging. Therefore Magisk patch/boot/uninstall has not been tested and must remain a separate validation target.

Do not claim simultaneous Magisk + BakaSU support until their hook/ramdisk interactions, init ordering, mount namespace, SELinux policy and module services are tested together. They may conflict depending on integration method.

## J.3 SELinux and kernel hardening

Still required:
- confirm SELinux is enabled and enforcing-capable in kernel config;
- compare ROM policy version, kernel security hooks and required vendor domains;
- audit init services, device nodes, sysfs/procfs labels and root manager transitions;
- verify module-created mounts and service contexts without global permissive mode;
- check LSM ordering, seccomp, namespaces, capabilities, ptrace and debugfs exposure;
- retain correct dm-verity/AVB expectations of the target ROM.

Never set SELinux globally permissive as a shortcut for boot compatibility.

## J.4 Suspend/resume and runtime stability

The previous Stage I audit found that the pinned NVT `nt36xxx` path enters sleep and resets on resume; it does not use its defined wake-gesture command in the inspected suspend handler. FTS wake behavior also remains unproven. Therefore device wake sources, touchscreen IRQ wake, panel power sequencing, USB role, UFS, modem/ADSP, GPU/GMU, thermal and regulator state must be tested as a coordinated suspend/resume sequence.

Required runtime tests:
1. cold boot and warm reboot;
2. repeated screen off/on, deep sleep and wake by power key;
3. touch wake gesture only after a real gesture implementation is added;
4. Wi-Fi/mobile network, audio, camera, USB gadget and charging before/after suspend;
5. GPU load, memory pressure, thermal throttling and low-battery behavior;
6. root grant, module install/remove and boot with/without optional modules;
7. crash/reboot recovery, watchdog and kernel log review.

## Stage J status

- [x] Build #205 KernelSU/BakaSU Manual Hook config and built objects recorded.
- [x] Manual Hook compile-only status distinguished from runtime root support.
- [x] Magisk separated from KernelSU build config and deferred to boot-image stage.
- [x] SELinux enforcing and runtime compatibility gates defined.
- [x] Suspend/resume dependencies cross-linked to Stage I touchscreen and platform audit.
- [ ] Pin exact BakaSU v4.2.0-rc3 source and ReSukiSU manager/userspace ABI in build manifest.
- [ ] Audit KSU hook placement and Android init/SELinux policy.
- [ ] Audit module loading, overlay, namespaces and post-fs-data/service execution.
- [ ] Validate Magisk ramdisk patch against exact ROM boot image (after Image.gz/boot packaging stage).
- [ ] Test root/module behavior on physical POCO F1.
- [ ] Test suspend/resume and wake sources on physical POCO F1.
- [ ] Complete long-duration stability, thermal, memory pressure and recovery tests.

## CI and build evidence

- Last confirmed kernel compile remains Build #205; it produced `vmlinux` and Beryllium DTB, with `Image.gz` deferred.
- BakaSU Manual Hook objects compiled in that build; runtime was not tested.
- KGSL/SDE audit run `49716771991` completed SUCCESS on its own earlier documentation/source checkpoint.
- Full-source audit run `49716771795` for an intermediate commit was CANCELLED by later commits. This is not a pass or a source failure.
- The current Stage I/J documentation-only commits have not produced a new kernel build. No full-source audit result is claimed for the newest documentation commit.

## Next framework

Stage K — build reproducibility and ROM 4.9 compatibility closure: verify exact ROM DTB/boot image, 4.9 vendor UAPI and ioctl expectations, firmware/DT ownership, build manifest, config diff, ABI checks, and final boot-image packaging. Stage K cannot be called boot-compatible until a physical device boots and all critical hardware paths pass.
