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
