## Current Build #311 status — 2026-12-16 18:05 UTC

The earlier sections that describe BakaSU as not yet linked are historical and superseded by Build #311. The current build script fetches the exact pinned commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`, stages the kernel subtree and Manual Hook call sites, selects `CONFIG_KSU=y` + `CONFIG_KSU_MANUAL_HOOK=y`, disables Tracepoint and SUSFS, and compiles the BakaSU subtree. Build #311 logs identify BakaSU v4.2.0-rc3 and the Manual Hook selection; the compile and Kbuild source checks pass.

Still unverified: BakaSU manager detection, root grant/revoke, SELinux runtime, app process execution, reboot, suspend/resume, and physical POCO F1 boot. The source compile does not establish working root access. Magisk ramdisk preservation is separate and untested; simultaneous module-manager support is not promised.

See [current continuation ledger](bringup/CONTINUATION_STATUS_2026-12-16_1805.md).
# BakaSU / ReSukiSU v4.2.0-rc3 Integration Plan

Updated: 2026-12-15

## Target and pin

Requested root target: [BakaSU v4.2.0-rc3](https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3).

- Tag: `v4.2.0-rc3`
- Resolved tag commit: `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`
- Target architecture: arm64 POCO F1 / SDM845.
- Kernel class: device-specific non-GKI Linux 5.10.3 source branch.

The tag is pinned by commit SHA so future tag movement or default-branch changes cannot silently alter the kernel source used in a reproducible build.

## Original ROM root evidence

The dual-boot-image audit recovered the embedded configs:
- Primary ArrowOS `boot.img` config (Linux 4.9.337): `CONFIG_KSU=y` and `CONFIG_KSU_LSM_SECURITY_HOOKS=y`.
- Alternate `boot-4.9-gua.img` embedded config (header identifies Linux 4.9.230): `CONFIG_KSU` is not set, despite KernelSU-family strings in the decompressed kernel. Do not treat those strings alone as proof of active root hooks.

This confirms the primary ROM kernel used a KSU-family kernel root path. The 5.10 target still needs its own pinned BakaSU/KSU integration and manual-hook compatibility work; copying the config symbol alone is insufficient.

## Correct hook mode for this target

BakaSU's tagged Kconfig offers Tracepoint Syscall Redirect, Manual Hook, and SUSFS Inline Hook. Its documentation says Tracepoint Syscall Redirect is for GKI 2.0 kernels, while Manual Hook supports non-GKI kernels from Linux 3.4 onward. This project is a non-GKI device kernel, not an Android GKI 2.0 kernel.

Therefore the intended initial integration is:

- `CONFIG_KSU=y`
- `CONFIG_KSU_MANUAL_HOOK=y`
- Tracepoint hook disabled.
- SUSFS disabled initially.
- Keep the KSU debug option disabled in production builds.

BakaSU's manual-hook Kconfig has automatic setuid, init.rc/sys_read and input hooks. These are not assumed safe solely because Kconfig defaults are enabled: inspect the exact tagged hook implementation against this kernel's LSM, syscall and input APIs, compile, and then test root grant/revoke, boot, suspend/resume and SELinux on hardware.

## Integration method

Do not pipe an unpinned remote setup script into the kernel build. The v4.2.0-rc3 `kernel/setup.sh` contains legacy repository naming and tracks a moving default branch when called without a commit. For reproducibility, CI should instead:

1. Clone `https://github.com/Baka-SU/BakaSU.git`.
2. Checkout exact commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
3. Verify `kernel/Kconfig`, `kernel/Makefile` and expected hook source files exist.
4. Link the tagged `kernel/` subtree into this kernel's `drivers/kernelsu` path.
5. Add the Kconfig and Makefile references idempotently.
6. Enable Manual Hook only after checking the tagged code's hook points and the selected 5.10 tree.
7. Record the BakaSU commit in the build manifest and verify the linked sources and resolved config.

The source link/config integration is not yet applied to the build tree. It is intentionally held behind the base-kernel CI gate so a root patch cannot obscure the first kernel-core build failure.\n\n## Manual-hook source compatibility audit\n\nThe exact tagged `kernel/Kbuild` includes `tools/manual_hook_check.mk`, which hard-fails the build if required hook markers are missing. A direct source scan of the selected `pundiramit/linux:beryllium-android-5.10` branch found none of the required BakaSU hook markers in the checked files:\n\n- `fs/exec.c`: missing `ksu_handle_execveat`.\n- `fs/open.c`: missing `ksu_handle_faccessat`.\n- `fs/stat.c`: missing `ksu_handle_stat`, `ksu_handle_newfstat_ret`, and `ksu_handle_fstat64_ret`.\n- `kernel/reboot.c`: missing `ksu_handle_sys_reboot`.\n- `security/security.c`: no legacy incompatible `ksu_handle_rename` marker was found.\n- `drivers/input/input.c`: no BakaSU input hook marker was found; the tagged Kconfig enables the input-handler route by default, so no manual input hook is required unless that route proves unsuitable.\n\nThe tagged Kbuild also checks that the kernel does not contain obsolete `ksu_vfs_read_hook` or `is_ksu_transition` markers. The initial source scan found neither. `CONFIG_KALLSYMS_ALL=y` is already part of the SynThink build config gate, which avoids the tagged Kbuild's separate static-symbol export patch list.\n\n**Conclusion:** BakaSU is not a drop-in link-only integration. Manual syscall hook patches for execveat, faccessat, stat return/path handling, and reboot must be ported carefully to this exact 5.10 tree, reviewed for 32-bit compat behavior, then compiled and tested. Do not turn on `CONFIG_KSU` until these patches and the exact Kbuild checks pass. The automatic LSM setuid/init.rc hooks and input-handler route must also be tested, not merely assumed.

## SUSFS

Do not enable BakaSU SUSFS in the first integration. BakaSU's current integration guide explicitly says SUSFS is no longer supported out-of-the-box for non-GKI kernels and requires manually backporting the matching kernel-side patches (the guide points to a GKI Android 12 5.10 branch). That is a separate, high-risk patch series and must be version-matched, audited and tested independently. SUSFS is not required for basic BakaSU root access.

## Magisk coexistence

Magisk and BakaSU are separate root mechanisms: Magisk patches/preserves the boot ramdisk; BakaSU adds kernel-side root hooks. A dual-root setup is not considered verified until both are tested on the exact ArrowOS boot image. Their module systems may conflict; do not promise simultaneous Magisk modules and BakaSU metamodules/magic mount without explicit testing. The initial target should be Magisk ramdisk compatibility plus BakaSU `su` only, with one module manager active at a time.

## Validation gates

- [ ] Base Linux 5.10 `vmlinux`, modules and both device DTBs build cleanly before root integration.
- [ ] Pinned BakaSU source is checked out at the exact commit above.
- [ ] Kconfig/Makefile link integration is idempotent and passes `git diff --check`.
- [ ] `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y` survive `olddefconfig`; Tracepoint and SUSFS are off.
- [ ] BakaSU hook source compiles without warnings/errors that indicate API mismatch.
- [ ] Manager recognizes the kernel and root grant/revoke works.
- [ ] SELinux remains enforcing; verify init, input, app launch, suspend/resume and reboot.
- [ ] Magisk patched ramdisk remains intact after kernel replacement and both root modes are tested separately.
- [ ] Physical POCO F1 boot test with recovery/fastboot rollback available.

## References

- BakaSU v4.2.0-rc3 release: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- BakaSU integration guide: https://bakasu.org/guide/build
- BakaSU install guide: https://bakasu.org/guide/install
- Tagged source Kconfig: https://github.com/Baka-SU/BakaSU/blob/v4.2.0-rc3/kernel/Kconfig
- Tagged source setup script: https://github.com/Baka-SU/BakaSU/blob/v4.2.0-rc3/kernel/setup.sh

This document is a source-audit and implementation plan, not a claim that BakaSU is already integrated or working.


## Exact v4.2.0-rc3 setup/Kbuild behavior verified

The tagged files were inspected directly at commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`:

- `kernel/setup.sh` clones the legacy `ReSukiSU/ReSukiSU` repository into a directory named `KernelSU`; with no argument it follows the moving `main` branch and runs `git pull`. It must not be used as-is for this Baka-SU/BakaSU project.
- `kernel/Kbuild` requires the BakaSU kernel directory to retain Git metadata (it checks for the parent `.git` directory), so a detached copy of source files is not a valid integration. CI should clone the BakaSU repository at the pinned commit and link its `kernel/` directory while retaining the clone's `.git` metadata.
- `kernel/Kconfig` defaults the hook choice to Tracepoint. This project must explicitly select `CONFIG_KSU_MANUAL_HOOK=y` and ensure `CONFIG_KSU_TRACEPOINT_HOOK` and `CONFIG_KSU_SUSFS` are unset.
- `kernel/Kbuild` includes `tools/manual_hook_check.mk` for Manual Hook. The build must pass that exact upstream checker after the missing call sites are ported.
- Although the source Kbuild labels Linux 5.10+ as GKI 2.0 by version-number heuristic, this device tree is still a **non-GKI device kernel**. Do not use the Tracepoint hook merely because the version is 5.10.

The base build is now verified by SynThink Build #155. BakaSU remains a separate next-stage integration: no KSU source has been linked, no manual hook patch has been applied, and no BakaSU config or runtime result is claimed.


## Updated decision after Build #155

Build #155 proves the base Linux 5.10.3 tree compiles with the current configuration, but it does not include BakaSU. The log confirms the KProbe/Kallsyms prerequisites are enabled, not that BakaSU hooks are present or working.

The official BakaSU documentation distinguishes GKI2 Tracepoint hook from Manual Hook for non-GKI kernels; the current BakaSU Kconfig also defaults its hook choice to Tracepoint. Therefore the SynThink non-GKI target must explicitly select Manual Hook after source integration and must not infer GKI2 eligibility from the 5.10 version number alone.

Current hard blockers remain the missing manual-hook call sites listed above. The required next step is a source-level port of the pinned hook calls and their 32-bit compat paths, followed by BakaSU's own `manual_hook_check.mk` and a clean compile. Do not change the build script to turn on `CONFIG_KSU` yet.

Build #155 also produced zero loadable modules. This is not itself a BakaSU failure (BakaSU is intended to be built into the kernel here), but it confirms that `CONFIG_MODULES=y` is not evidence that any root or device module has been built.

Official references rechecked:
- BakaSU release tag: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- BakaSU non-GKI build/manual integration: https://bakasu.org/guide/build
- Tagged hook-mode Kconfig: https://github.com/Baka-SU/BakaSU/blob/v4.2.0-rc3/kernel/Kconfig

Status remains: source pin audited; source not linked; manual hooks not ported; BakaSU not compiled; no runtime root validation.


## Exact Linux 5.10 manual-hook port map — 2026-12-15

The BakaSU Manual Integrate reference was checked against the actual selected `pundiramit/linux:beryllium-android-5.10` source files. This is the target-specific port map; do not copy snippets from older kernels without matching the 5.10 function signatures.

| Hook | Target 5.10 location | Current source finding | Required action |
|---|---|---|---|
| execve | `fs/exec.c`, `do_execveat_common()` | Function exists with `struct filename *`, `struct user_arg_ptr` argv/envp and `int flags`; no BakaSU hook | Add pre/post hooks using the exact 5.10+ `execveat` form; ensure post hook runs on every `out_ret` path and does not bypass cleanup |
| faccessat | `fs/open.c`, `SYSCALL_DEFINE3(faccessat, ...)` | Wrapper calls `do_faccessat(dfd, filename, mode, 0)`; no BakaSU hook | Add `ksu_handle_faccessat(&dfd, &filename, &mode, NULL)` before dispatch; keep `faccessat2` behavior unchanged unless BakaSU reference requires it |
| stat | `fs/stat.c`, `newfstatat` and return paths | `newfstatat`, `newfstat`, and compat `fstat64`/`fstatat64` paths exist; no BakaSU hooks | Add `ksu_handle_stat` to path-based stat syscalls and the correct post-return hooks to descriptor stat calls; verify 32-bit compat guards and pointer types |
| reboot | `kernel/reboot.c`, `SYSCALL_DEFINE4(reboot, ...)` | Exact syscall exists; no BakaSU hook | Add `ksu_handle_sys_reboot(magic1, magic2, cmd, &arg)` before permission/magic validation, matching BakaSU reference |
| input | `drivers/input/input.c`, `input_event()` | Standard input handler is intact; no BakaSU hook | Prefer BakaSU's automatic input-handler route if its Kconfig option works; only add manual input hook if compile/runtime audit proves automatic route unsuitable |
| setuid | LSM `task_fix_setuid` route / `kernel/sys.c` | `__sys_setresuid()` exists | For this 5.10 kernel, retain automatic LSM setuid hook; test root transitions. Do not add duplicate manual hook by default |
| init.rc read | LSM `file_permission` route / `fs/read_write.c` | `SYSCALL_DEFINE3(read, ...)` exists | Retain automatic LSM init.rc hook; test manager installation and init.rc read behavior |

Additional confirmed details:
- The target `fs/exec.c` uses the modern `do_execveat_common()` path, so the BakaSU 3.14+ `ksu_handle_execveat` / `ksu_handle_post_execveat` pattern is the relevant family, not the deprecated `do_execve` form.
- The target `fs/open.c` exposes both `faccessat` and `faccessat2`; the BakaSU reference hook explicitly targets `faccessat`. Do not silently rewrite the `faccessat2` semantics.
- The target `fs/stat.c` contains compat stat64 code. Since Android userspace may run 32-bit processes, the final patch must cover the required compat stat path and be built with `CONFIG_COMPAT` rather than merely adding 64-bit hooks.
- `security/selinux/selinuxfs.c` currently defines `write_op` and `sel_handle_status_ops` as static, but the build uses `CONFIG_KALLSYMS_ALL=y`; BakaSU's documented static-symbol export patch list can therefore be avoided according to its manual integration guide. Keep `KALLSYMS_ALL` enabled and verify resolved config.
- `drivers/input/input.c` has the normal `input_event()` implementation. BakaSU's manual integration guide says this hook is generally unnecessary when `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y`; verify the tagged Kconfig and runtime before deciding to add it manually.
- The BakaSU guide says setuid and init.rc read hooks can be automatically applied via LSM for kernels up to 6.8. For this 5.10 target, use that route initially and avoid duplicate call sites.

**Not implemented:** no BakaSU source checkout/link, no hook patch, no `CONFIG_KSU` enablement, no BakaSU build or runtime test. This map is an audit result only. The next implementation must be a separately reviewable patch set, followed by the exact BakaSU `manual_hook_check.mk` and a fresh complete kernel build. Do not enable root in the production defconfig until that gate passes.

References:
- BakaSU Manual Integrate: https://bakasu.org/guide/manual-integrate
- BakaSU build guide: https://bakasu.org/guide/build
- Pinned BakaSU v4.2.0-rc3: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- Selected kernel branch: https://github.com/pundiramit/linux/tree/beryllium-android-5.10


## Revalidation after Build #157 — 2026-12-16

The base Linux 5.10 build is now green, so the BakaSU work can move from planning into a controlled integration stage. It is still not safe to enable BakaSU in the production defconfig before the kernel has a known-good boot and the required hook points are verified.

### Release and hook-mode confirmation

- The requested `v4.2.0-rc3` release resolves to commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. It is a release candidate, not a final stable 4.2.0 release.
- BakaSU's published compatibility notes state that Manual Hook supports Linux 3.4+, while Tracepoint Syscall Redirect is restricted to GKI 2.0. This Beryllium 5.10 source is a device-specific **non-GKI** kernel; Linux version 5.10 alone does not make it GKI.
- Therefore the only approved initial integration mode is `CONFIG_KSU=y` + `CONFIG_KSU_MANUAL_HOOK=y`; Tracepoint and SUSFS remain disabled.
- The tag's Kconfig defaults its hook choice to Tracepoint, so the build must explicitly select Manual Hook and assert the resolved config after `olddefconfig`.
- The BakaSU integration guide's Manual Hook checker is mandatory. Do not bypass its checks or mark the integration complete based only on linking the source directory.
- Do not execute the tagged setup script unmodified: its historical clone path can pull a moving ReSukiSU repository/branch instead of the requested Baka-SU tag. CI must clone Baka-SU at the exact pinned commit and preserve the clone's Git metadata required by its Kbuild logic.

### Safe sequence

1. Preserve the Build #157 baseline and capture a known-good device boot/rollback path before changing root hooks.
2. Clone Baka-SU at the pinned commit in a dedicated build step; do not vendor a floating branch.
3. Inspect the exact Linux 5.10 call sites and the Manual Hook checker requirements for setuid, init.rc read, input event and other version-gated hooks.
4. Apply only the required 5.10-compatible hook patches. Keep each patch isolated and use `git diff --check`.
5. Enable Manual Hook only in a dedicated CI config variant; assert Tracepoint and SUSFS are not selected.
6. Run the upstream Manual Hook validation, then compile `vmlinux` and all configured built-in/module targets.
7. Test BakaSU manager detection, su grant/revoke, SELinux enforcing, app launch, input, suspend/resume and reboot on the physical phone.
8. Test Magisk ramdisk preservation separately. Only after each mode works alone should a combined setup be tested; keep one module/mount manager active at a time until conflicts are ruled out.

### Current status after Build #157

- [x] Base Linux 5.10.3 AArch64 `vmlinux` and current MP v2.1 DTB compile.
- [x] Pinned BakaSU tag and source commit are recorded.
- [ ] BakaSU source is not yet linked into the kernel tree.
- [ ] Manual Hook call sites have not yet been ported or validated against the exact 5.10 branch.
- [ ] No `CONFIG_KSU=y` or `CONFIG_KSU_MANUAL_HOOK=y` production build has been produced.
- [ ] No BakaSU manager/root runtime test has been performed.
- [ ] Magisk ramdisk preservation and Magisk module behavior have not been tested on device.

References: [BakaSU compatibility and hook modes](https://github.com/Baka-SU/BakaSU), [official build/integration guide](https://bakasu.org/guide/build), [v4.2.0-rc3 release](https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3), [Build #157](https://github.com/synarwars/SynThink-5.10/actions/runs/49668790538).


## Official documentation recheck — 2026-12-16

The official BakaSU project documentation and release page were rechecked:

- The v4.2.0-rc3 release is a **pre-release** and points to commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`; keep the exact commit pinned rather than following `main`.
- The project README states that Tracepoint Syscall Redirect is for GKI 2.0, while Manual Hook supports Linux 3.4 through 6.18. This POCO F1 target remains a non-GKI device kernel even though it uses Linux 5.10.
- The official build guide requires a bootable base kernel first, then a manual non-GKI integration. It explicitly warns that SUSFS is no longer supported out-of-the-box for non-GKI kernels and requires a separately matched kernel-side backport.
- The release's Kconfig defaults its hook choice to Tracepoint, so the SynThink defconfig must explicitly select Manual Hook if/when integration is performed. Do not rely on upstream defaults.

Official source references:
- Release: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- Project compatibility and hook-mode notes: https://github.com/Baka-SU/BakaSU
- Official non-GKI build/manual integration guide: https://bakasu.org/guide/build
- Tagged Kconfig: https://github.com/Baka-SU/BakaSU/blob/v4.2.0-rc3/kernel/Kconfig

This recheck does not change the integration status: source is pinned/audited only; no BakaSU source is linked into the kernel, no Manual Hook call sites are patched, no BakaSU build has passed, and no device root test has been performed.


## Exact Manual Hook call-site audit — selected 5.10 source

Audited the actual files from `pundiramit/linux:beryllium-android-5.10` against the pinned v4.2.0-rc3 `manual_hook_check.mk`. None of the required hook identifiers is present in the target source yet. The current clean base build therefore does **not** imply BakaSU can be enabled.

### Required call sites missing

| BakaSU checker requirement | Target file | Target 5.10 structure observed | Status |
|---|---|---|---|
| `ksu_handle_execveat` / post-exec hook | `fs/exec.c` | `do_execveat_common()` plus native and compat wrappers `do_execve()`, `do_execveat()`, `compat_do_execve()`, `compat_do_execveat()` | Missing; adapt hook around common execution path without changing error/retval semantics. |
| `ksu_handle_faccessat` | `fs/open.c` | `SYSCALL_DEFINE3(faccessat)` and `SYSCALL_DEFINE4(faccessat2)` call `do_faccessat()` | Missing; hook the legacy faccessat path and review faccessat2 separately. |
| `ksu_handle_stat` | `fs/stat.c` | `newfstatat` and compat `fstatat64` wrappers | Missing; hook path/flags before VFS stat lookup. |
| `ksu_handle_newfstat_ret` | `fs/stat.c` | `newfstat` returns after `cp_new_stat()` | Missing; hook output pointer before returning. |
| `ksu_handle_fstat64_ret` | `fs/stat.c` | `fstat64` exists in the compat/stat64 section | Missing; preserve 32-bit userspace compatibility. |
| `ksu_handle_sys_reboot` | `kernel/reboot.c` | `SYSCALL_DEFINE4(reboot)` | Missing; insert only at the documented syscall boundary and preserve capability/magic checks. |

### Automatic hooks available in this kernel generation

- The pinned Kconfig defaults `KSU_MANUAL_HOOK_AUTO_SETUID_HOOK=y` and `KSU_MANUAL_HOOK_AUTO_INITRC_HOOK=y`; BakaSU registers these through LSM hooks on supported kernels below 6.8.
- `KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y` uses the input-handler path and avoids manually inserting a call in `drivers/input/input.c`.
- Do not disable these automatic paths unless a separately reviewed manual implementation is added.
- The BakaSU checker also rejects incompatible leftovers. The selected 5.10 source currently has none of the forbidden markers `ksu_vfs_read_hook`, `is_ksu_transition` or `ksu_handle_rename` in the checked files.

### Port decision

- Do not paste the guide's sample hunks blindly: this 5.10 `fs/exec.c` has a different internal structure from the sample. In particular, `do_execveat_common()` directly implements the exec path and is called by four native/compat wrappers. The integration must preserve `struct user_arg_ptr`, `struct filename`, error-pointer handling and post-exec return semantics.
- Next step is a dedicated patch set for these call sites, followed by a source-level audit and a CI build with BakaSU linked at the exact tag. Keep `CONFIG_KSU` disabled in the normal base build until that isolated variant passes the upstream checker and compiles.
- This is an exact source audit only. No hook patch, BakaSU source link, KSU config or runtime root feature has been applied yet.

Audit sources: [pinned v4.2.0-rc3 Manual Hook checker](https://github.com/Baka-SU/BakaSU/blob/v4.2.0-rc3/kernel/tools/manual_hook_check.mk), [Manual Hook integration reference](https://resukisu.org/guide/manual-integrate), [Build #157](https://github.com/synarwars/SynThink-5.10/actions/runs/49668790538).


## Base build revalidated before root integration — Build #165

Run [#165](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226) completed successfully after the FDT parser correction. It compiled the current Linux 5.10.3 `vmlinux`, built and identity-checked the MP v2.1 Beryllium DTB, verified the resolved base config and uploaded diagnostics. This satisfies a clean compile baseline for a separately reviewable BakaSU compile experiment; it does **not** establish a bootable device baseline.

The exact requested BakaSU release remains pinned to `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. Official project documentation still identifies Manual Hook as the non-GKI-compatible route and explicitly says non-GKI SUSFS requires a separate kernel-side backport. No source has been linked yet.

### Current implementation gate

- [x] Base kernel compile + current MP v2.1 DTB + config/output checks are green in Build #165.
- [x] Exact BakaSU release commit and required Manual Hook checker/call-site scope documented.
- [ ] Add BakaSU as a pinned build dependency at the exact commit (do not use the moving setup script).
- [ ] Review the exact 5.10 call-site diffs for execveat, faccessat, stat/newfstat, compat fstat64 and reboot; preserve native/compat semantics.
- [ ] Run the upstream `manual_hook_check.mk` without suppressing any check.
- [ ] Build a separate CI-only BakaSU variant with `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, Tracepoint off and SUSFS off; do not change the baseline defconfig until the isolated variant passes.
- [ ] Validate manager UAPI/version handshake, su grant/revoke, SELinux enforcing, input, suspend/resume and reboot on a physical POCO F1.
- [ ] Validate Magisk ramdisk preservation separately against the ROM's boot header/ramdisk/AVB requirements. Do not claim Magisk runtime compatibility from a kernel compile.
- [ ] Test coexistence only after both root paths work independently; keep module-manager conflicts isolated.

**Decision:** BakaSU is now eligible for a dedicated compile-only integration branch, but it is not eligible for production enablement or a boot image. The device has not yet demonstrated that the 5.10 kernel can boot the target Linux 4.9 vendor ROM.


## Implementation checkpoint — 2026-12-16

The pinned BakaSU integration is now staged in the build framework; the earlier sections above describe the pre-implementation audit.

### Changes now staged

- CI clones BakaSU tag `v4.2.0-rc3` and checks out exact commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- The clone retains its `.git` metadata and is linked as `drivers/kernelsu`, satisfying the tagged Kbuild's Git-metadata check.
- The build script adds `source "drivers/kernelsu/Kconfig"` and `obj-$(CONFIG_KSU) += kernelsu/` idempotently.
- The config now explicitly selects `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, and the automatic setuid/initrc/input hook options. Tracepoint and SUSFS are disabled.
- Patch `apply-bakasu-manual-hooks.py` adds the required manual call sites in `fs/exec.c`, `fs/open.c`, `fs/stat.c`, and `kernel/reboot.c`: execveat pre/post, faccessat, stat path/return hooks, and reboot.
- The build workflow now asserts the resolved BakaSU configuration; the compatibility workflow applies patch 0007 and checks the call-site markers.

### CI status and limits

The first builds/validations before the final EDT patch context correction failed before kernel compilation at the FT8719 patch application step. The latest validation and build runs must complete to prove the combined patch stack and KSU Manual Hook checker:
- Patch validation #61 (old patch revision): https://github.com/synarwars/SynThink-5.10/actions/runs/49787934867
- Build #267: https://github.com/synarwars/SynThink-5.10/actions/runs/49787894552
- Build #268 (includes required KSU config assertions): https://github.com/synarwars/SynThink-5.10/actions/runs/49788030808

The manual hook call sites have been source-context checked against the pinned 5.10.3 tree, but the actual BakaSU `manual_hook_check.mk` and compilation have not yet passed. Do not claim root access works until Build Actions pass and a device test confirms manager detection, grant/revoke, SELinux enforcing, reboot and suspend/resume.

SUSFS remains disabled. Magisk ramdisk support remains a separate, unverified path. No physical boot or root test has been performed.


### Latest combined validation

The FT8719 DT2W patch hunk ranges have been corrected and merged to avoid overlapping old-file ranges. The BakaSU source fetch, Kconfig/Makefile integration and manual-hook source transformer are now in the same build pipeline. Validation #64 and full Build #272 are the current gates; both were still running at the last poll. No BakaSU compile or runtime root support is claimed until those gates pass.


### Manual Hook application method update — 2026-12-16

GitHub Actions #64 / Build #272 confirmed that the hand-authored unified diff for the manual hooks was brittle against the pinned source's fs/exec.c context. That patch has been removed. The build and validation workflows now use the idempotent .github/scripts/apply-bakasu-manual-hooks.py transformer, which inserts the same hook declarations/calls at named function anchors and fails immediately if any anchor or required marker is missing. This avoids line-offset/fuzz ambiguity and keeps patch application deterministic.

The transformer itself has not yet passed the new validation/full-build gates. The earlier #64/#272 failures are historical and do not indicate a successful BakaSU compile.


## Revalidation after integrated build #451 — 2026-12-17

- The current build framework now clones BakaSU/ReSukiSU v4.2.0-rc3 at exact commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`, links its kernel tree, applies the reviewed Manual Hook transformer, and selects `CONFIG_KSU=y` plus Manual Hook and the automatic setuid/initrc/input hook options. Tracepoint and SUSFS remain off.
- Build #451 passed the full kernel build and the CI config assertions for the BakaSU options. This is compile/config evidence only: no physical root manager handshake, su grant/revoke, SELinux, suspend/resume or reboot test has been performed.
- Reviewed the user-supplied compare `1bb23a222b05...8b98ae9133db`: it contains one change to `scripts/ksubot.py` for Telegram CI-version formatting, not kernel hooks, Kbuild, Kconfig or Manual Hook implementation. It is therefore not a kernel integration update and is not cherry-picked into this kernel. The supplied Manager-debug ZIP is a userspace manager artifact, not a kernel source dependency.
- Keep the exact tested kernel source pin unchanged unless a later BakaSU commit changes kernel/Kbuild/Manual Hook files and passes the same checker/build gates. Do not transplant unrelated bot/UI changes.

**Current status:** BakaSU/ReSukiSU Manual Hook is linked and compile/config validated in CI; runtime root is not yet certified. Magisk remains a separate boot-image/ramdisk path and must be validated by the final installer and device boot tests.

## Latest verified build — #452 (2026-12-17)

Build #452 (run 50113884717, commit ebb170bfe586840f64ad8aa71ca5fc1aac78b8e0) completed successfully. The pinned BakaSU v4.2.0-rc3 kernel tree was compiled with CONFIG_KSU=y and Manual Hook enabled; the build also completed the normal kernel, SSR/PIL module, Image.gz, LZ4 v1.10.0 API audit and seven DTB identity checks. This remains compile/config evidence only. It does not prove manager handshake, su grant/revoke, SELinux runtime behavior, Magisk ramdisk preservation, physical boot or root stability.

User-supplied BakaSU compare 1bb23a2...8b98ae9 changes Telegram bot formatting only; it does not contain kernel Manual Hook or Kbuild changes. The userspace Manager-debug ZIP is not a kernel source dependency.
