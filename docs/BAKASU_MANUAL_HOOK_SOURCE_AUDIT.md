# BakaSU v4.2.0-rc3 Manual Hook source audit — Linux 5.10.3 Beryllium

Last updated: 2026-12-15

## Scope and pinned inputs

- BakaSU release tag: `v4.2.0-rc3`
- Exact release commit: `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`
- Kernel source: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)
- Target: custom non-GKI ARM64 Beryllium kernel, retaining ARM32 userspace compatibility.
- Upstream integration guide: https://bakasu.org/guide/manual-integrate
- Release Kconfig: https://github.com/Baka-SU/BakaSU/blob/239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb/kernel/Kconfig

## Critical Kconfig decision

The release Kconfig's hook choice defaults to `KSU_TRACEPOINT_HOOK`, even though the release documentation states that this hook is GKI2-only. For this custom non-GKI kernel, integration must explicitly select:

- `CONFIG_KSU=y`
- `CONFIG_KSU_MANUAL_HOOK=y`
- Tracepoint hook must not be selected.
- `KSU` must be built-in, not a module, because Manual Hook depends on `KSU != m`.

Do not enable `CONFIG_KSU_SUSFS` in this base integration. BakaSU's current guide says Non-GKI SUSFS needs a separate kernel-side backport from its `gki-android12-5.10` branch.

## Exact target hook-site inventory

The following function names were verified directly in the pinned Linux 5.10.3 source. Line numbers are from that exact commit and can move only if the source pin changes.

| Hook | Target source / function | Source evidence | Status |
|---|---|---:|---|
| stat pre-hook | `fs/stat.c` / `newfstatat` | line 370 | PRESENT; patch not applied |
| stat compat pre-hook | `fs/stat.c` / `fstatat64` | line 521 | PRESENT; required for 32-bit |
| stat return hooks | `fs/stat.c` / `newfstat`, `fstat64` | functions present in stat syscall section | PRESENT; exact return path needs patch design |
| execve pre/post | `fs/exec.c` / `do_execveat_common` | line 1855 | PRESENT; patch not applied |
| faccessat | `fs/open.c` / `SYSCALL_DEFINE3(faccessat)` | line 469 | PRESENT; patch not applied |
| reboot | `kernel/reboot.c` / `SYSCALL_DEFINE4(reboot)` | line 312 | PRESENT; patch not applied |
| setresuid | `kernel/sys.c` / `__sys_setresuid` | line 632 | PRESENT; LSM auto-hook option needs build/runtime validation |
| sys_read | `fs/read_write.c` / `SYSCALL_DEFINE3(read)` | line 642 | PRESENT; LSM auto-initrc option needs build/runtime validation |
| input | `drivers/input/input.c` / `input_event` | line 433 | PRESENT; Kconfig auto-input hook is enabled by default; avoid duplicate manual hook |
| SELinux symbol visibility | `security/selinux/selinuxfs.c` / `write_op`, `sel_handle_status_ops` | lines 269, 863 | Both are static; upstream guide says `CONFIG_KALLSYMS_ALL=y` avoids manual export changes |

## Compatibility implications

- The source has `do_execveat_common(int fd, struct filename *filename, struct user_arg_ptr argv, struct user_arg_ptr envp, int flags)`, matching the 3.14+ hook family documented upstream. Do not copy the deprecated `do_execve` pattern.
- The source exposes `faccessat` and `faccessat2`; hook the exact upstream-required `faccessat` path and review whether the manager/userspace needs `faccessat2` behavior separately. Do not blindly hook both.
- The source has `__sys_setresuid`, not a reason to add a duplicate hook to the public `setresuid` syscall wrapper. Use the release's documented 4.17+ site if manual fallback is required.
- The source's `input_event` function is present and exported. The Kconfig's `KSU_MANUAL_HOOK_AUTO_INPUT_HOOK` defaults to y; test the automatic hook first and do not add a second hook that would process events twice.
- `CONFIG_KALLSYMS_ALL` is already required by the current baseline build checks. This should satisfy the documented symbol-visibility alternative, but verify the resolved config in the eventual BakaSU build.

## Release setup-script hazard

The exact setup script at the pinned BakaSU release commit clones `ReSukiSU/ReSukiSU`, runs `git pull` and then edits the target `drivers/Makefile` and `drivers/Kconfig`. Do not execute it unmodified: it is not a reproducible pinned checkout and can pull moving source state. Integrate the exact release commit as a reviewed source dependency, then add only the required Kconfig/Kbuild wiring.

## Gates before integration

- [x] Exact BakaSU tag commit resolved.
- [x] Exact release Kconfig and setup script inspected.
- [x] Target Linux 5.10.3 function/call-site inventory checked.
- [x] Manual Hook chosen as the only candidate for non-GKI.
- [ ] Fetch and inspect all kernel-side source files in the exact BakaSU release tree.
- [ ] Compare each BakaSU hook prototype with the target function's actual types and control flow.
- [ ] Prepare a separate, revertible patch series for stat/execve/faccessat/reboot and required compat return hooks.
- [ ] Validate KSU LSM auto-hooks for setresuid and initrc/read.
- [ ] Validate auto-input hook without duplicate event handling.
- [ ] Build with BakaSU enabled and inspect undefined symbols / hook self-check output.
- [ ] Test manager handshake, root grant, module install/uninstall, SELinux, reboot and 32-bit app compatibility on device.
- [ ] Test Magisk independently through boot ramdisk integration; do not claim both paths work from compile alone.

## Current decision

Static hook-site inventory is complete, but no BakaSU source or hook patch has been applied. Root remains NOT INTEGRATED / NOT TESTED. This audit is not approval to modify the kernel's syscall, SELinux or input paths until the exact release function prototypes and hook call semantics are checked.

No kernel source, defconfig, DTS, firmware, boot image or ROM partition was changed by this audit.
