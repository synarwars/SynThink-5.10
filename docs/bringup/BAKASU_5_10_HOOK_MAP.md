# BakaSU v4.2.0-rc3 Manual Hook map for Linux 5.10.3

Updated: 2026-12-15

## Scope

This document maps the exact Manual Hook requirements from BakaSU v4.2.0-rc3 to the selected `pundiramit/linux:beryllium-android-5.10` source. It is an audit artifact, not an applied patch or a claim of working root.

Pinned BakaSU tag commit: `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.

## Required source call sites

| Hook | Linux 5.10.3 target | Required work |
|---|---|---|
| execve | `fs/exec.c`, `do_execveat_common()` (line 1855; native/compat wrappers at 2062/2083) | Add pre-exec and post-exec handlers around the common execution path; preserve filename lifetime and error paths. |
| faccessat | `fs/open.c`, `do_faccessat()` (line 397; syscall wrapper at 469) | Port documented 4.19+ hook contract while preserving this kernel's `flags` parameter. |
| stat path | `fs/stat.c`, `newfstatat()` (line 370) and `fstatat64()` (line 521) | Add `ksu_handle_stat()` with native and 32-bit compat behavior. |
| stat return | `fs/stat.c`, `newfstat()` (line 383), `fstat64()` (line 510), compat `newfstat` (line 679) | Add return handlers without changing syscall errors or user-pointer semantics. |
| reboot | `kernel/reboot.c`, `SYSCALL_DEFINE4(reboot, ...)` | Add `ksu_handle_sys_reboot()` before permission checks. The checker selects this file for kernels newer than 3.11; `kernel/sys.c` is not the target here. |

## Exact checker requirements

The tagged `kernel/tools/manual_hook_check.mk` checks for:

- `ksu_handle_execveat` in `fs/exec.c`.
- `ksu_handle_faccessat` in `fs/open.c`.
- `ksu_handle_stat`, `ksu_handle_newfstat_ret` and `ksu_handle_fstat64_ret` in `fs/stat.c`.
- `ksu_handle_sys_reboot` in `kernel/reboot.c` for this kernel version.
- Absence of obsolete `ksu_vfs_read_hook` and `is_ksu_transition` markers.

With the tagged Kconfig defaults, setuid and init.rc hooks use the LSM path, and input uses the input-handler route. These are conditional alternatives; do not duplicate them with manual call sites unless the default route is unsuitable and the Kconfig is changed deliberately. The official 3.14+ integration guide additionally requires the post-exec handler even though the checker grep only checks the pre-exec marker.

## Current source findings

The selected Linux 5.10.3 branch currently has none of the required markers in the files above. Its syscall layout matches the modern 3.14+ hook family described by BakaSU. The target `fs/exec.c` has a common `do_execveat_common()` path and separate native/compat syscall wrappers; the hook must cover both paths without double invocation. `fs/open.c` has `do_faccessat(dfd, filename, mode, flags)`. `fs/stat.c` has native and compat stat entry points. Reboot is implemented in `kernel/reboot.c`.

## Safe implementation order

1. Fetch the exact tagged BakaSU handler prototypes and manual integration reference; do not infer function signatures.
2. Add declarations under `#ifdef CONFIG_KSU_MANUAL_HOOK` and place hooks at the exact semantic points in each syscall path.
3. Preserve native and 32-bit compat behavior, return codes, filename references, pointer validation and reboot permission ordering.
4. Run BakaSU's exact `manual_hook_check.mk` and `git diff --check`.
5. Compile with the pinned BakaSU source and Manual Hook enabled; keep Tracepoint and SUSFS disabled.
6. Test manager detection, grant/revoke, SELinux enforcing, init, app execution, input, reboot, suspend/resume and recovery rollback on physical Beryllium.

Do not enable `CONFIG_KSU` before steps 1–5 pass. Do not integrate SUSFS in this initial non-GKI stage; BakaSU's current guide requires a separate kernel-side SUSFS backport for non-GKI.

## References

- BakaSU v4.2.0-rc3: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- BakaSU Manual Hook checker: https://github.com/Baka-SU/BakaSU/blob/v4.2.0-rc3/kernel/tools/manual_hook_check.mk
- Official Manual Hook guide: https://bakasu.org/guide/manual-integrate
- Selected kernel source: https://github.com/pundiramit/linux/tree/beryllium-android-5.10

## Status

- [x] Pin BakaSU v4.2.0-rc3 commit.
- [x] Inspect the tagged hook checker and official integration guide.
- [x] Map the required hooks to the exact Linux 5.10.3 syscall functions.
- [x] Apply the Manual Hook call-site transformation through `.github/scripts/apply-bakasu-manual-hooks.py`; it is run by both the full build and patch-validation workflows.
- [x] Build #280 passed with BakaSU v4.2.0-rc3 linked and `CONFIG_KSU=y` / `CONFIG_KSU_MANUAL_HOOK=y`.
- [x] Build #280 log confirms the tagged BakaSU Kbuild checker reported every required Manual Hook marker found and confirmed the selected LSM/input-handler auto-hook modes.
- [ ] Validate manager detection, root grant/revoke, SELinux enforcing, reboot, suspend/resume and recovery on physical Beryllium.


## Manual Hook patch checkpoint — 2026-12-16

Patch `.github/patches/beryllium/0007-bakasu-manual-hooks.patch` adds the required BakaSU v4.2.0-rc3 call sites to the pinned Linux 5.10.3 source:
- `fs/exec.c`: `ksu_handle_execveat` before exec and `ksu_handle_post_execveat` before filename cleanup.
- `fs/open.c`: `ksu_handle_faccessat` in `do_faccessat`, covering the shared access syscall path.
- `fs/stat.c`: `ksu_handle_stat` in native/compat stat-at paths; `ksu_handle_newfstat_ret` and `ksu_handle_fstat64_ret` after successful stat copies.
- `kernel/reboot.c`: `ksu_handle_sys_reboot` before CAP_SYS_BOOT validation.

The automatic setuid, initrc/sys_read and input hooks remain enabled in the tagged Kconfig. The exact tagged `manual_hook_check.mk` must still run inside the full kernel build; source marker checks alone are not sufficient. Build #268 and the latest patch-validation run are pending. No runtime root claim is made.


### Deterministic source transformation

The previous hand-written diff is removed. .github/scripts/apply-bakasu-manual-hooks.py now inserts the manual hook declarations and calls using exact function/statement anchors, then verifies all seven required hook markers. The transformer is idempotent and is run by both the patch-validation and full-build workflows. It still needs to pass the next Actions run and the actual BakaSU Kbuild manual-hook checker.


## User-supplied BakaSU/ReSukiSU reference audit — 2026-12-17

The user supplied compare range `1bb23a222b05...8b98ae9133db`, Manager workflow run `47363854843`, and nightly Manager debug artifact.

- The compare range is exactly one commit ahead and changes only `scripts/ksubot.py` (3 additions / 3 deletions), replacing Telegram rich-message hashtag formatting. It does not modify `kernel/`, manual hooks, Kbuild, LSM integration, or kernel APIs.
- The supplied Manager workflow run `47363854843` completed successfully, but it is the **Build Manager** workflow. Its jobs build the Android manager APK and userspace `ksud`/init artifacts; it is not a Linux 5.10 kernel build or a POCO F1 runtime root test.
- The workflow config sets the manager application package to `com.resukisu.resukisu`, explaining the ReSukiSU naming in the supplied BakaSU distribution. The tag used by this kernel integration remains pinned to BakaSU `v4.2.0-rc3` commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- The tagged `kernel/tools/manual_hook_check.mk` explicitly checks the execveat, faccessat, stat-return, reboot and configured automatic hook paths. The current 5.10 build runs this checker as part of KernelSU Kbuild; Build #280 previously passed the checker.

Therefore the supplied compare and Manager run do not require a kernel-source change. The current kernel-side Manual Hook integration remains the appropriate baseline, while manager detection, root grant/revoke, SELinux enforcing, module loading, boot-image ramdisk preservation and recovery behavior still require device validation. Do not report the Manager APK build as proof of root working on the phone.

References:
- Compare: https://github.com/Baka-SU/BakaSU/compare/1bb23a222b05...8b98ae9133db
- Manager workflow: https://github.com/Baka-SU/BakaSU/actions/runs/47363854843
- Manual hook checker: https://github.com/Baka-SU/BakaSU/blob/v4.2.0-rc3/kernel/tools/manual_hook_check.mk
- Nightly manager debug artifact: https://nightly.link/Baka-SU/BakaSU/workflows/build-manager/main/Manager-debug.zip


## Current verification supersedes earlier snapshot — 2026-12-17

The historical "Current source findings" section above records the pre-transformation audit state. It is no longer the current build state: the deterministic transformer and patch are now applied in both validation and full-build jobs.

- [x] Build #367 passed with `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, and the configured manual-hook options present in the final kernel config.
- [x] Patch Validation #134 passed, including patch application in an isolated Linux 5.10.3 checkout.
- [x] The full build's tagged BakaSU Kbuild checker and configured hook validation passed.
- [ ] Physical-device manager detection, root grant/revoke, SELinux enforcing, module loading, reboot and suspend/resume remain untested.
- [ ] Magisk ramdisk preservation and recovery rollback remain unverified; no boot.img or flashable ZIP exists yet.

Build #367: https://github.com/synarwars/SynThink-5.10/actions/runs/49951276837  
Patch Validation #134: https://github.com/synarwars/SynThink-5.10/actions/runs/49951276898

Do not interpret the successful compile/checker as proof that BakaSU/ReSukiSU root works at runtime.


## User-supplied BakaSU comparison and Manager workflow review — 2026-12-17

The requested compare `1bb23a222b05...8b98ae9133db` was inspected through the GitHub compare API. It contains exactly one commit, `8b98ae9133db451b18069e162fd888742f7d2dd3`, changing only `scripts/ksubot.py` (3 additions, 3 deletions) to fix Telegram rich-message rendering. It does not change `KernelSU/kernel`, kernel hooks, Kbuild or syscall integration, so it is not a kernel-side patch to cherry-pick.

The supplied Actions run `47363854843` and nightly `Manager-debug.zip` refer to the BakaSU Manager/userspace workflow, not a POCO F1 Linux 5.10 kernel build. The current kernel build independently pins BakaSU source commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`, compiles `CONFIG_KSU=y` with Manual Hook integration, and records built-in KSU objects. Manager APK build success must not be used as evidence of kernel root runtime. Magisk ramdisk coexistence, root grant/revoke, SELinux enforcing and physical device tests remain outstanding.
