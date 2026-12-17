# SynThinkV1 Linux 5.10 — Development and Validation Status

Target: POCO F1 (beryllium, SDM845 / Adreno 630), ArrowOS 13 userspace/vendor baseline with Linux 4.9.337.

Kernel target: Linux 5.10.246 source pinned at `8675b51ec28a3feafed4e230dd9f62f11b3d8903`; product/local version `SynThinkV1`. The goal is cross-version device compatibility, not replacing the ROM/vendor 4.9 kernel ABI wholesale. Vendor modules and firmware interfaces must be validated against the actual ArrowOS build.

## Current CI facts

- Build run #494 / commit `9f7da1d2c8a1096e1013898542b2c749fd647384`: failed during KGSL compile with `arch_setup_dma_ops` undeclared and a malformed multiline `trace_printk` string.
- KGSL port script correction is committed at `1ca5bca9ac90c0a9df427481e4dc5ac3ad66f99e`: preserve donor `set_dma_ops(device->dev, NULL)` semantics via Linux 5.10 `linux/dma-map-ops.h`, and convert marker strings without injecting literal newlines.
- Build run #497 / commit `1ca5bca9ac90c0a9df427481e4dc5ac3ad66f99e`: host dependencies, toolchain, source fetch, LZ4 audit, SSR/PIL staging, donor integrity and KGSL source port script all passed. The job then stopped at a stale workflow assertion that still expected `arch_setup_dma_ops`; it exited before the compiler was invoked. Therefore run #497 does not establish whether KGSL compiles.
- Workflow assertion corrected in commit `434070a92428fb7d11831b27d5f7aa4be10387a4` to require the donor-compatible `set_dma_ops` call and reject only the obsolete mmap/marker APIs.
- Build run #498 / commit `434070a92428fb7d11831b27d5f7aa4` passed host dependencies, pinned toolchain/source, LZ4 audit, SSR/PIL fetch and donor archive integrity. The RebaseExp KGSL compilation then failed in `kgsl_bus.c`: `event_mutex_lock/unlock` are absent from the target devfreq API, `struct devfreq` no longer exposes donor `min_freq/max_freq` fields, and `of_fdt_get_ddrtype()` is undeclared at that translation unit. These are semantic API-port blockers; no ZIP was produced.
- Diagnostic commit `ce30b17d39a2be37605a83e3e5320f7bb552df4b` adds the staged `kgsl_bus.c` and related API references to CI logs before compilation, so the next iteration can port against the actual donor implementation instead of guessing. No successful KGSL build or recovery ZIP is claimed.
- Earlier steps in run #494 passed: toolchain install, pinned Linux 5.10 source checkout, LZ4 v1.10.0 source audit/fetch, pinned Qualcomm SSR/PIL donor fetch, and RebaseExp archive integrity/staging.


- Build run #499 / commit `ce30b17d39a2be37605a83e3e5320f7bb552df4b` confirmed the five compile errors in the staged donor `kgsl_bus.c`. The source shows the DDR vote depended on removed downstream event-mutex and devfreq min/max fields.
- Port commit `2b30cc616da3c741b1a3a013647e7c44bb6a5312` replaces those removed fields with Linux 5.10's initialized PM-QoS min/max request API. The max vote is derived from the actual OPP table rather than converting `ULONG_MAX` to kHz, and PM-QoS notifiers own devfreq locking/update. The DDR FDT declaration is now included by `kgsl_bus.c`. This source-level port awaits the next compiler run; it is not yet a successful KGSL build.

## Work completed / staged (not equivalent to device validation)

- Beryllium-specific DTB profile generation and identity-based recovery selection are present in the build framework. Six candidate DTBs are packaged by the workflow design; the installer is expected to select exactly one from detected board identity.
- Reserved-memory/XBL adjustments, PMI8998 WLED node integration, and Beryllium display/touch panel descriptions are staged in scripts and DT overlays. Exact hardware identity and panel wiring still need handset confirmation.
- NT36672A/NVT, EDT FT5452 and FT8719 driver matching, optional IOVCC power sequencing, and separate vendor gesture paths have compile-time/script audits. DT2W/DT2S must remain opt-in for the matching panel and be verified on-device; generic DTS must not enable an unverified controller.
- BakaSU v4.2.0-rc3 manual-hook integration is staged in the build script. Magisk compatibility is not guaranteed by merely compiling the kernel; init/boot image, SELinux, module and root-manager tests remain.
- LZ4 v1.10.0 is fetched at a pinned upstream commit and audited against Linux 5.10 call sites in CI. This is not yet evidence of a fully validated runtime compression/decompression path on device.

## Blocking work

1. Get the RebaseExp KGSL port compiling without dummy stubs; review mmap lock pairing, DMA-ops lifecycle, DDR FDT accessor semantics, and marker conversion. Then run KGSL build-closure, header-dependency, and DTB overlay audits.
2. Validate KGSL/Adreno 630 runtime integration with the Beryllium GPU power, GMU, RPMh/OPP, interconnect, SMMU/IOMMU, clocks, regulators, firmware and devfreq dependencies. Never claim functional GPU acceleration from `CONFIG_QCOM_KGSL=y` alone.
3. Validate all DTB profiles against authoritative Beryllium board/revision IDs and vendor DTBs, including memory reservations, display/WLED, touch, camera and peripheral nodes.
4. Close remaining platform integration for display/DSI, NVT/FTS touch and gestures, camera/ISP/VIDC, USB gadget/MTP/host, charging/battery/PMIC, thermal sensors/cooling, CPU cpufreq/idle, memory reclaim/zram/LZ4, suspend/resume and storage.
5. Audit module closure and ensure required vendor-facing modules are built-in or included in the one boot ZIP with correct dependencies and load ordering. Verify root hooks for BakaSU and Magisk-compatible boot behavior.
6. Produce exactly one `SynThinkV1-beryllium-AnyKernel3.zip`; verify archive integrity, installer syntax, target block resolution, backup/restore safety, board-ID selection, Image.gz and DTB payloads. Include SHA-256.
7. Only after CI and static checks pass, perform recovery flash and handset tests: first boot, display/backlight, touch, GPU rendering, camera, USB data/charging, thermal/load, memory pressure, suspend/resume, reboot and root. A CI ZIP is a test candidate, not a guarantee of boot.

## Safety / release rule

Do not publish or label an artifact flash-ready while the KGSL-enabled build or ZIP validation is failing. Do not overwrite vendor firmware or vendor partitions as part of the kernel installer. Preserve a known-good boot image and recovery backup before device testing. Physical boot and runtime validation must be recorded separately from compile/ZIP validation.

- Build run #499 / commit `ce30b17d39a2be37605a83e3e5320f7bb552df4b` reached the compiler and reproduced the same five `kgsl_bus.c` errors. The CI source dump confirms the donor's exact `set_ddr_qos()` sequence: it takes a downstream devfreq event lock, then `dev->lock`, writes both `min_freq` and `max_freq`, calls `update_devfreq()`, and releases both locks. This matters because replacing the two absent fields with a guessed API or dropping the event lock without checking target locking semantics could silently change DDR bandwidth voting. The donor also calls `of_fdt_get_ddrtype()` from `kgsl_bus.c`; the existing backport declaration is in `linux/of_fdt.h`, but that file is not included by this translation unit. Run #499 therefore remains failed and produced no ZIP.
- Next KGSL port work is deliberately split: (a) include the actual DDR accessor declaration at the bus call site, (b) map the donor event-lock contract onto the exact pinned Linux 5.10 devfreq locking implementation, and (c) replace direct min/max writes only with an API that preserves the powersave-governor DDR QoS behavior. The correct implementation must be verified against the pinned kernel's `include/linux/devfreq.h` and `drivers/devfreq/devfreq.c`; no compatibility stub or guessed field alias is acceptable.

- Pinned-source API inspection (source commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`) now confirms the intended Linux 5.10 interface: `struct devfreq` owns `user_min_freq_req` and `user_max_freq_req`, not the donor's direct `min_freq/max_freq` members. The core registers both PM-QoS requests and its QoS notifier callbacks acquire `devfreq->lock` before calling `update_devfreq()`. Therefore a correct port must update the existing PM-QoS requests in kHz and must not hold `devfreq->lock` while updating them (that would re-enter the notifier and deadlock). The donor's downstream `event_mutex` has no one-to-one public replacement; the target's PM-QoS notifier + devfreq mutex is the serialization mechanism for this path. Exact handling of the donor's `DEVFREQ_MAX_FREQ` sentinel and paired min/max update ordering is still being verified before code changes.

- Build run #499 / commit `ce30b17d39a2be37605a83e3e5320f7bb552df4b` completed with the same five KGSL bus API compile errors. The diagnostic log exposed the donor's full `set_ddr_qos()` sequence and confirmed the legacy event mutex plus direct devfreq bound writes.
- KGSL port commit `2b30cc616da3c741b1a3a013647e7c44bb6a5312` adds a Linux 5.10 PM-QoS request-based DDR vote port, derives the maximum request from the devfreq OPP table, and adds the missing DDR FDT header include. This is a source-level compatibility attempt pending an actual compiler result; the current devfreq request-field and unit semantics still require CI confirmation.
- Build run #500 / commit `2b30cc616da3c741b1a3a013647e7c44bb6a5312` was cancelled during host dependency setup while the separate backport-validation workflow was running. No compiler result or ZIP was produced. The build workflow concurrency key previously shared a group across workflows; commit `78732f1264fef070e7e21ee2d0774a042bbbb0ec` now includes the workflow name so patch validation cannot cancel a kernel build. A fresh build was triggered by that CI fix.


## 2026-12-17 — MP v2.1 KGSL DTB selection correction

- The recovery installer selects `sdm845-xiaomi-beryllium.dtb` for MP v2.1 (board ID 0x45 / decimal 69). The generated revision-specific DTS files already received the KGSL GPU/GMU/IOMMU overlay, but the MP default DTS did not. This left the installer's MP selection inconsistent with the KGSL-enabled kernel and with the build script's KGSL-DTB audit.
- Commit `e64d6524b058a60291cd2e8ae285a4caadc0984e` updates `.github/scripts/generate-beryllium-dtbs.py` to add the same overlay to the MP default DTS, preserve an unmodified template for derived profiles, and reject a partial/modified pre-existing overlay. Generation is repeatable without duplicating the overlay.
- Build run #505 (`50162290271`) was queued against this correction. The build and patch-validation jobs have not yet established DTB compilation, KGSL compilation, ZIP validity, or physical boot.
- This closes the MP default-DTB overlay omission only. Board-specific electrical/pinctrl/panel deltas, KGSL firmware and runtime, and ROM 4.9 cross-version boot compatibility remain unverified.

## 2026-12-17 — KGSL compile blocker: legacy timespec

- Build #505 (`50162290271`) passed host dependency installation, Neutron Clang installation, pinned Linux 5.10.3 checkout, LZ4 v1.10.0 audit, SSR/PIL donor fetch, KGSL donor staging, and static source preparation. It failed while compiling `drivers/gpu/msm/kgsl_gmu_core.c` because `adreno_ringbuffer.h` embeds `struct timespec utime`, which is incomplete in Linux 5.10.
- The field is the wall-clock timestamp populated by `ktime_get_real_ts64()`. The compatibility port now changes the member to `struct timespec64` and includes `<linux/time64.h>` in the imported `adreno_ringbuffer.h`; this preserves the intended seconds/nanoseconds wall-clock representation rather than introducing a dummy legacy type.
- Fix commits: `a3ac2ccada2185d570b74f60bdd6142bc2919c55` and `b277d695abab7b257f9eba4f48cdc4d37ca3e84e` (the latter corrects the generated include insertion to contain real newlines).
- Build #511 (`50163892547`) was automatically triggered by the script change and is pending at the time of this checkpoint. It must compile the KGSL object and proceed through the rest of the driver, DTB generation, packaging, and ZIP validation before the build can be called successful.
- No recovery ZIP was produced by #505. Even after a green build, physical Beryllium boot and Linux 4.9 ROM compatibility remain separate hardware-validation gates.

## 2026-12-17 — latest verified continuation (Build #521)

- Repository HEAD at the audit checkpoint: `8c719c2049d846d56c8d33753dedd016da3d11a2`. Build run #521 (`50177096482`, framework commit `8ce938ebd52c3c5ccf7bb1323417e36b6a0270b8)) failed during experimental RebaseExp KGSL compilation. The timekeeping include-order correction from #520 progressed past that issue; compilation now reaches `kgsl_iommu.c` and fails on downstream Qualcomm IOMMU extensions absent from the pinned Linux 5.10.3 target: `IOMMU_FAULT_TRANSLATION`, `IOMMU_FAULT_PERMISSION`, `IOMMU_FAULT_EXTERNAL`, `IOMMU_FAULT_TRANSACTION_STALLED`, vendor `DOMAIN_ATTR_*` values (context bank, LLC NWA, upstream hint, split tables, process ID, TTBR0, CONTEXTIDR), and `qcom_scm_kgsl_set_smmu_aperture()`.
- These are semantic IOMMU/secure-monitor ABI dependencies, not missing declarations that may safely be papered over. Preserve the full donor KGSL source; do not add dummy enum values or no-op SCM stubs. Port matching Qualcomm IOMMU and SCM behavior against the exact target implementation, or keep KGSL experimental until the real implementation is complete.
- Run #521 passed host dependency/toolchain setup, pinned Linux source checkout, LZ4 v1.10.0 source/API audit, SSR/PIL donor fetch, 105-file RebaseExp donor staging, Beryllium memory-map audit and touch-wake structural audit. Patch validation #243 passed. Kernel compilation failed; ZIP validation was skipped; no recovery ZIP was produced.
- The #521 DTB audit still reports identity-only normalized profiles: all six generated board wrappers share the same normalized hardware payload after identity and known P0 deltas are excluded. The ROM memory audit also reports a root-compatible mismatch (`xiaomi,beryllium` versus the ROM golden chain `qcom,sdm845-mtp / qcom,sdm845 / qcom,mtp`). Resolve these against authoritative ROM/vendor DTBs; do not infer board-revision wiring.
- Touch source audit passes structural separation for NVT, FT5452 and FT8719 gesture paths, but the ROM legacy compatibles (`novatek,NVT-ts`, `focaltech,focal`) are not yet proven to bind to current drivers. Generic DTS intentionally leaves wake disabled. DT2S is an Android display-on policy and is not implemented by the kernel DT2W paths.
- BakaSU v4.2.0-rc3 source and manual-hook call-site checks pass in build staging. This does not establish Magisk/BakaSU/ReSukiSU runtime compatibility, boot-image integration, SELinux policy, or root-manager installation.
- Still open: Qualcomm KGSL IOMMU/SCM port and dependency closure; meaningful per-board DTB deltas and root compatible correction; panel/controller binding and firmware confirmation; display/DSI, camera/ISP/VIDC, USB/MTP/host, charging/PMIC, thermal, CPU/GPU runtime, memory pressure/zram, suspend/resume, root-manager runtime; final Image.gz/AnyKernel3 ZIP and checksum; physical boot/testing on the Linux 4.9.337 ROM.
- The local persistent working directory is not available in this session. GitHub is the only workspace confirmed updated.


## 2026-12-17 — Build #522 follow-up

- Autonomous pipeline run #522 (`50182169510`, workflow framework commit `dbf8245431f5f58fff4ff7380636e41c79d28add`) completed with failure in the single KGSL-enabled build/package step. Diagnostic artifact `17176276491` was downloaded and inspected; it contains no Image.gz or recovery ZIP.
- The failure is unchanged in scope from #521 and is now confirmed from the #522 compiler log: `drivers/gpu/msm/kgsl_iommu.c` requires Qualcomm-specific IOMMU fault flags (`IOMMU_FAULT_TRANSLATION`, `IOMMU_FAULT_PERMISSION`, `IOMMU_FAULT_EXTERNAL`, `IOMMU_FAULT_TRANSACTION_STALLED`), domain attributes (`DOMAIN_ATTR_CONTEXT_BANK`, `DOMAIN_ATTR_USE_LLC_NWA`, `DOMAIN_ATTR_USE_UPSTREAM_HINT`, `DOMAIN_ATTR_SPLIT_TABLES`, `DOMAIN_ATTR_PROCID`, `DOMAIN_ATTR_TTBR0`, `DOMAIN_ATTR_CONTEXTIDR`) and the SCM service `qcom_scm_kgsl_set_smmu_aperture()`). The pinned target `include/linux/iommu.h` exposes only generic read/write fault flags and generic domain attributes; its `include/linux/qcom_scm.h` does not expose the KGSL aperture service. This confirms the blocker is a missing Qualcomm platform contract, not a local KGSL-only include typo.
- Do not silence these diagnostics with enum aliases alone: domain attribute behavior must be implemented in the SMMU provider and SCM service must call the correct secure monitor ABI. Qualcomm downstream reference sources demonstrate the required semantics: `include/linux/iommu.h` and `drivers/iommu/arm-smmu.c` in Android's Qualcomm kernel tree, and KGSL's aperture caller in the Qualcomm graphics tree (links recorded in `docs/KGSL_IOMMU_PORT_PLAN.md`).
- Run #522 did not produce a kernel image or AnyKernel3 ZIP. Do not flash or claim boot readiness. Existing autonomous workflow remains active; next work is a real SMMU/SCM backport with API and compile tests, not a rerun of the same unmodified KGSL source.


## 2026-12-17 — Build #522 and Qualcomm reference review

- Build #522 (run `50182169510`, commit `dbf8245431f5f58fff4ff7380636e41c79d28add`) completed host dependencies, Neutron Clang, pinned Linux 5.10 source, LZ4 v1.10.0 audit, SSR/PIL fetch and 105-file RebaseExp staging. It failed in `drivers/gpu/msm/kgsl_iommu.c` at the first Qualcomm IOMMU compile boundary. The compiler reports missing legacy fault bits (`IOMMU_FAULT_TRANSLATION/PERMISSION/EXTERNAL/TRANSACTION_STALLED`), vendor domain attributes (`DOMAIN_ATTR_CONTEXT_BANK`, `USE_LLC_NWA`, `USE_UPSTREAM_HINT`, `SPLIT_TABLES`, `PROCID`, `TTBR0`, `CONTEXTIDR`) and `qcom_scm_kgsl_set_smmu_aperture()`. ZIP validation was skipped; no ZIP exists.
- Reference review is pinned to `LineageOS/android_kernel_xiaomi_sdm845@b6fde6a2f450b5bac9a3db05b3cae3aa835be608` (branch `lineage-22.2`). Its Qualcomm 4.9-derived IOMMU API defines the fault flags and vendor attributes, and its `drivers/iommu/arm-smmu.c` implements context-bank, TTBR0, CONTEXTIDR and process-ID access against the SMMU domain/context-bank state. Its KGSL aperture programming uses a real SCM service call (MP service, command 0x1B) with context-bank and aperture arguments. This is a behavior reference, not a drop-in file replacement for Linux 5.10.
- The pinned 5.10 target is a materially different SMMU implementation: `drivers/iommu/arm/arm-smmu/arm-smmu.c` exposes only generic unmanaged nesting and DMA flush-queue attributes; its `struct arm_smmu_domain` does not carry the Qualcomm attribute bitmap or all donor state. Therefore the remaining work is a provider-side Qualcomm SMMU/IO-pgtable/SCM port, not merely adding enum names to the KGSL source. Adding identifiers or no-op SCM stubs would compile around the errors while leaving GPU page-table/context-bank behavior invalid.
- Build #522 did not reach Image.gz/DTB packaging or ZIP validation. Existing reference and build workflow changes remain committed. The scheduled workflow runs the build pipeline; it does not autonomously rewrite kernel source or certify device boot.


## 2026-12-18 — autonomous continuation and current release gate

- Repository continuation commits after the #522 audit: `d91e695`, `26c4f07`, `9d28a40`, and `0db80ca`. They document the Qualcomm IOMMU/SCM port plan, pin the Beryllium-specific Linux 4.9 behavior reference, and clarify the scheduled CI scope. They do not contain a completed SMMU/SCM implementation.
- Latest Actions run visible at this checkpoint remains #522 (`50182169510`, failed). No later successful kernel build, Image.gz, or recovery ZIP is verified. The Qualcomm IOMMU fault flags/domain attributes and SCM aperture service remain the first compiler blocker.
- The standalone `.github/workflows/autonomous-completion.yml` runner has been strengthened to run every six hours, avoid cancelling an in-progress continuation run, and remain manually dispatchable. It calls the one KGSL-enabled build workflow, which performs pinned source/toolchain, LZ4 v1.10.0, SSR/PIL, RebaseExp KGSL, DTB, memory-map, touch, build, and AnyKernel3 validation steps.
- Important automation boundary: GitHub Actions can repeat the build and audits, preserve diagnostics, and fail closed. It does not safely invent or implement the missing Qualcomm SMMU/SCM behavior on its own. Source-port changes still require a reviewed implementation against the pinned 5.10 provider and Qualcomm secure-monitor ABI.
- Local checkout synchronization was attempted again in this session but GitHub DNS resolution failed in the local container. The GitHub repository is updated; the local audit snapshot is the only local directory available and is not a full source checkout.
- Release remains blocked: no flashable ZIP exists. Keep the installer disabled for release until KGSL compiles/links, DTB and module closure audits pass, archive checks pass, and physical boot/runtime tests on the intended Linux 4.9.337 ROM are recorded.


## 2026-12-18 — continuation checkpoint (latest Actions recheck)

- Re-queried the repository Actions run list. Latest kernel build remains #522 (`50182169510`, failed); #521 and #520 also failed. Latest Beryllium patch-validation run visible is #243 (success), which validates patch/static checks only and is not a kernel build.
- No run from the six-hour autonomous workflow is visible yet, and no newer successful Image.gz, DTB package, AnyKernel3 ZIP, or checksum is present. The action schedule is committed; scheduling is not evidence that a run has executed.
- Reviewed the build workflow: it compiles one KGSL-enabled kernel with `KGSL_EXPERIMENTAL=1`, requires `CONFIG_QCOM_KGSL=y`, verifies SSR/PIL built-in closure, generates `Image.gz`, packages Beryllium DTBs, and performs ZIP integrity/installer assertions. It does not silently fall back to a GPU-disabled image.
- First compiler blocker remains Qualcomm IOMMU/SMMU and SCM API integration in `drivers/gpu/msm/kgsl_iommu.c`. The provider-side fault-reason flags, domain attributes, KGSL aperture SCM service, io-pgtable behavior and build dependencies must be implemented against the pinned target.
- LZ4 is pinned to upstream v1.10.0 commit `ebb370ca83af193212df4dcbadcc5d87bc0de2f0` and audited against kernel consumers; runtime compression/decompression remains untested on device.
- BakaSU manual-hook source/config checks are staged. Magisk/BakaSU/ReSukiSU boot-image and runtime behavior, SELinux, module loading and manager operations remain unverified.
- NVT, FT5452 and FT8719 source/gesture paths exist, but actual ROM controller compatibles, panel pairing, IRQ/reset GPIO, regulators and firmware are not proven. DT2W is a kernel/controller wake gesture; DT2S is Android display policy and cannot be certified as a kernel feature alone.
- Local workspace available is an audit snapshot, not a complete source checkout. Full clone remains blocked by local GitHub DNS resolution. GitHub is the authoritative updated source/documentation location.
- Release gate unchanged: no recovery ZIP is verified. Next engineering step is the coordinated Qualcomm SMMU/SCM/io-pgtable implementation, then full build, ZIP audit and physical Beryllium testing on the intended Linux 4.9.337 ROM.


## 2026-12-18 — Qualcomm Linux 5.10 SMMU donor identified

- Identified a closer Linux 5.10 downstream reference at `facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`. This is a better porting base than transplanting the 4.9 LineageOS SDM845 SMMU wholesale.
- Compared six exact files against the pinned SynThink target. Donor/target byte sizes: ARM-SMMU core 119,607/65,491; Qualcomm SMMU glue 70,366/7,312; Qualcomm ARM-LPAE io-pgtable 47,076/194; QCOM SCM implementation 76,543/33,014; IOMMU header 35,080/33,691; SCM header 20,826/6,408.
- The 5.10 donor has the actual missing fault-reason reporting, context-bank/TTBR0/CONTEXTIDR/PROCID handling, LLC-NWA/upstream-hint page-table behavior, Qualcomm-specific SMMU implementation, and SCM aperture service. The SCM service uses the MP service command `QCOM_SCM_MP_CP_SMMU_APERTURE_ID`, SIP owner, context-bank aperture register encoding and the four-argument call contract.
- Added `tools/kgsl-510-donor/audit-qualcomm-smmu.py` and expanded the donor-audit workflow sparse checkout to include `drivers/iommu` and `drivers/firmware`. The workflow now compares the full Qualcomm provider/SCM surface and uploads a machine-readable missing-symbol list plus report. This is an audit step, not an automatic code transplant.
- Audit workflow run #5 (`50185488625`) was triggered by the new script and was in progress at the last status check. Its result must be checked before treating the audit as complete.
- No kernel build has passed since #522. The main build still fails at the KGSL IOMMU boundary; no Image.gz or recovery ZIP exists. The 5.10 donor code must be ported as a coordinated SMMU + Qualcomm io-pgtable + SCM unit with Kconfig, locking, memory ownership and runtime-PM review.
- Other previously recorded open items remain: DTB root-compatible and board identity, NVT/FTS panel binding and gesture validation, display/camera/USB/charging/thermal/CPU/memory integration, root-manager runtime checks, packaging, and physical boot on ArrowOS Linux 4.9.337.


- Follow-up donor audit run #6 (`50185582234`) successfully fetched the expanded IOMMU/firmware source sets and reached the new audit. It found the target's Qualcomm io-pgtable source is absent/empty while the 5.10 donor contains a 47,076-byte implementation. The first audit script incorrectly treated that expected target gap as a fatal sparse-checkout error; the script now records it as a missing porting dependency.
- Corrected donor audit run #7 (`50185727665`) was queued for commit `acff4ff5a7c919c4ba4f82a465a44f545bbbe957`; check its artifact/result before treating the new audit report as green.


## 2026-12-18 — Qualcomm 5.10 donor audit run #7 completed

- Donor audit run #7 (`50185727665`) completed successfully on commit `acff4ff5a7c919c4ba4f82a465a44f545bbbe957`. The corrected audit now treats the absent target `drivers/iommu/qcom-io-pgtable-arm.c` as a real porting gap instead of aborting the job. Artifact: `SynThink-5.10-KGSL-5.10.246-donor-audit`.
- The report compares seven provider/SCM files. The donor has ARM-SMMU core (119,607 bytes), Qualcomm SMMU glue (70,366), Qualcomm io-pgtable (47,076), SCM implementation (76,543), IOMMU header (35,080), and SCM header (20,826); the target io-pgtable file is absent. This confirms the gap is implementation-level, not merely missing KGSL declarations.
- Audit identifies 12 required downstream symbols missing from the selected target files: four Qualcomm IOMMU fault reasons; three KGSL domain attributes (`CONTEXT_BANK`, `USE_LLC_NWA`, `USE_UPSTREAM_HINT`); the SCM aperture availability/service/command; and two Qualcomm ARM-LPAE page-table quirks. The donor audit did not find the additional requested domain attribute identifiers `SPLIT_TABLES`, `PROCID`, `TTBR0`, `CONTEXTIDR` either; their source contract needs separate tracing in the donor KGSL call sites before implementation.
- The donor report is inventory/diff evidence only. It does not port, compile, or validate the provider. Next engineering step remains a reviewed coordinated port of ARM-SMMU core + Qualcomm glue + io-pgtable + SCM, with Kconfig/header dependencies and SDM845 DT/secure-context behavior, followed by a fresh KGSL build.
- Kernel build #522 remains the last verified kernel build and failed at KGSL IOMMU. Run #7 is a successful donor audit only; it is not a kernel build. No Image.gz or recovery ZIP is verified.


- Donor audit run #7 (`50185727665`) passed and uploaded artifact `17175728392`. It confirms the Qualcomm Linux 5.10 donor is only a partial match for the KGSL API: four required attributes (`DOMAIN_ATTR_SPLIT_TABLES`, `PROCID`, `TTBR0`, `CONTEXTIDR`) are absent even in the donor, and the target has no Qualcomm io-pgtable implementation. The donor provides fault flags, context-bank, LLC-NWA/upstream-hint, SCM aperture and qcom io-pgtable pieces, but further Beryllium-specific semantic porting is required.
- Audit tool now also enumerates symbols missing from the donor itself; run #8 (`50185939485`) is queued for the revised coverage report.


- Donor audit run #8 (`50185939485`) passed with artifact `17175513823`. Full compile-contract audit confirms 16 KGSL-required symbols absent from the target: 12 are available in the pinned Linux 5.10 donor, but four domain attributes (`SPLIT_TABLES`, `PROCID`, `TTBR0`, `CONTEXTIDR`) are absent from both donor and target. Target Qualcomm io-pgtable implementation is absent. The donor is a partial port base, not a complete drop-in.
- This closes the donor inventory/audit workflow only. The actual provider/io-pgtable/SCM code port is still not implemented; the main kernel build has not passed and no recovery ZIP exists.


## 2026-12-18 — build #522 log review and KGSL provider contract expansion

- Re-opened the full #522 compiler log (run 50182169510). The failure is reproducible at drivers/gpu/msm/kgsl_iommu.c:20 Clang errors, including absent IOMMU fault reasons, Qualcomm context-bank/LLC-NWA/upstream-hint attributes, the SCM aperture function, and the split-table/PROCID/TTBR0/CONTEXTIDR domain attributes. Kernel compile exits before image/DTB packaging; ZIP validation is skipped.
- Donor audit #8 (50185939485) completed successfully and uploaded artifact 17175513823. The full KGSL source inventory contains 135 C/header/assembly files and 75 Makefile object references; 19 source files are Adreno 6xx-specific. Recursive include scan covered 157 files and found 22 donor-supplied external headers missing from the target. The audit is not a source port.
- The pinned 5.10.246 Qualcomm donor provides 12 of the 16 missing KGSL contract symbols, but does not provide DOMAIN_ATTR_SPLIT_TABLES, DOMAIN_ATTR_PROCID, DOMAIN_ATTR_TTBR0, or DOMAIN_ATTR_CONTEXTIDR. The latter four need a separate ARM-SMMU feature port, with semantics taken from the Adreno/ARM-SMMU split-table and per-process pagetable references—not dummy enum additions.
- Reference semantics now traced: split tables require a real split-LPAE page-table format, TTBR0/TTBR1 register programming, and matching domain geometry; PROCiD is assigned before attach and returned as CONTEXTIDR after attach; TTBR0 retrieval must include the stage-1 ASID where applicable. References are recorded in docs/KGSL-IOMMU-PORT-MATRIX.md.
- SCM aperture behavior is also traced: availability is checked through the secure monitor; the call uses the MP service, aperture command, SIP owner, context-bank aperture register encoding and four arguments. The QCOM io-pgtable quirks alter TCR cache/shareability attributes and must be coupled to the SMMU domain state. These contracts still need a target-version implementation and compilation.
- No provider code was transplanted in this checkpoint. This is intentional: the target's ARM-SMMU core, Qualcomm glue, page-table allocator, SCM implementation, Kconfig/Makefile and 22 KGSL header dependencies must be ported as a coordinated set. A broad donor overwrite would risk regressions in the target's generic IOMMU and non-GPU users.
- Release state unchanged: latest kernel build #522 failed, #8 donor audit passed, no Image.gz, no recovery ZIP, and no physical boot/runtime validation. Keep the one-ZIP release gate closed until provider+KGSL compile/link and the full device/ROM checks pass.
