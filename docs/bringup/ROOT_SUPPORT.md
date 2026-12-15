# Root compatibility plan: Magisk + BakaSU (KernelSU fork)

Status: generic kernel prerequisites are staged; Magisk ramdisk integration and BakaSU kernel integration are not yet complete or runtime-tested.

## Magisk

The ArrowOS ROM uses an Android boot v1 image with a gzip ramdisk. Magisk is integrated by patching the boot ramdisk/init path; it is not enabled by a single kernel Kconfig symbol.

The current 5.10 build script enables/checks the relevant kernel prerequisites:
- CONFIG_BLK_DEV_INITRD and CONFIG_RD_GZIP
- CONFIG_DEVTMPFS and CONFIG_DEVTMPFS_MOUNT
- CONFIG_TMPFS, CONFIG_TMPFS_XATTR and CONFIG_TMPFS_POSIX_ACL
- CONFIG_OVERLAY_FS
- CONFIG_SECCOMP and CONFIG_SECCOMP_FILTER
- SELinux and Android security/namespace support required by the ROM

Still required:
1. Preserve the ROM's first-stage init and fstab behavior when packaging the 5.10 kernel.
2. Repack only after the correct board DTB set and kernel payload format are settled.
3. Patch the boot image with the intended Magisk release and verify magiskinit, magiskd, su, module mounting and SELinux enforcing on-device.
4. Test boot-image backup and recovery so an unbootable image can be restored.

No Magisk root support is claimed until those device-side tests pass.

## BakaSU / ReSukiSU (KernelSU family, non-GKI)

The repository's current pinned target is BakaSU v4.2.0-rc3, commit 239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb. This is a device-specific non-GKI kernel, not GKI 2.0. The intended hook mode is CONFIG_KSU_MANUAL_HOOK=y; do not use the GKI tracepoint hook. SUSFS is deferred.

The build script currently enables generic kernel prerequisites such as CONFIG_KALLSYMS, CONFIG_KALLSYMS_ALL, CONFIG_MODULES, OverlayFS/tmpfs extended attributes and Android security support. These are not BakaSU itself and do not satisfy its required hook markers.

The selected 5.10 source is missing the tagged BakaSU manual hooks for execveat, faccessat, stat return/path handling and sys_reboot. Therefore BakaSU is not yet linked into the kernel. Do not enable CONFIG_KSU until the complete hook patches are reviewed and the tagged Kbuild checks pass.

The exact pinned integration plan and source audit are maintained in docs/BAKASU_INTEGRATION.md. Do not use a moving remote setup script or substitute a different KernelSU version without updating the pin and compatibility audit.

Required integration sequence:
1. Preserve the exact BakaSU commit pin.
2. Port the complete execveat, faccessat, stat and reboot manual-hook changes to this 5.10 tree, including 32-bit compat behavior.
3. Link the pinned BakaSU kernel subtree and Kconfig/Makefile references idempotently.
4. Verify CONFIG_KSU=y and CONFIG_KSU_MANUAL_HOOK=y survive olddefconfig; keep tracepoint and SUSFS disabled.
5. Build and verify tagged Kbuild hook checks.
6. Test manager detection, su grant/revoke, module/mount namespace behavior and SELinux enforcing on the physical POCO F1.

## Coexistence boundary

Magisk and BakaSU are separate root mechanisms: Magisk patches the boot ramdisk; BakaSU adds kernel-side root hooks. The initial target is Magisk ramdisk compatibility plus BakaSU su access, tested separately. Do not claim that both module managers or their module-mount systems can be used simultaneously until explicitly tested.

## Current verified boundary

Run #83 built the base kernel successfully, but did not integrate BakaSU and did not package/patch the boot image. The current full-baseline build is being revalidated after BFQ, UFS, cgroup and touchscreen changes. Root access is not yet proven.

Image.gz generation and boot-image repacking remain deferred by project instruction. Do not flash a diagnostic vmlinux or standalone DTB as a boot image.
