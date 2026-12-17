# DTB + KGSL continuation checkpoint — 2026-12-17 15:2x UTC

Target: POCO F1 / Beryllium (SDM845), Linux 5.10 on the ArrowOS 13 userspace/vendor baseline whose shipped kernel is Linux 4.9.337.

This checkpoint intentionally prioritizes DTB and KGSL. It records source-level/CI evidence separately from hardware proof.

## Current source and CI baseline

- Repository branch: `main`.
- Latest documented successful kernel build: Build #396, framework commit `3e3c753e433c8c57e3ce6b3d7e4b728125af6f28`; Actions: https://github.com/synarwars/SynThink-5.10/actions/runs/49969166421
- Build #396 produced ARM64 `vmlinux`, `Image`, and deterministic `Image.gz`; its recorded checks include gzip round-trip, build config gates, and the ROM DTB identity checks.
- This is a successful compile/diagnostic checkpoint only. It is not a validated Android boot image, recovery ZIP, or physical-device boot.
- The source tree used by CI is a pinned Linux 5.10.3 branch, not the Linux 4.9 vendor kernel. The 4.9 ROM/vendor module ABI must not be assumed compatible with 5.10.

## DTB — active priority

### What is already in source

- ROM extraction/audit identified five ArrowOS Beryllium FDT identities: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1, and MP v2.1.
- The generator `.github/scripts/generate-beryllium-dtbs.py` emits five named board DTS profiles from the reviewed MP v2.1 base, plus the base MP profile remains a separate output.
- P0 v2 receives the three observed 4.9 SoC deltas: SPMI AHB workaround, Apps SMMU `qcom,no-asid-retention`, and GCC v2 compatible.
- P2 has two conflicting 4.9 references: ArrowOS golden uses board-id `0x44`; the separate GUA reference uses `0x3e`. Both outputs are retained distinctly; neither is silently substituted for the other.
- `.github/scripts/verify-beryllium-dtb-matrix.sh` checks six outputs (the five ArrowOS identity variants plus the separate GUA P2 identity) and checks the P0 v2-only SPMI/SMMU/GCC deltas.
- `.github/scripts/apply-beryllium-rom-memory-map.py` and `.github/scripts/audit-beryllium-rom-memory-map.py` restore/check fixed carveouts, pool types, dynamic secure/ADSP/CMA pools, splash, ramoops and ramdump framebuffer. The TZ/XBL arithmetic corrections are represented in source.
- `.github/scripts/audit-beryllium-dtb-profiles.py` explicitly detects identity-only profiles; matching board IDs alone is not considered proof of hardware equivalence.

### Remaining DTB work — do not mark complete

1. Verify in the latest successful workflow artifact that all six generated DTBs actually exist and that the six-tuple matrix verifier ran on those exact compiled FDTs (not only generated DTS text).
2. Extend semantic comparison from reserved-memory and root identity to panel, touchscreen, regulators, GPIO/IRQ, pinctrl, UFS/ICE, USB PHY, PMIC/thermal, camera and GPU/GMU nodes against the extracted ArrowOS golden FDTs.
3. Resolve the root model/compatible contract with the vendor userspace/init consumers; do not change it by guesswork.
4. Preserve panel/controller alternatives as a separate selection dimension. Never enable NVT and FTS simultaneously without verified board wiring; do not arm wake gestures on an unverified panel.
5. Physical boot selection and suspend/resume testing on the actual POCO F1 remain required.

## KGSL / Adreno 630 — active priority

### What is already audited

- The 5.10.246 donor comparison is documented in `docs/bringup/KGSL_510_246_DONOR_COMPARISON_2026-12-17.md`.
- Donor: `facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`; target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- The donor inventory found 135 KGSL source files, 75 Makefile object references, 19 A6xx-named source files and 62 internal KGSL headers. The comparison identified 22 donor-supplied external headers absent from the target.
- Critical missing interfaces include legacy KGSL UAPI, `msm_ion.h`, QTEE secure buffer, minidump, subsystem restart, MSM performance, QCOM clock, QMP mailbox and RPMh regulator levels; additional mem-buf, DMA heap, IOMMU, DCVS, hardware-fence and logging dependencies also require reconciliation.
- The build script deliberately keeps `CONFIG_QCOM_KGSL` disabled. It does not equate `DRM_MSM` with the legacy KGSL vendor ABI. This is the correct safety gate until the complete dependency graph builds.
- rebaseexp remains a useful Beryllium-specific donor, while the 5.10.246 donor is a closer API-vintage reference. Neither is a drop-in complete port.

### Remaining KGSL work — do not mark complete

1. Build a path-by-path dependency closure for the pruned Adreno 6xx core + GMU subset; exclude A3xx/A5xx/Gen7 and unrelated Oculus-only features.
2. Resolve the 22 missing external headers against the exact target 5.10 tree and the pinned Beryllium 4.9 source. Port interfaces, not arbitrary whole files; preserve 5.10 APIs and licensing.
3. Reconcile the legacy ION ABI and DMA-BUF ownership/lifetime before attempting compile. Do not replace it with DMA-BUF heap APIs unless the target userspace contract is proven equivalent.
4. Port SMMU/IOMMU, GMU SSR/PIL, firmware loading, clocks/regulators/interconnect/LLCC/devfreq, power-collapse and DT bindings as one dependency graph.
5. Add compile/config gates for the complete pruned stack, then ABI checks against the ROM vendor KGSL userspace. Keep KGSL disabled until all gates pass.
6. Only after CI builds and static ABI/DT checks pass, run GPU initialization, rendering, suspend/resume, thermal and recovery tests on hardware.

## Release gate

No flashable recovery ZIP is authorized by this checkpoint. The boot-image header/ramdisk/cmdline/DTB selection, vendor modules and AVB/slot behavior must be integrated and validated before packaging. A successful compile cannot prove boot safety.

## Working-directory synchronization

GitHub is the authoritative project source for this session. No writable local checkout or mounted project directory is exposed to the current tools, so this checkpoint is committed to the repository; no local-directory synchronization is claimed.


## Follow-up evidence reconciliation — 2026-12-17

- Verified GitHub Actions run `49969166421` (head `3e3c753e433c8c57e3ce6b3d7e4b728125af6f28`) completed successfully. Its job compiled kernel core, modules and the base Beryllium DTB, then passed the six-output DTB identity/P0-delta gate. Artifact `17077118946` is diagnostic output, not a flashable release. This run predates the latest SSR/PIL and KGSL edits.
- Verified donor comparison workflow `49960665189` completed successfully and produced artifact `17073812013`; this is inventory/API evidence only, not a KGSL build.
- Build #424's first SSR/PIL compile attempt failed at `secure_buffer.o` because the donor requires SCM APIs absent from target 5.10.3. Commit `4094bf5b8cef89a274a97ace2c7d7f2744ef2774` removed that object from the initial compile gate and retained three independently compiled SSR/PIL modules. **That adjustment has not yet been confirmed by a subsequent CI build in the evidence currently available.**
- The six-tuple DTB verifier currently checks board-id/MSM-id and isolates P0-v2-only SPMI/SMMU/GCC flags. It does not compare all hardware nodes or certify the panel/PMIC/GPU configuration.
- The latest two documentation commits do not have a push-triggered workflow run associated with their SHAs. Do not report them as kernel builds.

### Immediate next action

Run the Beryllium build workflow against the current `main` head after the SSR/PIL compile-gate change. Review the new build log and artifact, then proceed with the KGSL dependency closure only if all three SSR/PIL modules and the six DTB identity checks pass. Do not enable KGSL or package a recovery ZIP on the strength of the earlier #396 run.


## DTB artifact-integrity correction — commit 7553e1f

- Fixed `.github/scripts/build-beryllium.sh` SHA256 manifest: the GUA P2 v2.1 DTB was copied into `dist/` but omitted from the checksum command. It is now included, and the success message correctly states that six DTBs are verified.
- This is a build-script correctness fix only. The updated script has not yet been executed by CI; the next Beryllium build must verify the new checksum manifest and six DTB artifacts.

## Latest CI failure and KGSL patch correction — 2026-12-17

- Build run #430 (commit `c7fc3285f9d635c70813712f51a8e4e6dace5936`, Actions run `50088706863`) completed with failure in the kernel build step. The host/toolchain setup, LZ4 v1.10.0 audit, SSR/PIL donor checkout, and rebaseexp KGSL source staging all completed.
- The immediate failure is in `.github/patches/0001-kgsl-sdm845-gpucc-genpd.patch`: `patch` rejected the GMU hunk and then reported a malformed hunk at the `return ret;` context. Kernel compilation had not started; this run provides no KGSL compile result and no DTB binary verification.
- Commit `a931d58124cd80b283256ffc61e5471f01c1fb5a` recalculates unified-diff hunk line counts in that patch. This repairs patch syntax only; exact donor-context applicability and subsequent compilation remain unverified until a new CI run.
- The run also generated a profile-differentiation report showing that the base MP v2.1 and all five generated board profiles normalize to the same hardware payload after removing board/MSM IDs and the known P0 delta. This confirms they are identity-only profiles, not semantically ported board revisions. Do not treat the five identity labels as hardware-specific DTB support.
- Reserved-memory source audit passed (22 fixed regions, six dynamic pools, zero fixed carveout overlaps), but explicitly leaves root compatible, four DSI panel alternatives, and NVT/FTS controller alternatives unresolved.
- Next DTB work must compare the compiled FDT nodes against the five ArrowOS 4.9 golden FDTs for regulators, GPIO/IRQ, pinctrl, UFS/ICE, USB PHY, PMIC/thermal, camera, display and GPU/GMU. Preserve the separate P2 GUA identity.
- KGSL remains experimental: its separate GUA test DTB contract is not a runtime proof. Secure-buffer/SCM integration, firmware presence, GPU initialization, rendering, suspend/resume and thermal behavior remain unvalidated. Do not select the KGSL DTB as a normal boot profile yet.

## KGSL audit correction — 2026-12-17

- Commit `ff3e29ef9678a72dd606063b397b36a8dea84675` fixes the KGSL build-closure report's config parser: its raw-string regex was double-escaped and could report `CONFIG_QCOM_KGSL` as unset even when configured. It now recognizes the actual `CONFIG_QCOM_KGSL=y/m` state.
- This is an audit correctness fix only. It does not enable KGSL, prove dependency closure, or certify GPU runtime.
- CI run #431 (`50089584435`) is still progressing. Patch-format validation, toolchain installation, source checkout, and the LZ4 v1.10.0 audit have passed so far; kernel compile and DTB verification have not yet run in the latest observed status.
