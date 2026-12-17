# Beryllium DTB and Adreno 630 KGSL port audit

## Verified baseline

- Build #425 completed against the pinned Linux 5.10.3 target.
- Kernel core, ARM64 Image, and six normal Beryllium DTB identity variants passed CI checks.
- SSR/PIL compiled as loadable modules: peripheral-loader, subsystem_restart, and subsys-pil-tz.
- The 4.9 GUA reference memory map matched the target audit: 22 fixed and 6 dynamic carveouts; no overlap was reported.
- The normal DRM/MSM DTB remains the default profile.

## KGSL integration added

- Stage rebaseexp KGSL source and copy required ABI/header dependencies from the pinned 5.10.246 donor tree.
- Apply a narrow SDM845 adaptation: optional GMU regulator supplies and GMU-owned GPU clock handling, avoiding legacy core/rbbmtimer clock dereferences when GPUCC/GMU owns scaling.
- Enable CONFIG_QCOM_KGSL=m as a compile gate and require drivers/gpu/msm/msm_kgsl.ko.
- Add a separate p2-v2.1-gua-kgsl DTB test profile. It rebinds the existing GPU node in place to qcom,kgsl-3d0, rebinds GMU to qcom,gpu-gmu, retains the SDM845 SMMU provider, and adds KGSL IOMMU/PIL nodes.
- GPU frequency/voltage/bus levels use the target 5.10 SDM845 OPP subset; initial level is the lowest 257 MHz point, and GUA no-nap behavior is preserved. L3 and GPU mempool topology follow the GUA 4.9 reference.
- KGSL IOMMU register parsing uses OF resource translation so the 64-bit address/size cells in the 5.10 SoC node are decoded correctly; the raw 32-bit legacy parser is not used.
- The KGSL test profile is not selected as the default boot DTB.

## Explicitly not certified yet

- A successful module compile and static DTB audit do not prove runtime GPU operation.
- A630 firmware availability must be verified on the target vendor image: a630_gmu.bin, a630_sqe.fw, and the a630_zap TrustZone firmware.
- Secure GPU contexts remain disabled: the 5.10.246 secure-buffer implementation requires newer qcom_scm APIs not present in the 5.10.3 target. The GMU OPP reference is removed from the KGSL test node because KGSL uses its own pwrlevel table.
- Physical boot, display/rendering, GPU frequency scaling, suspend/resume, thermal behavior, and battery behavior still require device testing.
- Recovery-flashable ZIP is not ready until the KGSL module/firmware path and device boot tests pass.

## Remaining DTB work after KGSL

- The six normal board profiles still need meaningful board-specific hardware deltas; the current profile audit flags identity-only variants.
- Root compatible-chain, panel, and touch-controller contracts still need semantic comparison against the 4.9 ROM.
- FTS FT5452/FT8719 and NVT panel/touch selection, including DT2W/DT2S, remain separate follow-up work.

## CI follow-up — 2026-12-17, build #436

- Patch application now succeeds against the pinned Linux 5.10.3 tree. The earlier non-applying legacy include hunks were removed from the unified patch; the existing staged cleanup removes the obsolete boot-stats includes after source staging.
- SSR/PIL donor staging, LZ4 v1.10.0 source audit, rebaseexp KGSL source staging and KGSL header dependency audit all passed.
- Build #436 then stopped in DT compilation, before the kernel/module compile could complete: `sdm845-xiaomi-beryllium-p2-v2.1-gua-kgsl.dts:720` reported “Properties must precede subnodes”. The cause was `status = "okay"` appearing after child nodes in the KGSL GPU/GMU overlay.
- Commit `b3dbf93790e05c13f3f0d7f8d1715fb165d530f6` moves those status properties before child nodes. This is a syntax correction only; the KGSL module compile and runtime remain unverified.
- Next gate: rerun DT compilation, then inspect the first actual KGSL compiler/API failure (if any). Keep the KGSL DTB as a separate test profile; do not select it as the normal boot DTB until firmware, memory/ION ABI, GMU/SSR load order, rendering, suspend/resume and thermal behavior are validated.
- The normal generated board wrappers still normalize to the same hardware payload after identity and known P0 deltas are removed. Do not claim the five board-revision DTS ports are complete from the current identity generator.



## CI run #440 follow-up (2026-12-17)

- Patch validation run `50092588871` passed.
- Build run `50092588950` passed toolchain setup, source checkout, LZ4 v1.10.0 audit, SSR/PIL donor staging, KGSL donor staging (105-file byte parity), and the initial touchscreen/DTB structural checks.
- Build stopped in the KGSL overlay-order preflight, not in kernel compilation: its line parser misclassified an inline `gmu_kernel { ... };` child node as a parent property.
- Fixed the preflight classifier in commit `6ef4f2de1d9dc09bd8ffac700314d638bdc92992` to recognize inline child declarations before checking property ordering.
- This is a checker correction only. KGSL DTB compilation, kernel compilation, KGSL dependency closure, runtime GPU behavior, and physical boot remain unverified. KGSL remains test-only and must not be selected for a release build yet.


## CI run #441 KGSL compile findings (2026-12-17)

- Patch validation passed; the build progressed through source checkout, LZ4 v1.10.0 audit, SSR/PIL staging, KGSL source staging, and DTB preflight.
- The first actual KGSL C compile exposed Linux 5.10.3 API incompatibilities in `drivers/gpu/msm/kgsl.c`: `mm_struct.mmap_sem` (multiple call sites), `set_dma_ops()`, `of_fdt_get_ddrtype()`, and `place_marker()`. The build therefore failed at `kgsl.o`; this is not a DTB syntax failure.
- These are semantic API ports, not safe candidates for dummy declarations. In particular, DMA ops reset, DDR-type discovery and marker behavior must be mapped to the exact 5.10.3 target APIs before enabling KGSL.
- Commits `454d25c`, `63f1725`, and `bdfe8ea` put KGSL behind a fail-closed configuration gate: the donor source and separate KGSL test DTB remain staged/audited, but `CONFIG_QCOM_KGSL` is forced off in the standard kernel build and no `msm_kgsl.ko` is shipped. This prevents an unbuildable or unverified GPU module from contaminating the bootable kernel path.
- Next KGSL work: port mmap locking to the target's `mmap_lock` API; identify safe equivalents for DMA-ops reset, FDT DDR type and marker; compile, resolve subsequent link/config/dependency errors, then verify A630 firmware, GMU, IOMMU, power domains, suspend/resume and rendering on hardware.
- The separate KGSL DTB is still experimental. Its successful compilation and hardware safety are not established by this CI run.


## CI run #442 and verification-gate correction (2026-12-17)

- Build run `50095788516` successfully reached the post-build verification stage: toolchain setup, pinned source checkout, LZ4 v1.10.0 audit, SSR/PIL staging, KGSL donor staging, DTB checks, and the standard kernel build script completed far enough to produce the diagnostic artifact.
- The run failed because `.github/workflows/build-5.10.yml` still required `CONFIG_QCOM_KGSL=m`, `msm_kgsl.ko`, and its module-load entry. Those stale assertions contradicted the fail-closed KGSL policy introduced after the #441 API compile failure.
- Commit `e351b3cbd5e1ff600059d4d83a51134331fc0777` updates the CI contract: require `# CONFIG_QCOM_KGSL is not set`, require SSR/PIL, reject any accidental KGSL module/load entry, and accurately describe the Image.gz verification.
- New build run `50098352656` is queued against that correction. Until it passes, the standard build is not declared green. KGSL remains intentionally disabled; the KGSL donor port and test DTB are not release-certified.


## Additional Linux 4.9 board-tree reference (2026-12-17)

- Reviewed the independent PixelExperience Beryllium Linux 4.9 DTS set: P0 v2/P0 v2.1/P1 v2.1/P2 v2.1/MP v2.1 plus their board and pinctrl include chains. The source confirms cumulative inheritance P0 -> P1 -> P2 -> MP; P0 v2 uses `sdm845-v2.dtsi`, while P0 v2.1 uses `sdm845-v2.1.dtsi` despite sharing board ID 0x3c.
- The P0 pinctrl reference assigns touchscreen IRQ GPIO31 and reset GPIO32 with explicit active/suspend states. This is a cross-check only; do not enable FTS/NVT wake gestures until the target ROM FDT, polarity, pinctrl, regulator and controller pairing are verified.
- P2 in this source is board ID 0x3e, consistent with the separate GUA identity but not the ArrowOS 0x44 golden profile. They remain separate.
- Full provenance and node-level porting guardrails are recorded in [DTB_4.9_REFERENCE_MAP.md](DTB_4.9_REFERENCE_MAP.md). The 5.10 generator still uses identity-derived wrappers; these reference files do not yet justify claiming all board revisions are fully ported.


## CI run #443 follow-up (2026-12-17)

- Run `50098352656` completed the full standard kernel build, generated `vmlinux`, ARM64 `Image`, `Image.gz`, the normal board DTBs and SSR/PIL modules, and passed the fail-closed KGSL config/module-load checks.
- It then failed only in the artifact-presence list because `out/dist/msm_kgsl.ko` was still listed as mandatory despite the intentional KGSL disablement. The kernel build itself had already produced the normal artifacts; do not interpret the job as green because final verification did not finish.
- Commit `294e7699c8c8575fbdc856a44b73da720a9fc30f` removes the deferred KGSL module from mandatory artifact and diagnostic-copy lists. New build run `50106837156` is queued.
- The static KGSL closure audit text is also being corrected to say staging-only / CONFIG_QCOM_KGSL=n until the API port is complete. No fake stubs or forced module packaging are introduced.


## CI run #448 — standard build green (2026-12-17)

- Build run [50107606611](https://github.com/synarwars/SynThink-5.10/actions/runs/50107606611) completed successfully on commit `65dd6755bff70214eef7b23184b1f79de2bcdd78`.
- Passed: pinned Linux 5.10 source checkout, LZ4 v1.10.0 upstream audit, SSR/PIL staging, 105-file rebaseexp KGSL donor staging, standard kernel core/modules build, Image/Image.gz generation and round-trip verification, required config/output/checksum checks, and all generated Beryllium DTB identity checks.
- Artifact `SynThink-5.10-beryllium-build-diagnostics` was uploaded (191,533,218 bytes).
- This is the first fully green standard build after KGSL was moved behind the fail-closed gate. It does not include `msm_kgsl.ko`; CONFIG_QCOM_KGSL remains disabled by design. It does not prove physical boot on an Android 4.9 ROM.
- Follow-up commit `375124e` adds an evidence-only KGSL API inventory for donor call sites and candidate target interfaces. It explicitly avoids automated substitutions or dummy stubs for DMA-ops reset, DDR-type discovery, and marker behavior.
- The inventory is run and archived by the build workflow. Its results will guide the next semantic KGSL port. DTB board profiles remain identity-derived except for the verified P0 v2 deltas; full panel/touch/peripheral node parity and handset boot validation remain open.


## CI run #451 — API inventory and standard build (2026-12-17)

- Build run [50111667211](https://github.com/synarwars/SynThink-5.10/actions/runs/50111667211) completed successfully on source-framework commit `adb7a4393df6492af8256c77c25a13959b9b4483`; isolated patch validation run `50111667113` also passed.
- The build generated the KGSL API port inventory from 103 donor source files and found 11 legacy `mmap_sem` locking call sites. The inventory is evidence only; it does not rewrite donor code or authorize KGSL enablement.
- Standard kernel core/modules, Image/Image.gz round-trip, LZ4 v1.10.0 source audit, SSR/PIL staging, Beryllium DTB identity matrix and final output checks all passed. Diagnostic artifact ID `17144134000` (191,518,527 bytes) was uploaded.
- KGSL remains `CONFIG_QCOM_KGSL=n`; no KGSL module is shipped. Physical boot on the ArrowOS/Linux 4.9 vendor ROM is not verified.
- Follow-up correction: include `kgsl-api-port-inventory.md` in the downloadable diagnostics archive as well as the Actions job summary, so the API evidence is retained with the build artifacts.
- Remaining blockers are unchanged: semantic KGSL API port; real board-revision DTB deltas and ROM golden-FDT comparison; exact active panel/touch wiring and gesture validation; device boot/runtime tests; final recovery package.

## Build #452 verified — 2026-12-17

Run 50113884717 completed successfully. The diagnostics archive now includes the KGSL API port inventory. Standard build outputs and six normal Beryllium DTB identity profiles plus a separate KGSL-only GUA test DTB passed their identity checks. KGSL remains disabled in the normal kernel (CONFIG_QCOM_KGSL=n); the isolated test DTB is not a supported GPU boot profile.

Build #452 also confirms the pinned BakaSU Manual Hook tree compiles and the required KSU configuration is resolved. It does not establish runtime root, nor does it establish physical boot on the ArrowOS 4.9 vendor ROM.


## MP v2.1 installer-selected KGSL DTB correction — 2026-12-17

- AnyKernel's board-ID selector uses the base `sdm845-xiaomi-beryllium.dtb` for MP v2.1 (69 / 0x45), not the extra `-gua-kgsl` test profile. The generator previously added the KGSL overlay to generated revision profiles but left this MP default untouched.
- The MP default could therefore be selected with a KGSL-enabled kernel while retaining the DRM/MSM GPU node. The build script also audits this base DTB as KGSL-enabled, so the omission was a concrete build/package consistency defect.
- Fix: `.github/scripts/generate-beryllium-dtbs.py` now appends the same GPU/GMU/IOMMU overlay to the MP base DTS, keeps a clean template for derived profiles, and detects partial or modified overlays. The operation is idempotent and does not append the overlay twice on reruns.
- Code commit: `e64d6524b058a60291cd2e8ae285a4caadc0984e`. Documentation checkpoint: `c7da0214f30573b85a7ad150a6feef00952aa647`.
- Build #505 (`50162290271`) was started against the code correction; its result is pending. No DTB build, KGSL compile, recovery ZIP, or device boot is claimed by this source change alone.

## KGSL compiler follow-up — legacy submit timestamp type (2026-12-17)

- Build #505 reached KGSL compilation and failed in `kgsl_gmu_core.c` through `adreno_ringbuffer.h`: the donor's `struct adreno_submit_time` embeds `struct timespec utime`, incomplete in the pinned Linux 5.10 headers.
- The field is a wall-clock sample filled through the `ktime_get_real_ts64()` API. The port now uses `struct timespec64` and explicitly includes `<linux/time64.h>` in the staged KGSL header. This is a semantic type conversion to the supported kernel time API, not a fake compatibility declaration.
- The correction is in `.github/scripts/port-rebaseexp-kgsl-linux510.py`, commits `a3ac2cc` and `b277d69`. Build #511 (`50163892547`) is the first CI compile attempt containing this correction.
- Pending gates: confirm the timestamp fix compiles; continue through all KGSL/SSR/PIL objects; verify all Beryllium DTBs including the installer-selected MP v2.1 DTB; create and integrity-check the recovery ZIP. Device boot/runtime is still unverified.

## CI run #505 — first KGSL C compile blocker and corrective port — 2026-12-17

- Build #505 (50162290271) passed patch validation, toolchain installation, pinned Linux 5.10.3 checkout, LZ4 v1.10.0 source/API audit, SSR/PIL donor staging, and RebaseExp KGSL source staging.
- The generated DTB and KGSL C compilation began, but the experimental KGSL build stopped at drivers/gpu/msm/adreno_ringbuffer.h:39: Linux 5.10.3 only forward-declares the removed struct timespec, so adreno_submit_time.utime had an incomplete type. No recovery ZIP was produced; ZIP validation was skipped.
- The existing port had a timespec64 conversion, but the compile log proves the final donor header still contained struct timespec. This is now treated as a hard source-tree postcondition, not assumed from an earlier staging pass.
- Commit 61898bf37b2c090bad3b0ef2e9e1fa2fc0607035 expands the port to scan every staged KGSL header for legacy struct timespec fields, convert only the reviewed utime profiling field to struct timespec64, and fail closed if any unsupported legacy field remains. Commit 0b6c0292ed4ab4832426a8644fb39652d8e9554c corrects the Python regex escaping in that guard.
- Next gate: rerun experimental KGSL compilation. The timespec correction is not evidence that KGSL now builds; further API, link, Kconfig, SSR/PIL, firmware, DTB/runtime and device boot blockers may still appear. Keep KGSL out of any release ZIP until all required gates pass.


## CI run #521 — Qualcomm IOMMU/SCM API boundary (2026-12-17)

- Latest diagnostic artifact: run `50177096482`, artifact `SynThink-5.10-beryllium-build-diagnostics`. The prior `linux/ktime.h` include-order issue is past the compiler; the build now reaches `drivers/gpu/msm/kgsl_iommu.c`.
- Compilation fails because the RebaseExp donor expects downstream Qualcomm IOMMU fault reasons and domain attributes not present in the pinned Linux 5.10.3 IOMMU API, plus `qcom_scm_kgsl_set_smmu_aperture()`. Missing contracts include translation/permission/external/stalled fault reasons and context-bank, LLC-NWA, upstream-hint, split-table, process-ID, TTBR0 and CONTEXTIDR domain attributes.
- Do not satisfy these with dummy enum constants, empty callbacks, or no-op SCM functions. The port must preserve donor SMMU/context-bank/security semantics and use a matching Qualcomm implementation. Keep the KGSL-enabled build experimental until resolved.
- Run #521: toolchain, source pin, LZ4 v1.10.0 audit, SSR/PIL donor fetch, KGSL donor staging, memory-map audit and touch-wake structural audit passed. Kernel compilation failed; ZIP validation was skipped; no flashable ZIP exists.
- The same diagnostic artifact flags six normalized DTB profiles as identity-only and records a ROM root-compatible mismatch. These are unresolved device-tree bring-up issues, not completed board variants.


## CI run #522 — exact KGSL IOMMU/SCM compile blockers

- Run `50182169510` failed in `kgsl_iommu.c`; diagnostic artifact `17176276491` contains the compiler log and structural audits, but no kernel image or recovery ZIP.
- The pinned Linux 5.10.3 target header has only generic `IOMMU_FAULT_READ/WRITE` flags and generic `enum iommu_attr` values. RebaseExp KGSL expects Qualcomm fault reason bits, Qualcomm SMMU domain attributes (context bank, LLC NWA, upstream hint, split tables, process ID, TTBR0 and CONTEXTIDR), and an SCM aperture service. The target's qcom_scm header lacks the required KGSL aperture API.
- Correct port requires coordinated changes to the IOMMU API, Qualcomm ARM-SMMU domain get/set-attribute implementation, and SCM service implementation. Adding declarations or constants without the provider behavior is not an acceptable fix. Keep KGSL build gated until the implementation is complete.
- Reference implementations: Android Qualcomm kernel `include/linux/iommu.h` (Qualcomm extension enum/fault bits) and `drivers/iommu/arm-smmu.c` (actual domain attribute handling); Qualcomm graphics KGSL caller demonstrates the SCM aperture call. See `docs/KGSL_IOMMU_PORT_PLAN.md` for reference URLs and the ordered port checklist.
- The #522 DTB profile audit still reports identity-only profiles. Reserved-memory map has zero overlaps and matches all 22 fixed plus 6 dynamic pool contracts, but the root compatible chain and panel/touch contracts remain unresolved. Touch wake source audit remains structural only; no DT2W/DT2S runtime certification.


## CI run #522 — Qualcomm IOMMU contract review (2026-12-17)

- Build #522 failed at `kgsl_iommu.o` with the 20-error batch of missing Qualcomm IOMMU fault flags, vendor domain attributes and SCM aperture helper. Toolchain, pinned source, LZ4 audit, SSR/PIL staging and donor archive staging passed. No Image.gz/ZIP was produced.
- Pinned 4.9-derived behavior reference: `LineageOS/android_kernel_xiaomi_sdm845@b6fde6a2f450b5bac9a3db05b3cae3aa835be608`. Its `include/linux/iommu.h` defines the missing fault flags and vendor attributes; `drivers/iommu/arm-smmu.c` supplies real get/set semantics for context-bank, TTBR0, CONTEXTIDR and PROCID. The KGSL source programs the secure SMMU aperture through the MP SCM service command 0x1B, passing the aperture register and context-bank index.
- Target 5.10 uses the split path `drivers/iommu/arm/arm-smmu/arm-smmu.c` and a smaller `struct arm_smmu_domain`. It has only generic `DOMAIN_ATTR_NESTING` and DMA flush-queue handling. Porting requires provider state, SMMU context-bank allocation/readback, page-table configuration and Qualcomm io-pgtable quirks to be implemented against the target's actual structs and locking. The 4.9 source must not be copied wholesale into 5.10.
- Next implementation gate: introduce and validate Qualcomm SMMU domain attributes in the 5.10 provider; preserve PROCID and split-page-table semantics; implement the SCM aperture call through the target SCM descriptor API; map fault status bits to the target fault-reporting contract. Then compile the provider and KGSL together, run IOMMU/DTB build-closure checks, and test secure/non-secure contexts on device. No enum-only compatibility patch or no-op SCM substitute is acceptable.
