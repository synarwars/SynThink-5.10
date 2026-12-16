# BakaSU v4.2.0-rc3 Manual Hook source audit — Linux 5.10.3 Beryllium

Last updated: 2026-12-16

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
| stat pre-hook | `fs/stat.c` / `newfstatat` | line 370 | Prepared by pinned integration script; source audit PASS, compile pending |
| stat compat pre-hook | `fs/stat.c` / `fstatat64` | line 521 | Prepared by pinned integration script; CI pending |
| stat return hooks | `fs/stat.c` / `newfstat`, `fstat64` | functions present in stat syscall section | Prepared by pinned integration script; CI pending |
| execve pre/post | `fs/exec.c` / `do_execveat_common` | line 1855 | Prepared by pinned integration script; CI pending |
| faccessat | `fs/open.c` / `SYSCALL_DEFINE3(faccessat)` | line 469 | Prepared; `faccessat2` also receives flags-aware hook; source audit PASS, compile pending |
| reboot | `kernel/reboot.c` / `SYSCALL_DEFINE4(reboot)` | line 312 | Prepared by pinned integration script; CI pending |
| setresuid | `kernel/sys.c` / `__sys_setresuid` | line 632 | PRESENT; LSM auto-hook option needs build/runtime validation |
| sys_read | `fs/read_write.c` / `SYSCALL_DEFINE3(read)` | line 642 | PRESENT; LSM auto-initrc option needs build/runtime validation |
| input | `drivers/input/input.c` / `input_event` | line 433 | PRESENT; Kconfig auto-input hook is enabled by default; avoid duplicate manual hook |
| SELinux symbol visibility | `security/selinux/selinuxfs.c` / `write_op`, `sel_handle_status_ops` | lines 269, 863 | Both are static; upstream guide says `CONFIG_KALLSYMS_ALL=y` avoids manual export changes |

## Compatibility implications

- The source has `do_execveat_common(int fd, struct filename *filename, struct user_arg_ptr argv, struct user_arg_ptr envp, int flags)`, matching the 3.14+ hook family documented upstream. Do not copy the deprecated `do_execve` pattern.
- The source exposes `faccessat` and `faccessat2`. The integration script applies the handler to `faccessat` with `flags=NULL`, and to `faccessat2` with `&flags`; this is an explicit extension because the audited handler prototype accepts an optional flags pointer.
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

Static hook-site inventory and handler-prototype mapping are complete. The repository now pins the exact BakaSU source and includes an idempotent preparation script that applies the reviewed hooks in the build workspace. This is not yet a compile or runtime pass; BakaSU root remains NOT VERIFIED until CI resolves Kconfig and the full kernel build compiles the built-in objects.

The preparation script does not commit generated modifications into the kernel submodule, change DTS/firmware/boot images, or touch ROM partitions.


## 2026-12-16 — exact release Kbuild and hook-check audit

The complete BakaSU release-tag kernel source was inspected at the pinned commit, including `kernel/Kbuild`, `kernel/Kconfig`, `kernel/feature/sucompat.c`, `kernel/feature/sucompat.h`, `kernel/hook/setuid_hook.c`, `kernel/hook/lsm_hooks.c`, and `kernel/tools/manual_hook_check.mk`.

### Integration constraints confirmed from the actual source

1. `kernel/Kbuild` selects the Tracepoint implementation whenever `CONFIG_KSU_TRACEPOINT_HOOK` is set. Its default Kconfig choice is Tracepoint, so the Beryllium config must explicitly set `CONFIG_KSU_MANUAL_HOOK=y` and leave Tracepoint unset.
2. Manual Hook requires `CONFIG_KSU=y` (built-in); `KSU=m` is rejected by its Kconfig dependency.
3. The release Kbuild expects a Git checkout/submodule: it checks for a parent `.git`, calls `git rev-list`, `git describe`, and `git diff-index`. A plain copied directory or an unpinned setup-script clone is not a reproducible integration.
4. The release Kbuild includes `tools/manual_hook_check.mk`, which performs compile-time grep checks for required hook call names. Merely having the target syscall functions is not enough.
5. The Kbuild's version classifier labels 5.10+ as “GKI 2.0” based on version number, but that is not proof that this device has a GKI vendor interface. Do not let this internal label override the actual custom non-GKI Beryllium integration decision.

### Exact Manual Hook checks versus the pinned target

The release `manual_hook_check.mk` requires the following call names in these target files:

| Required source check | Pinned target file | Current source finding |
|---|---|---|
| `ksu_handle_execveat` | `fs/exec.c` | MISSING; `do_execveat_common` exists, but the BakaSU hook call is not integrated. |
| `ksu_handle_faccessat` | `fs/open.c` | MISSING; `SYSCALL_DEFINE3(faccessat)` exists, but no BakaSU hook call. |
| `ksu_handle_stat` | `fs/stat.c` | MISSING; stat syscall implementations exist, but no BakaSU hook call. |
| `ksu_handle_newfstat_ret` | `fs/stat.c` | MISSING; return hook not integrated. |
| `ksu_handle_fstat64_ret` | `fs/stat.c` | MISSING; return hook not integrated. |
| `ksu_handle_sys_reboot` | `kernel/reboot.c` | MISSING; reboot syscall exists, but no BakaSU hook call. |
| `ksu_handle_setresuid` | `kernel/sys.c` | Conditional: required only if `CONFIG_KSU_MANUAL_HOOK_AUTO_SETUID_HOOK` is disabled. Target has `__sys_setresuid`; no manual hook call is integrated. |
| `ksu_handle_sys_read` | `fs/read_write.c` | Conditional: required only if `CONFIG_KSU_MANUAL_HOOK_AUTO_INITRC_HOOK` is disabled. Target has `SYSCALL_DEFINE3(read)`; no manual hook call is integrated. |
| `ksu_handle_input_handle_event` | `drivers/input/input.c` | Conditional: required only if `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK` is disabled. Prefer the release's automatic input-handler route first to avoid duplicate event processing. |

The target's underlying functions were inspected at the pinned Linux 5.10.3 commit. Their presence is only a patch insertion point; it does not satisfy the release's grep-based integration checks or prove correct hook semantics. The exact BakaSU handler prototypes and control flow must be matched before adding each call. In particular, the stat return hooks need careful handling of native and compat syscalls and must preserve original syscall return/error behavior.

### Updated decision

- [x] Exact release-tag kernel Kbuild and Manual Hook checker inspected.
- [x] Required versus optional/conditional hook call names enumerated.
- [x] Confirmed current target lacks all mandatory BakaSU hook call names.
- [x] Confirmed current target has the underlying syscall/function insertion points.
- [ ] Map every BakaSU handler prototype to the exact target call arguments and return path.
- [ ] Write separate, minimal patches for mandatory hooks; keep auto LSM/input hooks enabled only after their target API and runtime behavior are validated.
- [ ] Integrate BakaSU as a pinned Git submodule/source dependency and verify deterministic version metadata.
- [ ] Run the release's own Manual Hook compile checks and full kernel build with BakaSU enabled.
- [ ] Test manager handshake, su grant, app profiles, module install/uninstall, SELinux, reboot and ARM32 compatibility on device.

**Status remains NOT INTEGRATED.** This source audit found the exact compile-time blockers; no kernel source, defconfig, DTS, firmware or boot image was modified. The root integration must remain a separate revertible patch series and must not be mixed into the boot-critical GPU/display or memory-management changes.


## 2026-12-16 — pinned source preparation added

- Added BakaSU as a Git submodule at `third_party/BakaSU`, pinned to release commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- Added `tools/prepare_bakasu.py`. It verifies both source pins, fetches the exact release tag and complete BakaSU history for deterministic Kbuild metadata, creates the `drivers/kernelsu` symlink, wires Kconfig/Kbuild, applies exact-context guarded Manual Hook call sites, and updates only the target defconfig.
- Mandatory call sites prepared: execveat pre/post, faccessat plus faccessat2 flags-aware call, native/compat stat path and return hooks, and sys_reboot.
- Automatic setuid/initrc LSM and input-handler routes are explicitly enabled from the release Kconfig defaults. No duplicate manual input hook is added.
- `CONFIG_KALLSYMS_ALL=y` is retained, so optional static SELinux export changes are not applied. SUSFS and Tracepoint hook remain disabled.
- The source-audit workflow runs the preparation script, resolves `beryllium_defconfig`, and invokes the release Kbuild in dry-run mode to execute its own Manual Hook checks.
- The full build script invokes the same preparation step before compile. This does not claim BakaSU compilation, manager handshake, root grant or on-device success; those remain pending.

## Source-audit verification — 2026-12-16

- Source/framework run [49688261779](https://github.com/synarwars/SynThink-5.10/actions/runs/49688261779) completed SUCCESS on `e84f663ffd3e11333f7edd59dc0073d878256cac`.
- `tools/prepare_bakasu.py` completed on the pinned kernel and BakaSU commits. The generated config resolved successfully with built-in Manual Hook, automatic LSM/input hooks, ARM32 compatibility and KALLSYMS_ALL enabled; Tracepoint and SUSFS remained disabled.
- `make -n drivers/kernelsu/` parsed the BakaSU Kbuild and passed its own Manual Hook source checks. This was a Kbuild dry-run, not compilation of BakaSU objects.
- The source audit's shell validation passed after restoring the build script and adding the BakaSU config assertions. Previous failures were fail-closed selector ambiguity and shell syntax; both were fixed and are not current blockers.
- Remaining gates: full object compilation, `vmlinux` link, runtime manager/API handshake, root grant, module behavior, Magisk ramdisk test and physical boot.