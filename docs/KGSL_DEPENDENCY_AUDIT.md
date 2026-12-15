# KGSL dependency audit — Beryllium / Linux 5.10

## Purpose

The Arrosos13 Linux 4.9 ROM uses the Android Qualcomm KGSL/SDE GPU/display ABI for Adreno 630. The current SynThink baseline is pinned to Linux 5.10.3 and builds upstream DRM MSM/DPU, not KGSL. This document tracks the minimum source-port work needed to make the existing ROM's graphics stack compatible while preserving the first goal: boot the ROM's existing ext4 system with a reversible kernel-only test.

## Pinned sources and their roles

| Source | Pinned ref | Role | Not approved for |
|---|---|---|---|
| `pundiramit/linux` | `8675b51ec28a3feafed4e230dd9f62f11b3d8903` (5.10.3) | Build target; keep immutable | Bulk replacement |
| `arter97/android_kernel_nothing_sm8475` | `906ca150c6ae88737b629521205fa3c445238c99` (5.10.251) | Same-major KGSL core/API and A630 donor | SDM845 DT, Beryllium clocks/GMU/display as-is |
| `umrsrn1318/akedore-neo` | `435c610eeec8938f69134a63e7723fdb9c8fe6ed` (5.4.302) | Beryllium KGSL/SDE and board-DTS reference | Direct full-tree import |
| `Kaiyaa77Ar/aozora_kernel_beryllium` | `49ad7e7fe816d44bc99f6cacd21c142e79e04e66` (4.9.337) | Existing ROM's driver/DT ABI baseline | Direct 5.10 source drop |

The 5.10.251 donor's A6xx source includes Adreno A630 support and firmware names matching Arrosos13 vendor files: `a630_sqe.fw`, `a630_gmu.bin`, and `a630_zap`. It is a newer SM8475 platform, so its SoC-specific clocks, regulators, GMU sequencing, interconnect and DT bindings must not be copied without SDM845 comparison.

## CI evidence

- [KGSL/SDE Reference Audit #1](https://github.com/synarwars/SynThink-5.10/actions/runs/49638598947) passed. It counted 105 KGSL files (~2.31 MB), 227 SDE files (~5.11 MB), and seven Beryllium DTS/overlay variants in the 5.4 donor.
- The initial 5.4 header probe identified 12 missing include paths, but its report needs refinement: ARM64 architecture headers must be resolved against `arch/arm64/include`, and Kbuild composite targets must not be treated as standalone C objects.
- The dual-donor workflow was repaired after malformed YAML caused three no-job failures. It now fetches the pinned 5.4 Beryllium and 5.10.251 A630 references separately and runs the same read-only inventory against both. The new run must pass before the dual-donor report is accepted.

## Dependency buckets to resolve before importing KGSL

The first 5.4 probe surfaced these include paths as absent from the pinned target's sparse include tree. Treat this list as a to-investigate inventory, not a claim that every item must be backported:

- `asm/cacheflush.h`
- `linux/clk/qcom.h`
- `linux/mailbox/qmp.h`
- `linux/msm_kgsl.h`
- `linux/qtee_shmbridge.h`
- `soc/qcom/boot_stats.h`
- `soc/qcom/minidump.h`
- `soc/qcom/msm_performance.h`
- `soc/qcom/secure_buffer.h`
- `soc/qcom/subsystem_restart.h`
- `uapi/linux/msm_ion.h`
- `uapi/linux/msm_kgsl.h`

For each include, record which KGSL file uses it, whether it is public UAPI or internal kernel API, whether an equivalent 5.10 interface exists under a different path/name, and whether it is required by the minimal A630 configuration. Do not add empty compatibility stubs for required interfaces. Avoid importing legacy ION if the target has a supported DMA-BUF/heaps path unless the ROM's exact KGSL ABI requires it.

The 5.4 Makefile's `msm_kgsl.o` is a composite Kbuild target assembled from `msm_kgsl-y` objects, not a standalone `msm_kgsl.c`; the audit must treat it as such.

## Port order

1. **API/UAPI audit:** compare KGSL ioctl structures, handle types, mmap semantics, sync fences, DMA-BUF import/export and 32-bit compat with the ROM userspace and 4.9 baseline.
2. **Same-major A630 core:** use 5.10.251 for candidate 5.10 API shape, then reconcile every SoC-specific dependency against SDM845 and the Beryllium 5.4/4.9 references.
3. **Minimum built-in KGSL compile:** add only the core, A630, GMU/HFI, required Kconfig dependencies and firmware request paths; keep it isolated from SDE and unrelated kernel features.
4. **DT ownership:** ensure KGSL, not DRM Adreno, owns the GPU node. Keep the original DRM-only build as a comparison branch/config; never bind both drivers to the same GPU.
5. **Display separately:** decide between Beryllium SDE backport and a proven DRM DPU/vendor-HWC compatibility path. Do not combine SDE and DRM ownership of the same display hardware.
6. **Board revision:** keep multi-revision Beryllium support or obtain the phone's board ID before selecting the test DTB.
7. **Compile + boot test:** only after the isolated driver compiles, validate firmware requests, GMU, clocks, regulators, IOMMU, interconnect, thermal hooks, KGSL node, HWC and SurfaceFlinger on-device.

## Current blockers and acceptance

- KGSL/SDE source inventory: PASS for 5.4 donor; dual-donor audit pending.
- Minimal KGSL dependency matrix: IN PROGRESS.
- KGSL source imported into SynThink: NO.
- `CONFIG_QCOM_KGSL` enabled: NO.
- SDE/DRM display decision: OPEN.
- Physical board revision: UNKNOWN.
- Firmware flash: NOT PERFORMED.
- Physical POCO F1 boot: NOT TESTED.

Do not move to LMK/MGLRU/NTSYNC/LZ4 tuning until the first ext4 boot and Android hardware path are understood. The goal remains a safe Linux 5.10 boot on the Arrosos13/other Linux 4.9 POCO F1 ROM environment, not a successful compile alone.


## Stage A — KGSL call-site classification — 2026-12-15

The dual-donor dependency report #2 and direct source inspection now classify the 11 missing headers. The full call-site matrix is in docs/KGSL_API_DEPENDENCY_MATRIX.md.

- Required core interfaces: Qualcomm clock helpers, QMP packet structure, KGSL internal kernel API, and KGSL userspace ioctl UAPI. The target 5.10.3 clock common.c does not export qcom_clk_set_flags; port the matching provider implementation and clock-regmap support, not only the declaration.
- Required vendor memory ABI: msm_ion.h and its transitive msm_ion_ids.h define ION_FLAG_CACHED / ION_FLAG_CP_PIXEL consumed by KGSL DMA-BUF import. Preserve their exact values and semantics.
- Secure-buffer path: hyp_assign_table is called by KGSL secure shared-memory handling under CONFIG_QCOM_SECURE_BUFFER. If the provider is disabled, the donor header returns an error for secure allocation; do not fake success.
- Optional interfaces with official config-disabled fallback: boot markers, minidump registration and MSM performance telemetry. Keep their configs disabled in the first minimal build if their providers are not ported.
- Optional component: QTEE shared-memory bridge is used only by the optional msm-adreno-tz devfreq governor; the first minimal KGSL build can omit that governor and use its configured fallback.
- Unused dependency: subsystem_restart.h is included by the pinned donor adreno.c but no symbol is referenced at that commit; verify and remove the stale include rather than importing an unused restart stack.

Stage A static classification is complete. Provider/API verification remains open for clocks, QMP transport, ION/DMA-BUF, and secure-buffer assignment. Stage B source import and compile have NOT STARTED. Build #26 remains the immutable baseline; no firmware, system or vendor partitions are changed.


## KGSL Reference Audit #26 — A630 Kbuild suitability correction — 2026-12-15

[Audit #26](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) passed on commit 4f98305d3a2502677276912a7a98d63adfac9e00; artifact 16927802345.

- Akedore-neo 5.4.302: 105 KGSL files, 227 SDE files, seven Beryllium DTS variants, 18 A6xx source files, A630 GPU device symbol present, and A6xx objects are included in its Kbuild composite. It has 11 target-missing headers and zero unresolved standalone Kbuild objects.
- arter97 5.10.251: 133 KGSL files and A630 core/device definitions, but the audited Makefile includes no A6xx objects; it builds the Gen7 object set instead. It has 15 target-missing headers. Therefore its A630 table/source presence is not proof that its A6xx implementation is compiled or directly reusable for Beryllium.
- Correct donor decision: Akedore-neo 5.4.302 is the actual Beryllium A630 KGSL implementation base and includes SDE/DTS. arter97 5.10.251 is limited to same-major API/header patterns and selected code comparison; do not call it a ready A630 build donor.
- Both reports are static inventories only. Neither donor has been merged or compiled against the target 5.10.3 tree.
