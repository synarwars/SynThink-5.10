# Root Compatibility Plan: Magisk and KernelSU

Updated: 2026-12-15

## Target

Keep the SynThink 5.10 kernel compatible with the ArrowOS 13 Beryllium boot ramdisk and provide a separately testable KernelSU integration. Do not claim root support from `CONFIG_MODULES=y` alone.

## Magisk

Magisk is primarily installed by patching the Android boot image ramdisk; it is not a kernel config option. The ArrowOS ROM audit records a boot image v1 with 4096-byte pages and an embedded ramdisk.

Required checks before release:
1. Preserve the ROM's ramdisk and boot image metadata when installing the custom kernel.
2. Confirm boot image v1 header, page size, kernel/ramdisk/DTB layout and the actual Beryllium boot partition path.
3. Validate AVB/vbmeta behavior using the user's own ROM image and unlocked bootloader state; do not ship a patched vbmeta assumption.
4. Ensure AnyKernel3 installation replaces only the intended kernel payload and does not overwrite or corrupt Magisk's ramdisk changes.
5. Test Magisk app status, `su`, modules, SELinux enforcing state, reboot and OTA/recovery behavior on the actual ROM.

Magisk's official installation guide says custom kernels should be installed after Magisk and the patched boot image must be made for the same device. Never use a patched image from another device.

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
- [ ] Integrate pinned KernelSU v0.9.5 (only after core kernel build and boot baseline).
- [ ] Verify KPROBES dependencies and runtime stability.
- [ ] Verify Magisk ramdisk preservation with the final installer.
- [ ] Test Magisk and KernelSU root modes on physical Beryllium.
- [ ] Document the supported coexistence mode and module-manager limitations.

No Magisk or KernelSU integration or runtime success is claimed yet.

## References

- KernelSU non-GKI integration guide: https://kernelsu.org/guide/how-to-integrate-for-non-gki.html
- KernelSU FAQ: https://kernelsu.org/guide/faq.html
- Magisk installation: https://github.com/topjohnwu/Magisk/blob/master/docs/install.md
- Magisk boot image details: https://github.com/topjohnwu/Magisk/blob/master/docs/boot.md
