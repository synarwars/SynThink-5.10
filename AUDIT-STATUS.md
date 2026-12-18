# SynThinkV1 Beryllium — Build & Feature Audit

Last verified: 2026-12-18 (GitHub Actions run #537, commit d44024044975b7fe00cf53877d3bb973c2e0b52f)

## Build result

- [ ] Kernel build completed.
- [ ] Original KGSL variant compiled.
- [ ] RebaseEXP KGSL variant compiled with donor files unchanged.
- [ ] AnyKernel3 recovery ZIPs assembled and validated.
- [ ] Runtime boot on POCO F1 / ArrowOS-derived Linux 4.9 ROM verified.

Run #537 failed in the original KGSL compile at `drivers/gpu/msm/kgsl_iommu.c`. Errors include missing `IOMMU_FAULT_TRANSLATION`, `IOMMU_FAULT_PERMISSION`, `IOMMU_FAULT_EXTERNAL`, `IOMMU_FAULT_TRANSACTION_STALLED`, `DOMAIN_ATTR_CONTEXT_BANK`, `DOMAIN_ATTR_USE_LLC_NWA`, `DOMAIN_ATTR_USE_UPSTREAM_HINT`, `DOMAIN_ATTR_SPLIT_TABLES`, `DOMAIN_ATTR_PROCID`, `DOMAIN_ATTR_TTBR0`, `DOMAIN_ATTR_CONTEXTIDR`, and missing `qcom_scm_kgsl_set_smmu_aperture()`.

This is a Qualcomm IOMMU/SCM provider API mismatch, not a harmless warning. Do not paper over it with empty stubs or guessed enum aliases. The proper fix requires a semantic Linux 5.10 Qualcomm SMMU/IOMMU + SCM integration or a KGSL revision genuinely compatible with the target IOMMU provider.

Diagnostics: https://github.com/synarwars/SynThink-5.10/actions/runs/50207608626
Artifact: SynThink-5.10-beryllium-build-diagnostics (artifact ID 17187667079).

## Work confirmed staged / audited before the failed compile

- Beryllium Linux 5.10 source checkout and pinned Neutron Clang toolchain setup completed.
- LZ4 v1.10.0 fetch and kernel-consumer audit step completed; this does not by itself prove the entire kernel build or runtime behavior.
- Qualcomm SSR/PIL donor framework fetch completed.
- Beryllium DTB identity/profile audit and reserved-memory audit are part of the build pipeline, but downstream verification/package steps were skipped after KGSL failed.
- NVT NT36xxx driver/DTS path includes NT36672A compatible handling and a double-tap wake path gated by a verified DT wakeup opt-in.
- EDT FocalTech FT5452 and FT8719 compatible match/binding work is staged; FT8719 optional IOVCC support and separate gesture protocols are staged.
- BakaSU v4.2.0-rc3 is pinned and manual hook integration is staged in the build script. KernelSU configuration is not proof that the manager APK is bundled or that root works at runtime.
- CPU frequency, TSENS/thermal, PMIC thermal/ADC, WLED, USB DWC3 Qualcomm glue, zram, BFQ, and Android eBPF options have explicit config checks/enablement in the build script. Their successful compilation and hardware operation remain unverified until the full build and device tests pass.

## KGSL variant policy

### Main/original KGSL
Compatibility changes are allowed only in its isolated kernel working tree. The current build fails at the Qualcomm IOMMU/SCM contract and must not be packaged as a functional GPU driver until that contract is correctly implemented and compiled.

### RebaseEXP KGSL
The user-supplied `rebaseexp.zip` donor source must remain byte-for-byte unchanged. No source edits, porting, formatting, or cleanup are permitted in that lane. The current workflow has not completed this variant because the main KGSL lane failed first. If the untouched donor cannot compile against the selected Linux 5.10 IOMMU/SCM provider, report that incompatibility; do not silently modify donor files or publish a nonfunctional ZIP.

## Compatibility and feature gates still open

- Qualcomm SMMU/IOMMU domain attributes, fault reason translation, context-bank/TTBR0/context-ID access, page-table quirks, and secure monitor aperture call.
- Complete build of both KGSL variants and verification that all required GPU firmware, DT overlays, clocks, regulators, interconnect/bus votes, and modules match Beryllium hardware.
- Identify the exact installed touchscreen panel/controller revision before selecting the NVT / FT5452 / FT8719 DT profile. Generic DTS must not enable an unverified controller or wake gesture.
- Confirm DT2W/gesture suspend-resume on the actual NVT and FTS hardware; build-time symbol presence is insufficient.
- Verify camera, display/DSI, USB data role/transfer, charging, thermal throttling, CPU frequency, memory reclaim/swap/zram, and sustained GPU behavior on device.
- Verify BakaSU install/boot hooks and Magisk compatibility separately; multiple root frameworks cannot be assumed compatible merely because Kconfig options exist.
- Validate AnyKernel3 target partition detection, boot image format, DTB selection, ramdisk preservation, backup/restore, and recovery install/uninstall behavior.
- Boot and stress-test on the exact Linux 4.9-based ROM. A Linux 5.10 kernel is not guaranteed to boot on a 4.9 ROM by version number alone; vendor interface, DTB, modules, firmware, and boot image layout must match.

## Release rule

Do not label any ZIP stable, safe, or boot-tested until the exact ZIP passes archive/install-script checks and is successfully booted and exercised on the target POCO F1. Keep original KGSL and RebaseEXP packages separate, with separate checksums and source-parity evidence.

## Latest verification — run #538 (commit 715ec5a)

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/50211706097

- The original KGSL lane still fails in `kgsl_iommu.c` on missing Qualcomm IOMMU fault flags/domain attributes and the missing KGSL SCM aperture API. No ZIP is valid from this run.
- The build log also contains a DSI panel `reg_format` / `avoid_default_addr_size` warning that the current gate rejects. This must be resolved at the exact child-node bus declaration and checked against every emitted DTB; do not suppress the warning.
- The untouched RebaseEXP lane now runs independently, and its first blocker is a missing external UAPI header: `uapi/linux/msm_ion.h`. The donor files under `drivers/gpu/msm` were not modified.
- Commit `929c8365fa03419ad7271f23a5189cc2e2d60d23` adds a header-only staging step from the pinned donor framework for RebaseEXP. It copies only external include files and does not call the KGSL port script or modify the RebaseEXP driver source. A new Actions run is expected from this push; its result has not yet been verified.

## Current hard blockers
1. Original KGSL Linux 5.10 IOMMU/SCM semantic port.
2. DSI panel child address/size warning in the DT build log.
3. RebaseEXP compile after external UAPI headers are staged; any further API mismatch must remain unpatched in donor source.
4. Full AnyKernel3 ZIP creation, installer validation, checksum verification and device boot validation.
5. Device-specific confirmation of NVT/FTS panel revision, gesture suspend/resume, camera, display, USB, charging, thermal, CPU/GPU and memory behavior.

No release is marked flash-safe or boot-tested.

## Additional source-reference check

The user-provided BakaSU comparison `1bb23a222b05...8b98ae9133db` contains one commit (`8b98ae9133db451b18069e162fd888742f7d2dd3`) changing only `scripts/ksubot.py` Telegram rich-message formatting. It does not change kernel hooks, Kbuild integration, or the manager APK, so it is not a kernel feature patch. The kernel build currently pins BakaSU tag `v4.2.0-rc3` at `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`; manager APK delivery and runtime root verification remain separate and unverified.

LZ4 v1.10.0 is currently fetched/audited for kernel call-site and ABI impact only. It has **not** been backported into the kernel source. A source replacement is not safe until the kernel's in-tree LZ4 interfaces, HC paths, PREBOOT consumers, allocation sizing, and boot-time decompressor compatibility are ported and tested together.


## Continuation update — 2026-12-18 03:14 UTC

Latest workflow: [Build #539](https://github.com/synarwars/SynThink-5.10/actions/runs/50213684499), commit `929c8365fa03419ad7271f23a5189cc2e2d60d23`.

- Pinned Linux 5.10 source checkout, Neutron Clang setup, LZ4 v1.10.0 fetch/API audit, and Qualcomm SSR/PIL donor staging passed.
- Original KGSL lane failed in `drivers/gpu/msm/kgsl_iommu.c` on missing Qualcomm IOMMU fault flags/domain attributes and `qcom_scm_kgsl_set_smmu_aperture()`. This is a semantic provider integration blocker; no empty stubs or guessed enum aliases are acceptable.
- The isolated RebaseEXP KGSL lane was still compiling at checkpoint time. Its result is pending; no success or package is claimed.
- Kernel verification and AnyKernel3 assembly were skipped in #539 because the original KGSL lane failed.
- A previous #527 candidate ZIP passed ZIP integrity and embedded payload SHA-256 checks, but is not promoted: its P2 DTB selector/payload mapping predates the verified 0x3e correction.
- NVT/FT5452/FT8719 source paths remain static-only. Legacy ROM compatible/firmware mapping, exact panel identification and physical DT2W suspend/resume remain open.
- BakaSU hooks are staged, but Magisk/BakaSU runtime root compatibility is unverified. LZ4 v1.10.0 remains audit-only, not backported.
- Camera/ISP/VIDC, display panel, USB/OTG, charging/PMIC, CPU/devfreq, thermal, memory management, and physical Linux 4.9 ROM boot remain unverified.
- No recovery ZIP is currently certified safe, stable, bug-free, or boot-tested.

See [the detailed continuation checkpoint](docs/bringup/CONTINUATION_CHECKPOINT_2026-12-18_0314.md) for evidence, artifact checksum, and remaining gates.


## Continuation update — 2026-12-18, follow-up

- Build #539 is confirmed completed with failure. The main KGSL build fails on missing Qualcomm IOMMU fault reason/domain attributes and SCM aperture API; the standard verification/package stages were consequently skipped.
- The RebaseEXP lane was blocked by the missing legacy `include/uapi/linux/msm_ion.h` header in the pinned SSR/PIL donor checkout.
- CI commit `f4ff6e86981c3911b71096e9707c9f611dcedac9` now stages that UAPI header from the pinned LineageOS Beryllium kernel reference commit `88606771eef343b0a2158de455a9537fba17b2f2`, verifies its expected enum marker, and then exposes it to both isolated build lanes. This is header-only staging; it does not alter RebaseEXP KGSL source or claim ABI compatibility.
- The push is intended to trigger the next Actions build automatically. Its run/result must be checked before claiming the missing-header blocker is cleared.


## Continuation update — 2026-12-18 03:35 UTC (Build #540)

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/50216754463  
Build commit: `f4ff6e86981c3911b71096e9707c9f611dcedac9`

- Toolchain install, pinned Linux 5.10 source checkout, and LZ4 v1.10.0 API/call-site audit passed.
- Build #540 failed before the main KGSL compile gate. The staged `include/uapi/linux/msm_ion.h` resolved to a one-line relative-path placeholder (`../../../drivers/staging/android/uapi/msm_ion.h`) rather than the actual header content. The main compile also reported missing `soc/qcom/boot_stats.h`.
- Both original KGSL and the recovery ZIP stages were not completed. RebaseEXP did not produce a ZIP; no release artifact exists from #540. Diagnostics only: artifact ID `17192162635`.
- Corrective workflow commit `16ca6a55370196d792712b497b7d860511fc60cd` now fetches the real `msm_ion.h` and `boot_stats.h` directly into the Linux 5.10 working tree from pinned Beryllium reference commit `88606771eef343b0a2158de455a9537fba17b2f2`, and checks for expected C declarations plus rejects the relative-path placeholder. The next build result must verify this fix; this is not yet compile certification.
- Earlier missing Qualcomm IOMMU/SCM semantic APIs in `kgsl_iommu.c` remain an unresolved original-KGSL blocker if reached.
- RebaseEXP donor integrity remains a hard constraint: no edits to its `drivers/gpu/msm` source. Any donor API mismatch must be reported, not patched silently.
- DSI/DTB validation, AnyKernel3 assembly, panel revision identification, NVT/FT5452/FT8719 DT2W/DT2S hardware validation, Magisk/BakaSU runtime tests, and Linux 4.9 ROM boot/stress tests remain open.
- Local working directory was not available in this session; repository workflow and audit updates are committed, but no claim is made that a separate local directory was synchronized.

