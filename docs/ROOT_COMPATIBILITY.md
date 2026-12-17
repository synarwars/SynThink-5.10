> **Current verified status — 2026-12-16 18:05 UTC:** Build #311 compiled the pinned BakaSU v4.2.0-rc3 source (`239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`) with `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, and the project's manual-hook call sites. BakaSU Kbuild hook checks and kernel compilation passed. This supersedes earlier statements below that the BakaSU source was not linked or that no BakaSU build passed. It does **not** prove manager detection, `su` grant/revoke, SELinux runtime, reboot, suspend/resume, or physical boot. Magisk remains a separate ramdisk/AVB validation gate. See [current continuation ledger](bringup/CONTINUATION_STATUS_2026-12-16_1805.md). Do not claim dual module-manager compatibility or a bug-free kernel.
# Root Compatibility Plan: Magisk and KernelSU

Updated: 2026-12-16

## Target

Keep the SynThink 5.10 kernel compatible with the ArrowOS 13 Beryllium boot ramdisk and provide a separately testable KernelSU integration. Do not claim root support from `CONFIG_MODULES=y` alone.

> **Superseding CI status — 2026-12-16:** The earlier statements below that BakaSU is not linked or enabled are historical and have been superseded. Build [#280](https://github.com/synarwars/SynThink-5.10/actions/runs/49800091812) staged the exact BakaSU v4.2.0-rc3 commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`, linked its kernel subtree, added Kconfig/Makefile entries, applied the project's Manual Hook transformation, and compiled with `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y` and the selected automatic hooks enabled. The build log shows BakaSU's own Kbuild checker reporting all required manual hooks found (`execveat`, `faccessat`, stat path/return hooks and reboot), plus the selected LSM/input-handler auto-hook modes. Patch validation [#70](https://github.com/synarwars/SynThink-5.10/actions/runs/49792216913) also passed. This closes the **tagged hook-check and compile gate**, not physical root behavior. Manager detection, `su` grant/revoke, SELinux runtime, reboot, suspend/resume and recovery remain untested.
>
> Magisk remains a separate boot-ramdisk path. The kernel has relevant initrd/overlay prerequisites, but no Magisk-patched ArrowOS boot image has been tested. Do not claim Magisk runtime support or dual module-manager compatibility.
>
> Current detailed record: [Build #280 root and subsystem checkpoint](bringup/CURRENT_CHECKPOINT_2026-12-16.md).


## Magisk

Magisk is primarily installed by patching the Android boot image ramdisk; it is not a kernel config option. The ArrowOS ROM audit records a boot image v1 with 4096-byte pages and an embedded ramdisk.

Required checks before release:
1. Preserve the ROM's ramdisk and boot image metadata when installing the custom kernel.
2. Confirm boot image v1 header, page size, kernel/ramdisk/DTB layout and the actual Beryllium boot partition path.
3. Validate AVB/vbmeta behavior using the user's own ROM image and unlocked bootloader state; do not ship a patched vbmeta assumption.
4. Ensure AnyKernel3 installation replaces only the intended kernel payload and does not overwrite or corrupt Magisk's ramdisk changes.
5. Test Magisk app status, `su`, modules, SELinux enforcing state, reboot and OTA/recovery behavior on the actual ROM.

Magisk's official installation guide says custom kernels should be installed after Magisk and the patched boot image must be made for the same device. Never use a patched image from another device.

## BakaSU / ReSukiSU v4.2.0-rc3 on this non-GKI kernel

The requested BakaSU release is pinned at tag `v4.2.0-rc3`, commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. For this non-GKI device kernel, the candidate is `CONFIG_KSU=y` with `CONFIG_KSU_MANUAL_HOOK=y`; the Tracepoint hook is documented for GKI2 and is not selected. SUSFS is deferred because non-GKI support requires a separate manual kernel-side backport.

Do not run the tagged setup script unmodified: it contains legacy ReSukiSU repository naming and moving-branch behavior. CI must clone Baka-SU/BakaSU and checkout the exact commit, then add the kernel link/Kconfig/Makefile references reproducibly. The BakaSU source is not yet linked into this kernel. A source scan found that this 5.10 branch is missing the required manual hooks in `fs/exec.c`, `fs/open.c`, `fs/stat.c`, and `kernel/reboot.c`; BakaSU's own Kbuild checks will reject integration until these are ported. No BakaSU build or runtime test has passed. See [docs/BAKASU_INTEGRATION.md](BAKASU_INTEGRATION.md).

## KernelSU on this non-GKI kernel

The selected SynThink tree is a device-specific, non-GKI kernel. The archived KernelSU non-GKI guide states that official non-GKI support ended at v0.9.5; v1.0 and later no longer support non-GKI integration. Therefore:
- If KernelSU is required, evaluate and pin the legacy v0.9.5 integration only; do not run an unpinned setup script against latest main.
- Prefer the documented kprobe integration only after verifying the target kernel's kprobe implementation and runtime behavior.
- Check `CONFIG_KPROBES`, `CONFIG_HAVE_KPROBES`, `CONFIG_KPROBE_EVENTS` and `CONFIG_MODULES` in the resolved config.
- Verify that KernelSU is actually linked into the built kernel, exposes the expected manager status and grants root after boot.
- Test kprobe on/off behavior, boot loops, SELinux, app process execution and suspend/resume.
- If kprobes are unstable, stop and investigate rather than enabling manual hooks blindly.

## Coexistence

KernelSU root access and Magisk ramdisk patching are separate mechanisms, but their module-management systems conflict. KernelSU's FAQ documents that using KernelSU's `su` alone can coexist with Magisk, while enabling KernelSU modules conflicts with Magisk's magic-mount module system. Do not advertise full dual module-manager compatibility.

## Status

- [x] Confirm the ROM baseline has an Android boot image v1 and ramdisk.
- [x] Confirm the current AnyKernel3 file is only a scaffold, not release-ready.
- [x] Identify that KernelSU non-GKI integration must be version-pinned to legacy v0.9.5 if used.
- [x] Record the Magisk ramdisk/boot metadata and AVB validation requirements.
- [ ] Decide whether legacy KernelSU v0.9.5 is still needed alongside BakaSU; avoid integrating competing KSU trees together.\n- [ ] Integrate pinned BakaSU v4.2.0-rc3 using Manual Hook only after core kernel build and boot baseline.
- [ ] Verify BakaSU manual hook points, Kconfig dependencies and runtime stability.
- [ ] Verify Magisk ramdisk preservation with the final installer.
- [ ] Test Magisk and BakaSU root modes separately on physical Beryllium.
- [ ] Document the supported coexistence mode and module-manager limitations.

No Magisk, KernelSU or BakaSU integration or runtime success is claimed yet.

## References

- KernelSU non-GKI integration guide: https://kernelsu.org/guide/how-to-integrate-for-non-gki.html
- KernelSU FAQ: https://kernelsu.org/guide/faq.html
- Magisk installation: https://github.com/topjohnwu/Magisk/blob/master/docs/install.md
- Magisk boot image details: https://github.com/topjohnwu/Magisk/blob/master/docs/boot.md


## BakaSU references

- BakaSU v4.2.0-rc3: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- BakaSU non-GKI build integration: https://bakasu.org/guide/build
- Project-specific pin and validation gates: [docs/BAKASU_INTEGRATION.md](BAKASU_INTEGRATION.md)


## Build #155 baseline completed; BakaSU remains next-stage work

Build #155 is now green: the base 5.10.3 kernel, current MP v2.1 DTB and config/output/checksum gates completed successfully. This removes the previous prerequisite that the base compile must first be proven. It does not establish physical bootability or driver/vendor ABI completeness.

The BakaSU v4.2.0-rc3 integration remains unimplemented. The correct initial hook mode for this device-specific non-GKI kernel is Manual Hook, not the GKI2 Tracepoint path. Before enabling `CONFIG_KSU`, port and pass the pinned BakaSU source's manual-hook checker for the missing syscall call sites, then compile and test root grant/revoke, SELinux, boot and suspend/resume. SUSFS remains separate and disabled. Magisk remains a boot-ramdisk installation path; preserve the ArrowOS boot metadata and test it separately from BakaSU. Do not combine their module managers without explicit compatibility testing.


## Updated verification — Build #157

Build #157 (run `49668790538`, commit `5d9c3819fad84bc1d0f5694ffc769d22d2185f7f`) completed successfully after the baseline Build #155. The latest workflow also passed the Android 13 BPF/BPF_JIT/CGROUP_BPF configuration assertions, kernel compile, current MP v2.1 DTB validation and checksum/artifact gates. This improves confidence in the build configuration, but not in runtime compatibility.

The BakaSU official non-GKI guide explicitly requires a bootable kernel baseline before adding BakaSU. It documents Manual Hook with `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`; SUSFS requires a separate manual kernel-side backport on non-GKI and is not part of this stage. Accordingly, keep BakaSU source integration disabled until the 5.10 kernel has a verified device boot path and the pinned Manual Hook patch set passes its own checker. Reference: https://bakasu.org/guide/build.

Current root state remains unchanged:
- Magisk: preserve/patch the ArrowOS boot ramdisk and validate boot metadata/AVB; no installer or physical test yet.
- BakaSU v4.2.0-rc3: pinned and source-audited; not linked, not enabled in defconfig, not compiled, not runtime-tested.
- KernelSU legacy v0.9.5: optional alternative only; do not combine two KSU-family kernel trees.
- Magisk + BakaSU module managers: no dual-manager compatibility claim; test root mechanisms separately and use one module manager at a time initially.


## BakaSU / ReSukiSU naming and hook-mode decision

The pinned tag `Baka-SU/BakaSU v4.2.0-rc3` still identifies its source documentation as ReSukiSU. It is the same BakaSU repository/tag supplied for this project, not a second independent root engine to integrate alongside it. Its compatibility notes distinguish:
- Manual Hook: supported by the project's documentation for Linux 3.4 through 6.18 and intended as the broad compatibility path.
- Tracepoint Syscall Redirect: limited to GKI 2.0 kernels (5.10+) and supported arm64/x86_64 environments.
- SUSFS Inline Hook: a separate hook implementation with its own backport and validation requirements.

For this POCO F1 custom/non-GKI 5.10 build, retain the pinned BakaSU/ReSukiSU Manual Hook path. Do not enable Tracepoint or SUSFS merely because the kernel version is 5.10. Manual-hook compilation and textual checker success are not root runtime proof; test installation, root grant/revoke, SELinux enforcing, reboot and suspend/resume on the device. Magisk remains a separate boot-image/ramdisk compatibility path.

Reference: https://github.com/Baka-SU/BakaSU/tree/v4.2.0-rc3/docs


## Root integration recheck — build #451 (2026-12-17)

- Correction to the older historical status above: the current build script now links pinned BakaSU/ReSukiSU v4.2.0-rc3 and applies the Manual Hook call-site transformer before compiling.
- Build #451 passed with `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, and the required automatic hook config options. Tracepoint and SUSFS remain disabled.
- The user's supplied BakaSU compare from `1bb23a2` to `8b98ae9` changes only `scripts/ksubot.py` Telegram formatting; it does not change kernel integration code. The Manager-debug ZIP is userspace, not a kernel component.
- Magisk is still not an integrated kernel root feature: it patches the boot ramdisk/image and must preserve the ArrowOS boot header, ramdisk and AVB contract. No Magisk installer or physical root test has passed.
- Runtime acceptance remains open: boot, manager handshake, root grant/revoke, SELinux enforcing, module handling, reboot, suspend/resume and coexistence policy on the POCO F1.
