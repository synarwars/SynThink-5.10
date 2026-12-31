# CI checkpoint — 2026-12-31

## Repository state checked

- Repository: `synarwars/SynThink-5.10`
- Default branch: `main`
- Current main head at inspection: `2c8c388c98d8a4ad1cfa883af0637fb3bc2d9fc1`
- The previously recorded fix `3b962a7` is present in the history; main currently includes follow-up documentation commit `2c8c388`.

## Latest kernel build

- Workflow: Build SynThink Kernel 5.10 - POCO F1
- Run: [#577](https://github.com/synarwars/SynThink-5.10/actions/runs/52796558170)
- Run ID: `52796558170`
- Head: `2c8c388c98d8a4ad1cfa883af0637fb3bc2d9fc1`
- Job: `Build Linux 5.10 for beryllium`, job ID `163423057058`
- Conclusion: **failure**.

The workflow's separate patch validation #254 passed for commit `3b962a7`; that validates patch/script syntax only, not a kernel build.

## Findings from the actual #577 job log

1. Host dependencies, pinned Neutron Clang, Linux source checkout, LZ4 v1.10.0 audit, and SSR/PIL staging completed successfully.
2. The main kernel build advanced far enough to generate its output and run post-build audits. The step then failed its explicit DSI warning gate:
   - `Warning (reg_format)` on `/soc@0/mdss@ae00000/dsi@ae94000/panel@0:reg`
   - `Warning (avoid_default_addr_size)` on the same panel node.
   The workflow correctly stopped instead of suppressing these warnings. Packaging and later verification steps were skipped.
3. The main build's DTB profile audit reported **IDENTITY-ONLY PROFILES DETECTED**. All five generated DTS profiles collapsed into normalized payload hash:
   `67188e31eac2302472872cc2edac686a8cee955df47a81af4599ef6bf573dc35`.
   The audit explicitly says this is not a comparison against ROM golden FDTs. Five names/identity tuples are not proof of five board-specific hardware descriptions.
4. The isolated RebaseExp lane did reach its own `beryllium_defconfig` invocation and emitted a Kbuild source-tree cleanliness diagnostic referring to stale source-tree state (`.config`, `include/config`, or `arch/arm64/include/generated`). The log subsequently shows Kconfig writing an output `.config`, but the lane still exited non-zero. Do not describe this as a KGSL C compiler/API failure: the captured tail contains no KGSL C compiler diagnostics proving the driver compiled.
5. The RebaseExp donor-integrity failure path remains fail-closed. The original donor must remain immutable; diagnose source/output directory layout and cleanup boundaries before changing parity checks.
6. Touch audit results in this run are static only. The log explicitly records that legacy ROM compatibles `novatek,NVT-ts` and `focaltech,focal` are not yet proven against the current driver/firmware contracts. Tianma remains selected in the generic DTS; EBBG FT8719 is a compiled capability, not the active panel. DT2S remains an Android display-on policy rather than a kernel DT2W feature.
7. The ROM-memory audit and static FTS/NVT structural checks are not physical validation. No suspend-current, wake reliability, panel, GPU, camera, USB, charging, thermal or root runtime test was performed.

## Autonomous-completion workflow

The latest scheduled `autonomous-completion.yml` run is [run 53](https://github.com/synarwars/SynThink-5.10/actions/runs/52877996937), run ID `52877996937`, on the same main head. It concluded **failure** and its Actions jobs endpoint returned zero jobs. It is not a kernel build and provides no evidence of kernel/ZIP success. Earlier scheduled autonomous-completion runs on this head also failed.

## Required next actions

1. Inspect the exact generated/compiled panel DTS include chain and fix the DSI child/parent address-cell contract at the source that emits the warning. Re-run DTC and preserve the warning gate.
2. For RebaseExp, inspect `.github/scripts/prepare-rebaseexp-kgsl-port.sh`, the cleanup helper, and the actual `KERNEL_DIR`/ `OUT_DIR` paths. Ensure the pristine donor snapshot, disposable port tree, and Kbuild output directory are disjoint. Do not delete tracked sources or disable Kbuild cleanliness checks.
3. After both configuration stages work, capture the first actual KGSL compiler diagnostic and port one API incompatibility at a time with compile checks.
4. Obtain/verify the five matching golden ROM FDTs and map actual board-revision deltas before changing the generated profiles. Keep unknown revisions explicitly unsupported rather than fabricating differences.
5. Require a successful kernel image, all five semantically validated DTBs, and one AnyKernel3 ZIP with content/hash validation from the same commit before claiming build completion.

## Other subsystem status

- LZ4 v1.10.0 audit: passed in #577.
- SSR/PIL staging: passed; compile/link and runtime integration remain unproven.
- NVT, FT5452 and FT8719: structural audits passed; ROM legacy binding, firmware and physical behavior remain unverified.
- Memory, thermal, CPU/GPU, camera, USB, data transfer and charging: no complete runtime validation established.
- Magisk and BakaSU/ReSukisu: source/configuration checks do not establish root runtime compatibility.
- AnyKernel3: not built/validated by #577 because the workflow stopped at the DSI gate.
- Linux 5.10.276 was declared the final upstream 5.10.y release and the branch EOL on 2026-12-01; any continued 5.10.246-based Android work needs an explicit security backport/maintenance plan.

## Hardware/workspace limits

No physical POCO F1 test was performed. Boot on the Linux 4.9 ROM is not claimed. A persistent local kernel workspace is not available in this session; only the GitHub repository state was inspected/updated.
