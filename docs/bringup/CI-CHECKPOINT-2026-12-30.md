# CI checkpoint — 2026-12-30

## Latest verified Actions result

- Workflow: Build SynThink Kernel 5.10 - POCO F1
- Run: [#574](https://github.com/synarwars/SynThink-5.10/actions/runs/52569197239)
- Run ID: `52569197239`
- Head commit: `192e0bf6abe2d9b1d07eed4f42a36aa0a5401f08`
- Conclusion: **failure**
- Job: `Build Linux 5.10 for beryllium`, job ID `162656487724`.

## Root cause found from the actual job log and diagnostic artifact

The main and isolated RebaseExp lanes both reached the end of source staging, but the expected Kbuild output configuration did not exist:

- Main: `kernel/out/.config` missing.
- RebaseExp: `kernel-kgsl/out-kgsl/.config` missing.

Inspection of the exact `.github/scripts/build-beryllium.sh` at the run's source commit showed that the cleanup invocation and `make ... beryllium_defconfig` had been accidentally stored as literal backslash-n text on the same shell-comment line:

```bash
# Clear ... before the first O= defconfig.\nbash ...\n\nmake ... beryllium_defconfig
```

Because the line begins with `#`, the cleanup and defconfig commands were commented out. This explains the missing `.config` in both lanes; it is earlier than any real KGSL compiler/API diagnostic. The #574 logs do not establish a new DSI compiler warning or a KGSL C compilation attempt.

## Fix committed

- Commit: [`3b962a7`](https://github.com/synarwars/SynThink-5.10/commit/3b962a70f38040be151c33ac148df4db23f4c723)
- File: `.github/scripts/build-beryllium.sh`
- Change: replaced the literal `\\n` sequences with actual line breaks so the safe generated-state cleanup and `make ... beryllium_defconfig` execute as commands.
- The change is narrow; no warning checks, donor checks, compiler flags, or DTB identity checks were weakened.

## Verification

- Fetched the committed file back from GitHub and confirmed the exact corrected command block.
- Inspected the commit diff: only the three-line shell block changed.
- The existing workflow's patch-validation job runs `bash -n .github/scripts/build-beryllium.sh`; that CI check has not yet run on this commit.
- The GitHub Actions run list did not show a new push-triggered build for this commit at the time of this checkpoint. The connector available in this session exposes run/job/log reads and reruns, but no workflow-dispatch action. Therefore no fresh compile result is claimed.

## Findings retained from #574 artifact

- LZ4 v1.10.0 source/API audit: passed.
- SSR/PIL source/header staging: passed; compile/link remains unproven.
- Touch static audits: NVT and FT5452/FT8719 structure checks passed. No physical gesture/wake test.
- Reserved-memory source audit: 22 fixed regions, 6 dynamic pools, zero overlaps against the five extracted ArrowOS golden FDT manifest.
- DTB profile differentiation: **failed closed**; all five generated profiles collapsed into the same normalized payload hash `67188e31eac2302472872cc2edac686a8cee955df47a81af4599ef6bf573dc35`. Identity tuples alone are not five complete hardware DTBs.
- KGSL RebaseExp: no compile attempt proven; missing output config stopped the lane before the compiler stage. Donor integrity remains a separate check.
- DSI: do not attribute a DSI warning to #574 based on this artifact; the #574 main log ends before a successful defconfig/build and contains no DTC warning text.
- AnyKernel3: packaging was skipped.

## Next gates

1. Run the corrected workflow on commit `3b962a7` and verify that both output configs are created by defconfig.
2. Inspect the first actual KGSL compiler diagnostic in the isolated RebaseExp lane, retaining pristine donor parity.
3. Re-run DTC and address any real DSI warning from the fresh build log.
4. Replace identity-only board profiles only with verified hardware deltas from the matching golden FDTs, then compare compiled FDTs.
5. Require successful kernel image, all five valid DTBs, and one AnyKernel3 ZIP content/hash validation before calling the build complete.
6. Continue SSR/PIL compile/link and driver audits; runtime tests remain separate.

## Hardware and workspace limits

No physical POCO F1 test was performed. Boot on the Linux 4.9 ROM, display, touch, GPU, suspend/resume, thermal, camera, USB, charging, and root runtime remain unverified. No local persistent kernel directory was available; only GitHub was changed.

## Follow-up run observed

- The fix commit triggered [Build #575](https://github.com/synarwars/SynThink-5.10/actions/runs/52652545570), run ID `52652545570`, head `3b962a70f38040be151c33ac148df4db23f4c723`.
- At the latest check, patch-format validation had passed and host dependency installation was still running. Defconfig, kernel compilation, KGSL experiment, DTB matrix and ZIP validation had not started. This is an in-progress run, not a pass.
