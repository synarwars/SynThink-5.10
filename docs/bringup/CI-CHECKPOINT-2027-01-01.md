# CI checkpoint — 2027-01-01

## Repository and current run
- Repository: `synarwars/SynThink-5.10`, branch `main`.
- Latest completed kernel build before this checkpoint: [#579](https://github.com/synarwars/SynThink-5.10/actions/runs/53003781175), run ID `53003781175`, commit `5a73a0f86e206dcfce586a6aa4ff3ea1d863a670`: **failure**.
- New build after the workflow repair: [#580](https://github.com/synarwars/SynThink-5.10/actions/runs/53068800359), run ID `53068800359`, commit `e135d2ac7e66dde88537d5e6fbb3893df74b468d`: **queued at checkpoint time**. No compile result is claimed.

## Evidence from #579
- Actions job: `Build Linux 5.10 for beryllium`, job ID `164116256974`.
- Host dependencies, Neutron Clang, source checkout, LZ4 v1.10.0 audit, and initial SSR/PIL staging passed.
- Step 9, `Configure and compile original KGSL variant`, failed after Kconfig wrote `kernel/out/.config`. The captured `build.log` ends immediately after the defconfig invocation; it contains no explicit fatal diagnostic and no compiler invocation. Therefore the exact failing shell command after defconfig is **not yet established**.
- Step 14, isolated RebaseExp experiment, also failed. Its captured log likewise reaches defconfig and stops before any KGSL C compiler diagnostics. Do not describe this as a resolved KGSL API compile failure or as a successful compile.
- Both later DTB/output/ZIP validation steps were skipped.
- Diagnostic artifact ID `18345887013`, SHA-256 `ccd1f820daad1283641d5cc8072fab9c713b595c055011fe1249e81aff83f8f9`; inspected `build.log`, `kgsl-experimental-build.log`, and `beryllium-dtb-profile-audit.md`.
- The two logs include Kbuild's source-tree cleanliness diagnostic, followed by successful Kconfig output. This message alone does not identify the command that made the enclosing step exit non-zero. Preserve the cleanliness guard and obtain shell tracing/explicit command-boundary diagnostics before changing cleanup semantics.

## Autonomous workflow root cause and repair
- Scheduled autonomous workflow run [#56](https://github.com/synarwars/SynThink-5.10/actions/runs/53022068718) failed and its jobs endpoint returned zero jobs.
- Inspection of `.github/workflows/autonomous-completion.yml` showed it calls `.github/workflows/build-5.10.yml` as a reusable workflow.
- The called workflow did not declare `on.workflow_call`; it only declared schedule, push, and workflow_dispatch. That made the reusable-workflow call invalid.
- Fixed by adding typed optional `kernel_ref` and `neutron_clang_tag` workflow_call inputs with the same pinned defaults.
- Commit: `e135d2ac7e66dde88537d5e6fbb3893df74b468d` — `ci: expose kernel build as reusable workflow`.
- Re-fetched the file from `main` and verified `workflow_call:` is present. The push triggered kernel build #580; it was queued when checked.

## Five Beryllium DTB profiles
- The diagnostic audit groups all five generated profiles under normalized hardware payload SHA-256:
  `67188e31eac2302472872cc2edac686a8cee955df47a81af4599ef6bf573dc35`.
- The audit itself labels this `IDENTITY-ONLY PROFILES DETECTED` and explicitly is not a comparison against ROM golden FDTs.
- Five profile names/identity tuples are not evidence of five board-specific hardware ports. Obtain matching golden FDTs and document real regulator, pinctrl, clock, PMIC, SMMU and peripheral differences before generating distinct profiles.

## Subsystem status from #579
- LZ4 v1.10.0 source/API audit: passed.
- SSR/PIL source/header staging: passed; compile/link and runtime integration not reached/proven.
- NVT, FT5452 and FT8719 checks: static structural checks only. ROM legacy compatible/firmware contracts and physical wake behavior remain open.
- Generic DTS still selects Tianma; EBBG FT8719 is a build capability, not proven as the active panel.
- DT2S remains an Android display-on policy, not a kernel DT2W feature.
- Reserved-memory and touch audits are static source checks; no physical behavior is certified.
- KGSL donor must remain pristine. No successful KGSL compilation is established by #579.
- AnyKernel3 ZIP was not assembled/validated by #579.
- Thermal, CPU/GPU, camera, USB/data transfer, charging and Magisk/BakaSU/ReSukisu runtime compatibility are not certified.

## Next gates
1. Watch #580 through completion. If the reusable workflow is now invoked, verify its jobs and actual result.
2. Add command-boundary tracing and explicit failure markers around the post-defconfig portion of `.github/scripts/build-beryllium.sh` to identify the exact first non-zero command; do not guess from the truncated build log.
3. Keep donor snapshot, disposable RebaseExp port tree, and Kbuild output tree disjoint; retain all 105-file parity checks.
4. Only after configuration completes, address the first genuine compiler diagnostic in the KGSL port.
5. Resolve the DSI warning in the compiled DTS without suppressing DTC warnings.
6. Validate five profiles against matching ROM golden FDTs, not identity-only hashes.
7. Require successful kernel Image, semantic DTB checks, and one AnyKernel3 ZIP content/hash validation from the same commit.

## Security and hardware limits
- Upstream Linux 5.10.276 was announced on 2026-12-01 as the final 5.10.y release and the upstream 5.10.y branch is EOL. Any retained Android 5.10.246 baseline needs an explicit independent security-backport plan. Reference: https://lwn.net/Articles/1110636/
- No physical POCO F1 test was performed. Boot on a Linux 4.9 ROM is not claimed.
- No persistent local kernel working directory is available in this session. Only GitHub repository changes are confirmed.
