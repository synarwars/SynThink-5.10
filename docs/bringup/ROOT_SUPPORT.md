# Root compatibility plan: Magisk and KernelSU

Status: kernel prerequisites staged; neither root implementation is yet integrated or runtime-tested.

## Magisk

The ArrowOS ROM uses an Android boot v1 image with a gzip ramdisk. Magisk is primarily integrated by patching the boot ramdisk/init path; it is not enabled by a single kernel Kconfig symbol.

The current 5.10 build script enables and checks these relevant kernel prerequisites:
- CONFIG_BLK_DEV_INITRD
- CONFIG_RD_GZIP
- CONFIG_DEVTMPFS and CONFIG_DEVTMPFS_MOUNT
- CONFIG_TMPFS, CONFIG_TMPFS_XATTR, CONFIG_TMPFS_POSIX_ACL
- CONFIG_OVERLAY_FS
- CONFIG_SECCOMP and CONFIG_SECCOMP_FILTER
- SELinux and the Android security/namespace support required by the ROM

Still required:
1. Preserve the ROM's first-stage init and fstab behavior when packaging the 5.10 kernel.
2. Repack only after the correct board DTB set and kernel payload format are settled.
3. Patch the boot image with the intended Magisk release and verify magiskinit, magiskd, su, module mounting and SELinux enforcing on-device.
4. Test OTA/boot image backup and recovery so an unbootable image can be restored.

No Magisk root support is claimed until those device-side tests pass.

## KernelSU (non-GKI)

The current integration target under review is KernelSU v0.9.5 for non-GKI kernels. The build framework currently enables the generic prerequisites:
- CONFIG_KPROBES
- CONFIG_KPROBE_EVENTS
- CONFIG_TRACING
- CONFIG_KALLSYMS
- CONFIG_KALLSYMS_ALL
- CONFIG_MODULES
- OverlayFS/tmpfs extended attributes and the relevant Android security support

These prerequisites are not KernelSU itself. The KSU source/patch has not yet been applied to the 5.10 source and no KSU manager/root test has been performed.

Required integration sequence:
1. Pin the exact KernelSU non-GKI release/commit and review its compatibility with this fork's 5.10 scheduler, VFS, SELinux and module code.
2. Apply the complete upstream integration patch set (not a partial hook or copied symbol list).
3. Build and verify the KSU symbols/hooks and module system in CI.
4. Test manager detection, su grant, mount namespace, module install/uninstall, reboot persistence and SELinux enforcing on the physical POCO F1.
5. Keep a clean non-KSU build option until root tests are stable.

## Current verified boundary

Run #83 built the base kernel successfully with CONFIG_MODULES=y and the Magisk/KSU prerequisite family partly enabled. That run did not integrate KSU and did not package/patch the boot image. The current full-baseline build is still being revalidated after the latest BFQ, UFS and touchscreen binding changes.

Image.gz generation and boot image repacking remain deferred by project instruction. Do not flash a diagnostic vmlinux or standalone DTB as a boot image.
