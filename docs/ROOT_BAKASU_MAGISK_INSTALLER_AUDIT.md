# Stage L — BakaSU/ReSukiSU, Magisk ramdisk, SELinux and installer audit

Date: 2026-12-16  
Target: POCO F1 / Beryllium, Linux 5.10.3 non-GKI.

## Verdict

**BakaSU kernel compile: PASS. Magisk boot-ramdisk preservation: source-level path PASS, device install NOT TESTED.** Build #205 compiled BakaSU v4.2.0-rc3 Manual Hook objects into `drivers/kernelsu/built-in.a` and linked `vmlinux` with `--no-undefined`. The target has the required SELinux, ARM32 compat, KALLSYMS_ALL and overlay filesystem support. However, manager handshake, root grants, SELinux policy behavior, Magisk patched boot preservation and actual POCO F1 installation have not been tested.

## BakaSU / ReSukiSU exact pin and compile evidence

- BakaSU submodule: `third_party/BakaSU` at `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb` (`v4.2.0-rc3`).
- Build log version string: `v4.2.0-rc3-239e1e88@ReSukiSU`.
- `tools/prepare_bakasu.py` verifies the Linux 5.10.3 and BakaSU pins, verifies the release tag, creates `drivers/kernelsu` symlink, wires Kconfig/Kbuild, applies guarded Manual Hook sites and updates the Beryllium defconfig.
- Build #205 config: `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_SETUID_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_INITRC_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y`, `CONFIG_KSU_MULTI_MANAGER_SUPPORT=y`.
- Tracepoint hook and SUSFS remain disabled.
- Build #205 log compiles the BakaSU core, policy, module manager, hook and compatibility objects into `drivers/kernelsu/built-in.a`; that archive is included in `drivers/built-in.a`; final `vmlinux` link uses `--no-undefined`.
- The full build #205 result is SUCCESS (run `49711439953`); source preparation and full compile evidence are also recorded in `docs/BAKASU_INTEGRATION_AUDIT.md` and `docs/BAKASU_MANUAL_HOOK_SOURCE_AUDIT.md`.

This is stronger than a Kbuild dry-run: the kernel-side BakaSU objects were compiled and linked. It is not proof of manager APK handshake, su grant, policy persistence, module mount, reboot hook or physical root operation.

## Root-relevant kernel configuration

Build #205 generated config confirms:
- `CONFIG_KSU=y` and Manual Hook enabled.
- `CONFIG_KALLSYMS_ALL=y`, `CONFIG_COMPAT=y` (ARM32 userspace ABI retained).
- `CONFIG_SECURITY_SELINUX=y`, `CONFIG_SECURITY_SELINUX_DEVELOP=y`.
- `CONFIG_OVERLAY_FS=y`, `CONFIG_TMPFS=y`, `CONFIG_FUSE_FS=y`, `CONFIG_BLK_DEV_LOOP=y`, `CONFIG_ANDROID_BINDERFS=y`.

Important limitation:
- `CONFIG_MODULES` is **not set** in Build #205. The kernel cannot load external `.ko` modules. BakaSU and Magisk systemless file/module overlays can still operate without kernel module loading, but any root module requiring `insmod`/external kernel modules will not work. Do not try to load Linux 4.9 vendor modules into this 5.10 kernel. If loadable modules become a requirement, enable `CONFIG_MODULES` in a separate reviewed config change and package only modules built from the exact 5.10 source/config.
- `SELINUX_DEVELOP=y` does not mean the ROM is safely permissive. Enforcing mode, policy compatibility, BakaSU rules and Magisk policy injection must be tested with the actual ROM sepolicy.

## Magisk: separate boot/ramdisk path

Magisk does not require BakaSU kernel hooks. It patches the boot ramdisk (magiskinit/sepolicy/init integration); therefore validate it separately from the BakaSU kernel compile. Do not assume simultaneous Magisk+BakaSU support merely because BakaSU's multi-manager option is enabled.

Current AnyKernel3 integration:
- Upstream AnyKernel3 submodule `packaging/AnyKernel3` pinned at `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`.
- Device overlay: `packaging/anykernel3/anykernel.sh`; it is explicitly a reference overlay, not a flashable zip by itself.
- Install flow calls `dump_boot` then `write_boot`. Pinned AnyKernel3 core unpacks the existing ramdisk, repacks it, checks for Magisk state using `magiskboot cpio ramdisk-new.cpio test`, preserves the Magisk backup metadata, then writes the rebuilt boot image.
- `RAMDISK_COMPRESSION=auto` retains the existing compression when possible.
- The overlay sets `do.modules=0`, consistent with the current monolithic `CONFIG_MODULES=n` build.
- It currently hardcodes `BLOCK=/dev/block/bootdevice/by-name/boot` and `IS_SLOT_DEVICE=0`, based on an A-only assumption. The README explicitly requires verifying the block path and A-only behavior on the actual recovery/phone before release.

Source-level AnyKernel3 repack logic is compatible with preserving a Magisk-patched ramdisk in principle. It is not a physical proof: the exact boot image header, DTB placement, ramdisk compression, recovery environment, partition path, AVB behavior and first boot must be tested. The current build artifact contains `vmlinux` and DTB, not a flashable boot image or release ZIP.

## Root manager and installer test matrix

- [x] Exact BakaSU v4.2.0-rc3 submodule pin.
- [x] Manual Hook Kconfig and guarded hook call sites.
- [x] BakaSU objects compiled into built-in archive.
- [x] Final vmlinux link succeeded with BakaSU.
- [x] SELinux, KALLSYMS_ALL, ARM32 compat, OverlayFS, tmpfs and FUSE enabled.
- [x] AnyKernel3 core inspected for Magisk patched-ramdisk detection/repack.
- [ ] BakaSU/ReSukiSU manager APK version/UAPI handshake.
- [ ] su grant, app profiles, policy persistence, module install/uninstall, metamodule and reboot tests.
- [ ] Magisk patched boot image install and ramdisk-preservation test.
- [ ] Magisk module mount and SELinux policy test.
- [ ] Test Magisk and BakaSU separately; only test coexistence if explicitly required.
- [ ] Verify actual recovery boot partition path and A-only slot behavior.
- [ ] Boot image header/page size, DTB/DTBO placement, AVB/vbmeta behavior and rollback recovery.
- [ ] Physical POCO F1 first boot, root grant, reboot and recovery/uninstall test.

## Decision

BakaSU v4.2.0-rc3 Manual Hook is compile-integrated, not yet runtime-proven. Magisk is not a kernel feature in this build; its path is the boot ramdisk and AnyKernel3 repack. Keep both as separately tested root options. No Image.gz, boot image or flashable ZIP is produced in this stage.
