# SynThink-5.10 CI continuation — 2026-12-28

## Latest CI inspected first

- Latest kernel workflow run: [#568](https://github.com/synarwars/SynThink-5.10/actions/runs/52139810724), run ID `52139810724`, based on commit `a33d9c0`: **failure**.
- Latest scheduled autonomous-completion run: [#40](https://github.com/synarwars/SynThink-5.10/actions/runs/52156420412): **failure**; it is not a kernel build result.
- The kernel job completed host dependencies, pinned toolchain installation, Linux 5.10 checkout, LZ4 v1.10.0 audit and SSR/PIL donor staging.
- The diagnostic artifact `17987409523` was downloaded and inspected. Its `build.log` ends at the first `beryllium_defconfig` invocation. Kbuild reports that the source tree is not clean because one or more of `.config`, `include/config`, or `arch/arm64/include/generated` exists in the source root. The initial O= defconfig therefore exits nonzero. This is the actual #568 main-lane failure; the earlier DSI-warning hypothesis was not confirmed by this artifact and must not be repeated as the #568 root cause.
- The isolated RebaseExp lane reaches the same Kbuild source-cleanliness failure before KGSL compilation. No semantic KGSL API port was compiled in #568.
- The 105-file donor byte-parity check passes. This proves source preservation only, not a successful KGSL build.
- The DTB profile audit still reports all five generated DTS profiles in one normalized hardware-payload group. Five names/identity tuples are not five complete hardware-specific ports.

## Change made after inspecting #568

- Commit `c3eeac9`: added `.github/scripts/clean-kernel-generated-state.sh`.
- Commit `f0af94b`: invokes that helper immediately before the first O= `beryllium_defconfig` in `.github/scripts/build-beryllium.sh`. Because the same build script is used by the main and isolated RebaseExp lanes, both lanes receive the same cleanup.
- The helper removes only untracked Kbuild-generated source-root paths: `.config`, `include/config`, and `arch/arm64/include/generated`. It first refuses to delete any tracked path, preserves source overlays and the separate output directory, and verifies the generated paths are absent afterward.
- Local synthetic tests passed: untracked generated state is removed while tracked source remains; a tracked `.config` is refused and preserved. These tests do not replace the GitHub kernel build.
- The workflow is triggered by the script change. The fresh run associated with `f0af94b` must pass defconfig before any compiler or DTB conclusions are made. No new kernel build success is claimed yet.

## Remaining gates

1. Confirm the new Actions run passes clean defconfig in both main and RebaseExp trees.
2. Inspect actual compiler output and fix KGSL Linux 5.10 API/semantic errors; keep the RebaseExp archive and 105-file pristine hash/parity checks intact.
3. Recover and resolve any DSI/DTC warning from the actual current build log; never suppress the warning gate.
4. Replace identity-only DTB wrappers with hardware deltas sourced from the five matching ArrowOS 4.9.337 golden FDTs, then compare compiled FDT properties—not just board IDs.
5. Build all five DTB variants, validate the kernel image and produce one AnyKernel3 ZIP whose installer and payloads pass all checks.

## Component evidence

- LZ4 v1.10.0: pinned source/API audit passed; in-tree kernel LZ4 remains unchanged.
- SSR/PIL: source/header staging passed; compile/link, probe and subsystem restart runtime remain unverified.
- KGSL RebaseExp: 105-file donor parity passed; Linux 5.10 compilation remains blocked before compiler stage.
- NVT, FT5452 and FT8719: structural source checks pass; legacy ROM compatibles, firmware, IRQ/regulator behavior and actual panel/controller selection remain open.
- DT2W: opt-in paths have structural checks only; no physical suspend/resume validation. DT2S remains an Android display-on policy, not a kernel DT2W implementation.
- Display/panel: Tianma remains generic selection; EBBG driver is staged but not hardware-selected/validated.
- Memory-map source audit: 22 fixed regions and 6 dynamic pools checked against five extracted ArrowOS golden FDTs with no fixed overlap; compiled-FDT and boot validation remain separate.
- Thermal, CPU/GPU stability, camera, USB, transfer, charging and root: source/config checks do not establish runtime behavior. Magisk/BakaSU/ReSukisu still require device-side tests; keep BakaSU Manual Hook for this non-GKI target.
- Linux 4.9 ROM boot: not tested on a physical POCO F1. No boot claim.

## Workspace

Only GitHub repository files were changed. No persistent local kernel checkout is available in this session.
