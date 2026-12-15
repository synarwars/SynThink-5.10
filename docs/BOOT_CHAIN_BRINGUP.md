# POCO F1 Linux 5.10 boot-chain bring-up

## Objective

Produce and validate a minimal Linux 5.10 kernel booting on the user's existing POCO F1 ROM environment whose shipped kernel is Linux 4.9. The first target is the Arrosos13 ROM release, with the existing **ext4** first-stage mount arrangement unchanged.

This document separates static evidence, build evidence, packaging evidence and physical-device evidence. A CI build is not a boot test.

## Evidence already established

### Kernel build baseline

Build #26:
- Run: [49617678203](https://github.com/synarwars/SynThink-5.10/actions/runs/49617678203)
- Commit: `26040e473efb18c7c635b990f8a4dfa6be2d9fac`
- Result: SUCCESS.
- Outputs: `Image.gz` (14,359,873 bytes), Beryllium DTB (87,814 bytes), generated `kernel.config`, build log and SHA256SUMS.
- Source tree remains pinned to Linux 5.10 commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- This run produced a kernel image and device tree, not a complete Android boot image or flashable package.

### Arrosos13 boot and partition facts

ROM Release Audit #5:
- Run: [49630401848](https://github.com/synarwars/SynThink-5.10/actions/runs/49630401848)
- Result: SUCCESS; original release ZIP, boot/partition audit and summary artifacts published.
- Both `boot.img` and `boot-4.9-gua.img` have Android boot header v1, 4096-byte pages and gzip CPIO ramdisks.
- Their ramdisks declare:
  - `/dev/block/by-name/system` → `/system`, ext4, `wait,first_stage_mount`.
  - `/dev/block/by-name/cust` → `/system_ext`, ext4, `wait,first_stage_mount`.
  - `/dev/block/by-name/vendor` → `/vendor`, ext4, `wait,first_stage_mount`.
- Reconstructed static partition payloads:
  - system: 3 GiB image extent, ext4.
  - system_ext: 832 MiB image extent, ext4.
  - vendor: 1 GiB image extent, ext4.
- Vendor image includes `lib`, `lib64`, `odm_dlkm`, and `vendor_dlkm` directory roots; the current report does not yet inventory module files or prove their ABI.
- The ramdisk fstab and reconstructed ext4 superblocks do not prove the physical by-name partition sizes or runtime first-stage mount behavior.

The smaller user-uploaded evidence ZIP also contains two 4.9.337 boot images. Its `boot-4.9-gua.img` has a Beryllium P2 v2.1 DTB while its other `boot.img` contains a generic SDM845 QRD DTB. This smaller archive is not the full release ZIP; re-confirm the full release boot image DTB before selecting a packaging base.

## Firmware evidence

Dedicated firmware audit [#3](https://github.com/synarwars/SynThink-5.10/actions/runs/49632485367) passed. Both firmware ZIPs are Beryllium-targeted and their updater scripts were inspected without execution. The V12.0.3.0 and V12.0.1.0 packages contain different hashes for all shared firmware payloads; V12.0.1.0 also contains a logo image. Do not mix or flash either package until the currently installed firmware baseline and ROM requirements are known. Firmware package integrity does not establish a boot dependency.

## Next gate — boot-image compatibility audit

Before generating a flashable package, the workflow must:
1. Download the exact Arrosos13 release boot candidates and the pinned Build #26 artifact.
2. Parse the complete Android boot header, kernel/ramdisk/second offsets, page alignment, cmdline and any DTB placement.
3. Extract and hash the ROM's current kernel region and ramdisk; identify gzip/LZ4/Zstd or raw image signatures.
4. Locate and parse any embedded FDT/DTB and compare its root `compatible`/model against the generated Beryllium DTB.
5. Verify the replacement `Image.gz` fits the boot image's kernel region/partition constraints and preserve all untouched boot metadata.
6. Inventory vendor module directories and `.ko` files, `modules.load`, module dependencies, vermagic and symbol-version requirements. Do not load Linux 4.9 modules into 5.10.
7. Determine whether the boot image needs an appended DTB, separate DTB region, or bootloader-provided DTB. Do not assume the Android boot v1 header alone answers this.
8. Record boot partition size and rollback source from the actual device or reliable partition table; ROM filesystem image extents are not boot partition sizes.

No flashable ZIP should be produced until these checks pass. Any packaging experiment must retain the original boot image as a rollback artifact and must not modify system/vendor partitions.

## First-device test sequence

Only after static boot-image audit and packaging CI pass:
- Save the original boot image and verify a tested recovery/fastboot rollback path.
- Flash only the kernel/boot image to the correct boot slot/partition; do not flash firmware or system/vendor.
- Capture serial/early console if available, recovery logs and first-boot `dmesg`.
- Confirm kernel release, all CPU cores, storage, ext4 mounts for system/system_ext/vendor, Android init progression, SELinux state, display and touch.
- Verify suspend/resume and thermal sensors before any optional feature work.

Physical POCO F1 boot status remains **NOT TESTED** until the user confirms a successful boot with logs.

## Status

| Gate | Status |
|---|---|
| Pinned Linux 5.10 source and source audit | PASS |
| Baseline Image.gz + Beryllium DTB compile | PASS |
| Arrosos13 release ZIP integrity and payload reconstruction | PASS |
| ext4 declarations and reconstructed ext4 signatures | PASS |
| Firmware ZIP and installer target audit | PASS |
| Boot v1 headers, kernel/ramdisk offsets and appended FDT scan | PASS (static) |\n| Static board-ID and semantic DTB comparison | PASS (device revision confirmation pending) |
| Standard vendor module/DLKM path inventory | PASS (no module set found) |\n| Android graphics/vendor ABI compatibility | BLOCKED pending KGSL/DRM decision |
| Physical boot partition geometry | PENDING |
| Boot image repackaging and flashable test artifact | NOT STARTED |
| Physical POCO F1 boot | NOT TESTED |

## Scope discipline

Do not add EROFS, dynamic partition redesign, LMK, MGLRU, NTSYNC, LZ4 tuning, GPU driver replacement, thermal changes or overclocking to the first boot experiment. Keep the initial kernel as close as possible to the successful Build #26 baseline. The immediate success criterion is a safe boot with the ROM's existing ext4 first-stage mount path.


## First boot-header and DTB scan — 2026-12-15

Boot Compatibility Audit #1:
- Run: [49634564809](https://github.com/synarwars/SynThink-5.10/actions/runs/49634564809) — SUCCESS.
- Artifact: `Arrosos13-boot-compatibility-audit`, ID `16922953837`.
- The workflow downloaded the exact Arrosos13 release ZIP and Build #26 diagnostics artifact, parsed both boot v1 images and extracted the original kernel/ramdisk regions.
- `boot-4.9-gua.img`: kernel region 16,749,844 bytes; ramdisk 1,362,149 bytes; no second stage; original cmdline preserved in the report.
- `boot.img`: kernel region 22,779,258 bytes; ramdisk 1,364,576 bytes; no second stage.
- Build #26 `Image.gz`: 14,359,873 bytes; Build DTB: 87,814 bytes.
- Image.gz plus the standalone Build DTB is smaller than either original kernel region. This is only a size comparison against the old kernel region, not proof of actual boot partition capacity or a valid repack.

### Board-ID match and device-revision risk

The `boot-4.9-gua.img` kernel region contains five concatenated Beryllium FDTs. Their board IDs are:
- P2 v2.1: `0x3e`.
- P1 v2.1: `0x3d`.
- P0 v2: `0x3c`.
- MP v2.1: `0x45`.
- P0 v2.1: `0x3c`.

Build #26 DTB reports:
- `qcom,msm-id = [0x141, 0x20001]`.
- `qcom,board-id = [0x45, 0x0]`.
- Model: Xiaomi Pocophone F1; compatible: `xiaomi,beryllium`, `qcom,sdm845`.

Therefore the current Build #26 board-id matches the ROM's **MP v2.1** FDT candidate, not the P2/P1/P0 candidates. The user's physical board ID has not been read. Do not assume this is the user's hardware revision; preserve multi-revision DTB support or obtain the actual device board ID before packaging.

### Device-tree and Android vendor ABI mismatch

The Build #26 DTB is 87,814 bytes and has 808 nodes. The stock Beryllium FDT candidates are about 446 KB and have 2,881 nodes. This is a significant source-family difference, not by itself proof that all extra nodes are required. The automated semantic comparison now passes in Boot Compatibility Audit #2 (run 49635867533, artifact 16923209307). It identifies the board-ID match and reports compatible-string differences; node-count differences alone are not treated as a hardware completeness score.

The ROM's stock DTB advertises Android vendor interfaces including `qcom,kgsl-3d0`, `qcom,sde-kms`, vendor camera/video/audio nodes and a legacy IPA binding. Build #26 advertises upstream `qcom,adreno` / `qcom,sdm845-dpu` DRM bindings; its generated config has `CONFIG_DRM_MSM=y` and no `CONFIG_QCOM_KGSL` entry. These are not interchangeable Android GPU/display ABIs. A kernel can potentially reach early userspace without KGSL, but this evidence does not establish SurfaceFlinger, hardware rendering or full Android UI compatibility.

The current 5.10 DTB includes an upstream IPA node marked disabled, while the ROM's 4.9 DTB exposes the vendor IPA node. Camera, video and audio vendor ABI differences require separate checks. Do not try to fix these by blindly copying the entire 4.9 DTB into the 5.10 kernel.

### Immediate next actions

1. Complete the automated DTB semantic diff and validate the board-id match in CI.
2. Inspect the exact 5.10 kernel's driver/Kconfig coverage against the ROM's KGSL/SDE/IPA/camera/video/audio interfaces.
3. Extend the ROM vendor audit to enumerate module files, module load lists, firmware paths and build properties.
4. Read the actual device's board ID and boot partition geometry before selecting a DTB or repacking.
5. Keep the initial experiment kernel-only and reversible; no firmware flash, no system/vendor writes, no optional feature backports yet.

The physical device boot remains **NOT TESTED**.


## Automated semantic DTB comparison result — 2026-12-15

Boot Compatibility Audit #2: [run 49635867533](https://github.com/synarwars/SynThink-5.10/actions/runs/49635867533), SUCCESS. Artifact: `16923209307`.

- The build DTB's MSM ID and board ID match exactly one appended ROM FDT: **Beryllium MP v2.1**, board ID `0x45`. The other ROM FDT candidates are P2 `0x3e`, P1 `0x3d`, and P0 `0x3c`. The actual device revision still needs device-side confirmation.
- The stock Beryllium FDT has 2,881 nodes; Build #26 DTB has 808. Different upstream/vendor DT source families mean this count difference is a triage signal, not a percentage of missing hardware.
- ROM GPU/display ABI: `qcom,kgsl-3d0`, `qcom,kgsl-busmon`, `qcom,gpu-gmu`, `qcom,sde-kms`, vendor DSI nodes.
- Build #26 GPU/display ABI: `qcom,adreno`, `qcom,adreno-630.2`, `qcom,sdm845-dpu`, with `CONFIG_DRM_MSM=y` and no `CONFIG_QCOM_KGSL` config entry.
- UFS and TSENS compatible families overlap; IPA is present in the Build DTB but its node is disabled. Vendor camera and VIDC compatibles are not represented by equivalent build-tree compatibles in this comparison.

This closes the static DTB scan but does not close Android vendor ABI, module compatibility, or physical boot. The next blocking work is vendor module/firmware inventory and driver/userspace ABI triage.


## Vendor module and firmware baseline result — 2026-12-15

ROM Release Audit #8 ([run 49636666873](https://github.com/synarwars/SynThink-5.10/actions/runs/49636666873), artifact `16923639525`) expanded the scan to the `/lib`, `/system_dlkm`, `/vendor_dlkm` and `/odm_dlkm` roots. No `.ko` module directory, `modules.load`, `modules.dep` or separate DLKM payload was found at the standard locations. The 4.9 ROM appears to rely on built-in drivers for these paths; the first 5.10 test should likewise keep essential drivers built-in rather than invent a module dependency.

The vendor build fingerprint is `V12.0.3.0.QEJMIXM`, matching the V12.0.3.0 firmware ZIP exactly. This identifies the release-matched firmware candidate, not the currently installed firmware on the phone.

The vendor image contains Adreno 630 firmware and proprietary Adreno EGL/GLES/Vulkan, gralloc and hwcomposer libraries. This strengthens the KGSL/SDE versus DRM/DPU compatibility concern. The kernel can still be tested for early boot independently, but full Android graphics/UI cannot be assumed to work.


KGSL/SDE source references and isolated backport acceptance criteria are tracked in [KGSL_BACKPORT_PLAN.md](KGSL_BACKPORT_PLAN.md) and [references/gpu/README.md](../references/gpu/README.md).


## KGSL/SDE donor-source audit — 2026-12-15

The pinned source comparison [run 49638598947](https://github.com/synarwars/SynThink-5.10/actions/runs/49638598947) passed. The 5.4.302 Beryllium donor has 105 KGSL files and 227 SDE display files; the pinned 5.10.3 target has DRM MSM but neither KGSL nor techpack SDE. The donor also has seven Beryllium board DTS variants. This is not a small config patch. The backport plan keeps KGSL and SDE separate and requires compile validation before packaging. The initial dependency scan is being corrected for ARM64 include lookup and composite Makefile objects.


## KGSL/SDE donor selection

The dual-reference audit [run 49639230650](https://github.com/synarwars/SynThink-5.10/actions/runs/49639230650) passed. Akedore-neo 5.4.302 is selected as the device-specific base (Beryllium DTS + SDE + KGSL, 11 missing target headers); arter97 5.10.251 is the same-major KGSL/A630 API reference (15 missing target headers, no Beryllium SDE/DTS). The next patch must isolate KGSL/A630 first; SDE/display remains separate. No donor code has been merged.


## Verified firmware and GPU dependency gates — 2026-12-15

Firmware audit #7 [run 49636705971](https://github.com/synarwars/SynThink-5.10/actions/runs/49636705971) passed; original ZIPs artifact `16926505412`, reports artifact `16926115473`. Arrosos13 vendor fingerprint matches MIUI Global V12.0.3.0.QEJMIXM. V12.0.1.0 is a different older set. Both packages write low-level firmware partitions and shared payload hashes differ. No firmware was flashed.

KGSL/SDE reference audit #2 [run 49638803629](https://github.com/synarwars/SynThink-5.10/actions/runs/49638803629) passed; artifact `16926622490`. The pinned 5.10.3 target lacks the 5.4.302 reference KGSL and SDE trees. Corrected inventory leaves 11 missing KGSL headers and zero unresolved Makefile objects. The API-level matrix is in `docs/KGSL_API_DEPENDENCY_MATRIX.md`; this remains inventory, not compile evidence.

Immediate next gate: classify the 11 missing APIs from actual KGSL call sites and 5.10 providers, then port/compile the minimal KGSL/A6xx set in isolation. Keep SDE/display separate. Preserve Arrosos13 ext4 fstab/ramdisk, obtain actual board ID and boot partition geometry before packaging, and retain rollback. Do not flash firmware or write system/vendor. Physical boot remains NOT TESTED.


## Stage A — KGSL call-site classification — 2026-12-15

The dual-donor dependency report #2 and direct source inspection now classify the 11 missing headers. The full call-site matrix is in docs/KGSL_API_DEPENDENCY_MATRIX.md.

- Required core interfaces: Qualcomm clock helpers, QMP packet structure, KGSL internal kernel API, and KGSL userspace ioctl UAPI. The target 5.10.3 clock common.c does not export qcom_clk_set_flags; port the matching provider implementation and clock-regmap support, not only the declaration.
- Required vendor memory ABI: msm_ion.h and its transitive msm_ion_ids.h define ION_FLAG_CACHED / ION_FLAG_CP_PIXEL consumed by KGSL DMA-BUF import. Preserve their exact values and semantics.
- Secure-buffer path: hyp_assign_table is called by KGSL secure shared-memory handling under CONFIG_QCOM_SECURE_BUFFER. If the provider is disabled, the donor header returns an error for secure allocation; do not fake success.
- Optional interfaces with official config-disabled fallback: boot markers, minidump registration and MSM performance telemetry. Keep their configs disabled in the first minimal build if their providers are not ported.
- Optional component: QTEE shared-memory bridge is used only by the optional msm-adreno-tz devfreq governor; the first minimal KGSL build can omit that governor and use its configured fallback.
- Unused dependency: subsystem_restart.h is included by the pinned donor adreno.c but no symbol is referenced at that commit; verify and remove the stale include rather than importing an unused restart stack.

Stage A static classification is complete. Provider/API verification remains open for clocks, QMP transport, ION/DMA-BUF, and secure-buffer assignment. Stage B source import and compile have NOT STARTED. Build #26 remains the immutable baseline; no firmware, system or vendor partitions are changed.


## Active Adreno 630 donor confirmation

The detailed Kbuild audit [run 49640721362](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) confirms Akedore-neo 5.4.302 links the A6xx KGSL objects and has the A630 device symbol. The 5.10.251 comparison tree contains A6xx source files but does not build them (its active Makefile builds Gen7), so it is not an A630 donor. Build #26's base dependencies are mostly enabled, but the 5.4 donor's MSM subsystem-restart dependency is missing and must be resolved before enabling KGSL.


## Corrected KGSL donor evidence — 2026-12-15

Dual-donor audit [run 49640721362](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) passed; artifact `16927802345`. The Git-tree-backed Kbuild check now reports zero unresolved source objects. Akedore-neo 5.4.302 includes the Beryllium A6xx/KGSL objects and seven board DTS variants; arter97 5.10.251 has A6xx-named source files but no A6xx object in its KGSL Makefile at the pinned commit, so it is API/source comparison only. Use Akedore as the device-specific base.

No KGSL code has been ported into the pinned 5.10.3 tree yet. Next gate is resolve the 11 missing headers/provider APIs individually and compile an isolated KGSL/A630 patch series. Preserve ext4 fstab/ramdisk, no firmware flash, no system/vendor writes. Board revision and boot partition geometry remain unknown; physical boot remains NOT TESTED.


## A630 ZAP loader path

The 5.4 donor's `subsystem_get(name)` call is used to load `a630_zap.mdt`. The pinned 5.10.3 tree already exposes QCOM MDT loading and SCM PAS auth/shutdown, so the preferred port is the 5.10.251 generic KGSL MDT/PAS loader pattern plus a measured reserved-memory DT region. This can avoid importing the full MSM SSR/PIL framework, but only after the MDT load span and PAS flow are validated.


## GPU firmware loader and platform providers

Provider audit [run 49642399799](https://github.com/synarwars/SynThink-5.10/actions/runs/49642399799) confirms target MDT loader and SCM PAS auth/shutdown APIs are present, while MSM QMP mailbox and Qualcomm clock helper APIs are absent. Use the MDT/PAS ZAP loader adaptation only after the measured reserved-memory region is added. Port the actual MSM QMP controller for GMU; do not substitute the separate AOSS QMP driver.


## ROM-matched firmware baseline

The ROM vendor fingerprint is V12.0.3.0.QEJMIXM. Use the matching V12.0.3.0 POCO F1 firmware package as the compatibility reference; the V12.0.1.0 `moded.mi.8` package is older. The package's installer writes boot-chain, secure-world, modem and DSP partitions, so no firmware flashing is part of the kernel bring-up workflow. The vendor partition's A630 GMU/SQE/ZAP firmware is separately inventoried for KGSL.


## Compiled Arrosos13 Linux 4.9 KGSL UAPI layout audit — 2026-12-15

The corrected compiled-layout audit [run 49643989278](https://github.com/synarwars/SynThink-5.10/actions/runs/49643989278), artifact `16927633569`, successfully compiled all three UAPI probes (ROM Linux 4.9.337, Beryllium donor 5.4.302, same-major reference 5.10.251).

- ROM 4.9 → donor 5.4: all 55 common KGSL ioctl numeric values are unchanged; all 50 common ioctl-referenced structure sizes match.
- ROM 4.9 → 5.10.251: same 55/55 ioctl values and 50/50 common structure sizes match.
- Donor 5.4 → 5.10.251: 62/62 common ioctl values and 56/56 common structure sizes match.
- This is a compiled 64-bit size/value check only, not a 32-bit compat or semantic-field-layout proof. The 4.9 legacy ION UAPI differs materially and must be preserved/audited separately.
- The target 5.10.3 still lacks the vendor-facing KGSL and MSM ION UAPI headers. No driver or UAPI code has been imported yet.

Detailed report: `docs/KGSL_ROM_4.9_UAPI_COMPATIBILITY.md`. CI gate added to require all three probes to compile and the ROM common ioctl/structure checks to remain unchanged before KGSL backport proceeds.


## MSM QMP mailbox provider audit — 2026-12-15

The A6xx GMU needs the donor's `qcom,qmp-mbox` mailbox controller, not merely the target's existing AOSS QMP support. Akedore 5.4 provides `drivers/mailbox/msm_qmp.c`, `include/linux/mailbox/qmp.h`, `CONFIG_MSM_QMP`, and `msm_qmp.o` wiring. Target 5.10.3 has `CONFIG_MAILBOX=y` and `CONFIG_QCOM_AOSS_QMP=y`, but lacks the MSM QMP controller and packet header. The donor SDM845 DTS QMP AOP node uses shared memory at 0x0c300000, IRQ register 0x1799000c, GIC SPI 389, IRQ mask 1 and descriptor offset 0; target DTS lacks this node. Its APSS shared mailbox node is not proof of AOP QMP support.

The donor QMP controller's IPC logging calls are diagnostic-only. The minimal port can replace them with standard kernel logging instead of importing IPC logging, while preserving QMP protocol behavior. Exact DTS register/IRQ mapping still requires board-level confirmation. See `docs/KGSL_QMP_MAILBOX_AUDIT.md`. No source or DT changes have been applied yet.


## Arrosos13 vendor GPU/display ABI audit — 2026-12-15

ROM Release Audit [run 49645277855](https://github.com/synarwars/SynThink-5.10/actions/runs/49645277855), artifact `16928739841`, inspected vendor ELF binaries and Adreno firmware. It confirms 32-bit ARM and 64-bit AArch64 `libgsl.so`, GLES/Vulkan, hwcomposer and gralloc. Both libgsl variants export legacy sharedmem phys/virt allocation, bind, GPU command and GPUOBJ import routines; strings include sparse ioctl identifiers. This is a strong warning that the donor's six disabled sparse ioctl paths cannot be assumed unused. Static symbols/strings do not prove runtime calls, so inspect call sites and validate before deciding.

The vendor hwcomposer depends on SDM/SDE user libraries. The current baseline uses upstream DRM/MSM DPU, not the vendor SDE/MDSS ABI. A separate SDE/MDSS dependency audit is required for full display boot. Details: `docs/KGSL_VENDOR_GPU_ABI.md`.

The refreshed audit now parses raw ELF32 MDT program-header flags to identify `QCOM_MDT_RELOCATABLE` and compute the loader's page-aligned size. The resulting ROM audit run is pending; do not size or add the reserved-memory node until that evidence is available.


## SDM845 SDE/MDSS audit stage opened — 2026-12-15

The Arrosos13 vendor ELF audit confirms the SDM845 HWC/gralloc/SDM user stack, while the ROM DTB advertises the Qualcomm SDE/MDSS binding. The pinned 5.10 baseline has upstream DRM/MSM DPU instead; no drop-in ABI equivalence is assumed. A separate static source/Kbuild/include audit is now wired into the KGSL reference workflow via `tools/audit_sde_reference.py`, with the SDE plan in `docs/SDE_BACKPORT_PLAN.md`. No SDE code has been imported or enabled. The ext4-first boot objective remains unchanged.


## Engineering checkpoint — 2026-12-15 (ROM audit recovery and next gate)

### ROM release audit recovery

- Initial ROM Release Audit #1 ([run 49627652350](https://github.com/synarwars/SynThink-5.10/actions/runs/49627652350)) failed before download because the push-triggered workflow received empty `inputs.release_tag` and `inputs.asset_name`. The HTTP 404 was a workflow-input defaulting defect, not a bad ZIP or kernel failure.
- Later ROM Release Audit #7 ([run 49636250968](https://github.com/synarwars/SynThink-5.10/actions/runs/49636250968)) completed successfully: release download, ZIP inventory/CRC verification, partition reconstruction, boot ramdisk inspection and artifact publication all passed.
- ROM Release Audit #8 ([run 49636666873](https://github.com/synarwars/SynThink-5.10/actions/runs/49636666873)) also completed successfully, including the expanded module/DLKM inventory. Treat #1 as a superseded workflow failure; the later runs are the valid ROM audit evidence.

### KGSL/SDE readiness boundary

- The 64-bit KGSL UAPI comparison passes for 55 common ioctl numbers and 50 common structure sizes across ROM 4.9.337, Beryllium 5.4.302 and the 5.10.251 API reference. This is not a driver compile or 32-bit compat proof.
- The ROM 4.9 compat table has seven handlers absent/null in the 5.4 donor: GPUOBJ_SET_INFO compat plus six sparse/GPU-sparse operations. Arrosos13 vendor GSL binaries contain corresponding legacy sparse interfaces. Do not omit these paths or claim full KGSL compatibility without resolving them.
- The pinned target lacks the donor's MSM QMP mailbox provider and Qualcomm clock helper APIs. The donor's secure-buffer and legacy ION/DMA-BUF semantics also require real provider/API work; no fake-success stubs are acceptable.
- The ROM uses Qualcomm SDE/MDSS userspace and `qcom,sde-kms`, while Build #26 uses upstream DRM/MSM DPU. SDE and KGSL remain separate workstreams; neither is a drop-in config-only change.
- A stricter CI gate was added to `.github/workflows/kgsl-reference-audit.yml` in commit `fef1c9c2c30f5372d4fc5f6059e752e6bcee7ab8`. It requires the donor SDE Makefile/object and local-include closure to resolve while asserting the target baseline remains unchanged. The resulting CI run has not yet been verified in this checkpoint; do not mark the gate PASS until its job completes.

### Next framework gate

1. Verify the new KGSL/SDE reference workflow run and inspect its generated `SDE_REFERENCE_AUDIT.md` and JSON artifact.
2. Classify every missing target SDE header and config export by exact include/call site and provider; do not bulk-copy the 227-file display tree.
3. In parallel, resolve KGSL's required clock provider, MSM QMP controller/DT mapping, ROM ION semantics, secure-buffer provider, and the seven compat/sparse ioctl gaps.
4. Only then begin isolated Stage B compile patches. Keep Build #26 immutable as the baseline and test each patch series independently.

The first boot experiment remains ext4-first and kernel-only. Do not flash firmware or write system/vendor. Actual board revision and boot partition geometry are still unverified. Physical POCO F1 boot remains **NOT TESTED**.


## SDE Stage A verified — 2026-12-15

[KGSL/SDE reference audit #82](https://github.com/synarwars/SynThink-5.10/actions/runs/49649113363) completed successfully. The donor inventory contains 227 techpack display files and 141 C/ASM sources; 139/139 Kbuild object sources resolve, with zero unresolved local includes. The donor has 52 SDE core objects. The target remains unchanged on upstream DRM/MSM with SDE absent/disabled. The report identifies 30 missing external headers; they are triaged in `docs/SDE_DEPENDENCY_CLASSIFICATION.md`, but call-site/config-guard classification is not yet complete and no SDE code has been ported.

The stricter CI check now pins the expected SDE inventory, 52 core objects, and exact 30-header missing set so donor drift forces re-audit. It is implemented in commit `a6bed1a50473f1f8a053766df2354d181064b757`; its Actions result must be checked before calling this additional gate PASS.

[Full source tree audit #283](https://github.com/synarwars/SynThink-5.10/actions/runs/49649176347) also passed: pinned Linux 5.10.3 source/submodules, GPU/Android ABI source inventory, AnyKernel3 template, shell syntax, Python audit scripts, KVM patch dry-run, and source manifest checks all completed. This is source completeness, not a new kernel build or device boot.

Next work remains narrow: finish exact SDE header call-site/config classification, then prepare a separate Stage B compile-only patch series. KGSL's 64-bit UAPI layout check passed, but seven KGSL compat/sparse handlers and provider integrations remain open. Preserve Build #26 as the baseline; no hardware boot claim.


## KGSL/SDE CI gate #83 and legacy ION finding — 2026-12-15

[KGSL/SDE reference audit #83](https://github.com/synarwars/SynThink-5.10/actions/runs/49650857425) completed SUCCESS after the SDE dependency inventory was pinned. The new checks confirm 227 donor display files, 141 C/ASM sources, 139 resolved Kbuild objects, 52 SDE core objects, zero unresolved donor objects/local includes, and the exact expected set of 30 headers absent from target 5.10.3. The target still has upstream DRM/MSM enabled and SDE absent/disabled. Artifact: [SynThink-5.10-KGSL-dual-donor-audit](https://github.com/synarwars/SynThink-5.10/actions/runs/49650857425/artifacts/16930554716) (run #82 report content; #83 rerun validates the pinned inventory).

The next audit exposed an additional important blocker: the generic ION UAPI in ROM 4.9.337 is not layout-equivalent to target 5.10.3. ROM 4.9 has legacy allocation/handle/share/import/custom structures and ioctls; target 5.10.3 has the newer fixed-width allocation/fd and heap-query ABI. Beryllium 5.4's `msm_ion_ids.h` explicitly retains legacy heap-mask values, but that does not restore the old generic ION ioctl layout. See `docs/KGSL_ROM_4.9_UAPI_COMPATIBILITY.md`. The previous 55 KGSL ioctl/50 KGSL struct pass must not be misread as ION compatibility.

Before KGSL memory import is enabled, add a dedicated 32/64-bit ION UAPI probe and inventory the actual Arrosos13 vendor callers. Preserve old ION ioctl semantics in a deliberate compatibility path if required; do not replace the target UAPI header wholesale. Secure-buffer and QTEE operations remain fail-closed until real providers are integrated.

Current safe next sequence: (1) add compiled ION UAPI probes, (2) finish KGSL UAPI/compat and provider patch design, (3) compile isolated KGSL core/A630 patches, (4) continue SDE Stage B only after the internal-panel dependency subset is confirmed. Keep the Build #26 ext4-first baseline unchanged. No physical boot has been performed.


## Build #165 and current Image.gz hold — 2026-12-15

Build #165 ([run 49673989226](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226)) completed successfully using pinned Linux 5.10.3 source. It generated and verified `vmlinux`, Beryllium DTB, resolved config, module inventory and checksums. The generated DTB identity is MP v2.1 / board ID 0x45. This is a compile/config/DTB pass only.

The current user-requested staging framework compiles `vmlinux dtbs` only and does not assert/copy Image.gz. The historical Build #26 Image.gz remains a separate baseline and is not being replaced.

Before Image.gz work:
- Confirm physical board revision; MP v2.1 is the generated DTB identity, not yet proven to match the user's handset.
- Review reserved-memory carveouts against the exact Arrosos13 FDT/firmware.
- Resolve UFS/early ext4 and Android first-stage provider dependencies.
- Resolve vendor KGSL/SDE vs target DRM/DPU and legacy ION ABI blockers.
- Complete NVT/FTS/panel and power/USB/media dependency mapping.
- Preserve original boot image and establish tested recovery/fastboot rollback.
- No physical boot has been attempted. Do not flash the current vmlinux/DTB artifacts.
