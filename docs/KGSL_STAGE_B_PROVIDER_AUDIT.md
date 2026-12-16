# KGSL Stage B — Qualcomm platform provider audit

Last updated: 2026-12-16

## Scope and pinned sources

- Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- Beryllium donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed`.
- ROM baseline: Arrosos13 / Beryllium Linux 4.9 UAPI and device tree, already inventoried in KGSL audit #107.
- Purpose: establish which provider APIs can be reused from the target and which require a narrow, reviewed backport before any A630 KGSL source is imported.

## Verified target provider inventory

| Dependency | Target evidence | Finding |
|---|---|---|
| Qualcomm clock controller | `drivers/clk/qcom/common.c`, `clk-regmap.c`, `gpucc-sdm845.c` exist. | PARTIAL. SDM845 clock controller framework exists, but target `common.c` has no `qcom_clk_set_flags` or `qcom_clk_dump`; `include/linux/clk/qcom.h` is absent. |
| Qualcomm clock helper donor | Donor `drivers/clk/qcom/common.c` exports `qcom_clk_set_flags`; donor `include/linux/clk/qcom.h` declares `qcom_clk_set_flags`, `qcom_clk_dump` and related helpers. | REQUIRED API delta. Do not copy the donor's whole clock framework blindly; map helper dependencies to target clk-regmap, regulator and clock provider APIs. |
| QMP AOP packet | Donor `include/linux/mailbox/qmp.h` defines `struct qmp_pkt { u32 size; void *data; }`; donor `adreno_a6xx_gmu.c` includes it and creates a packet for GMU/AOP messaging. | Target header and `struct qmp_pkt` are absent. |
| Existing AOSS QMP | Target `drivers/soc/qcom/qcom_aoss.c` has an AOSS QMP implementation using a mailbox channel and shared-memory protocol; target `qcom-ipcc.c` and `qcom-apcs-ipc-mailbox.c` also exist. | Not a drop-in proof of the KGSL AOP packet interface. Verify channel binding, shared-memory protocol and payload lifetime before reusing it. |
| MDT/PAS firmware loader | Target `drivers/soc/qcom/mdt_loader.c`, `include/linux/soc/qcom/mdt_loader.h`, `drivers/firmware/qcom_scm.c` and `include/linux/qcom_scm.h` exist. `qcom_scm_pas_auth_and_reset()` and `qcom_scm_pas_shutdown()` are exported. | Useful existing foundation for replacing donor `subsystem_get()` ZAP loading with a pinned MDT/PAS flow. Still requires firmware name, memory reservation, PAS ID and error/unload path validation. |
| Secure GPU memory | Donor uses `soc/qcom/secure_buffer.h` and `hyp_assign_table()` / `hyp_assign_phys()`. Target has no `include/soc/qcom/secure_buffer.h` and GitHub source search found no `hyp_assign_table`. | BLOCKED. Target `qcom_scm_assign_mem()` exists, but it is a different API and must not be treated as a drop-in replacement. A real secure-buffer provider and VMID/permission semantics must be implemented or protected allocations must be explicitly unavailable. |
| IOMMU/SMMU | Target has `drivers/iommu/arm/arm-smmu/arm-smmu.c`, `arm-smmu-qcom.c`, `qcom_iommu.c`, plus legacy `drivers/iommu/msm_iommu.c`. | PARTIAL. Core SMMU providers exist; KGSL domain/context-bank mapping, secure domains, fault handling and vendor attach semantics still need call-site/API comparison. |
| ION userspace ABI | Target `include/uapi/linux/ion.h` and generic staging ION driver exist. Generic `ION_FLAG_CACHED` is present. | PARTIAL. Target `include/uapi/linux/msm_ion.h` is absent and vendor `ION_FLAG_CP_PIXEL`/heap IDs are not provided by the generic header. |
| DMA-BUF / fences | Target has `drivers/dma-buf/dma-buf.c`, dma-fence, dma-resv, sync_file and sw_sync implementations. | PARTIAL. Validate vendor reservation/fence semantics, import/export paths and legacy ION bridge against ROM userspace. |

## Donor-specific findings

- Akedore-neo's clock helper implementation is in `drivers/clk/qcom/common.c`; the target file is smaller and lacks the exported helpers. The correct port may be narrower than the donor file, but `qcom_clk_dump` and `qcom_clk_set_flags` call paths and their underlying clock/regulator state must be understood before patching.
- The A6xx GMU donor uses `struct qmp_pkt` for AOP messaging. Adding only the struct declaration would satisfy an include but would not prove the target mailbox channel has the same payload contract.
- The donor secure-buffer API assigns scatter-gather tables to secure VMIDs with explicit permissions. `qcom_scm_assign_mem` has a different signature and memory ownership model; no substitution is approved.
- Target MDT/PAS APIs are promising for the ZAP firmware loader. This is the one provider area with a plausible existing 5.10 implementation path, but firmware and reserved-memory details remain unresolved.

## Stage B decision

**Audit result: PARTIAL; implementation NOT STARTED.** The audit has identified reusable target providers and exact missing APIs. It has not closed the A630 dependency graph.

### Required before first KGSL patch

1. Trace each donor `qcom_clk_set_flags` / `qcom_clk_dump` call to its exact clock type and implement only required helpers against target clk-regmap APIs.
2. Confirm the actual AOP mailbox DT node, channel name, mailbox controller, shared-memory region and QMP packet send semantics.
3. Design secure-buffer support with correct VMID/permission transitions, cache maintenance, IOMMU mapping and failure rollback. Do not return fake success.
4. Compare donor KGSL IOMMU attach/detach, context-bank, pagetable, fault and secure-domain operations with target arm-smmu-qcom APIs.
5. Backport legacy MSM ION UAPI and implementation semantics, including ARM32 compat, heap IDs, cached/uncached behavior and CP_PIXEL/protected allocations. Header-only compatibility is insufficient.
6. Port ZAP loader only after firmware file, PAS ID, reserved-memory and teardown semantics are verified.
7. Build each provider patch separately, then build minimal A630 KGSL as a distinct integration stage.

## Explicit exclusions

- No KGSL source has been copied into the target.
- No SDE source has been copied into the target.
- No secure-buffer, clock, QMP, ION, IOMMU or firmware stubs have been added.
- No firmware or vendor partition has been written.
- No Image.gz packaging or physical flashing has been performed.


## Clock-provider API delta — deeper call-site comparison

A second pass compared the donor and target `clk-regmap` / `clk-branch` implementations, not only the exported helper names.

- Donor `drivers/clk/qcom/clk-regmap.h` adds `struct clk_regmap_ops` with a `set_flags` callback, and adds `ops`, `vdd_data`, device and list state to `struct clk_regmap`. Target `clk_regmap` only has `hw`, `regmap`, `enable_reg`, `enable_mask` and `enable_is_inverted`; it has no ops callback.
- Donor `clk-regmap.c` maintains a registry of regmap clocks so `clk_is_regmap_clk()` can validate the clock before `container_of()`. Target does not have this registry/validation path.
- Donor `clk-branch.c` provides `clk_branch2_set_flags()`; it changes CBCR bits 12, 13 and 14 for peripheral-off, retain-peripheral and retain-memory states, then executes a memory barrier and short delay before returning. Donor `clk_branch2_init()` installs the callback through `clk_regmap_ops`.
- Target `clk-branch.c` exports a simpler `clk_branch2_ops` with enable/disable/is_enabled only; it has no `set_flags` callback or init hook. Target `gpucc-sdm845.c` does use `clk_branch2_ops` for the SDM845 GPU clocks, including the CX GMU and CXO branches. The donor SDM845 GPUCC has matching branch registers for these clocks.

This means the required GPU clock-retention behavior is not fixed by adding only `include/linux/clk/qcom.h` or a trivial `qcom_clk_set_flags()` wrapper. The minimal correct port must include the clock-regmap callback model, safe regmap-clock identity validation/registration, branch2 flag implementation, and exported helper; then test the target GPUCC register definitions and power-collapse/resume sequence. `qcom_clk_dump()` is diagnostic and can be treated separately; do not port the entire donor debug/voltage framework unless required by a specific KGSL call site.

**Decision:** clock retention is a real KGSL platform dependency, not an optional no-op. It remains BLOCKED until the minimal provider port is implemented and tested. No clock provider code has been changed yet.


## Secure-buffer / SCM region-assignment audit — 2026-12-16

See `docs/SECURE_BUFFER_SCM_COMPATIBILITY_AUDIT.md` for the detailed API comparison. The decisive incompatibility is that the donor secure-buffer implementation consumes scatter-gather tables and batches multiple physical memory regions through `qcom_scm_assign_mem_regions()`, while the target 5.10.3 only exposes `qcom_scm_assign_mem()` for one contiguous region and a bitmask of source VMIDs. The target function cannot safely replace the donor function for arbitrary SG tables.

- Donor `secure_buffer.c` also sets/clears `page_private` sentinel `SECURE_PAGE_MAGIC` and exports `page_accessible()`. The target has no matching provider; before import, trace every page-accessibility callsite and ensure `page_private` ownership does not conflict with other page users.
- Donor SDM845 DTS includes `qcom,secure-buffer` and `qtee_shmbridge` nodes. The pinned target and pinned ROM 4.9 generic SDM845 DTSI do not contain the secure-buffer node. Do not add it just because the donor does; confirm ROM secure allocation clients, TrustZone support and memory carveouts first.
- `qcom_scm_assign_mem()` target code internally creates DMA-coherent descriptors for a single `mem_addr/mem_sz`, enumerates source VMIDs from a bitmask, and updates that bitmask after success. Donor region assignment expects prebuilt arrays of region descriptors and VMID permission entries, with DMA/cache alignment handled by caller. The semantic and memory-layout differences are material.
- No secure-buffer source, header, Kconfig, Makefile, page-accessibility hook or DT node has been imported. No fake success fallback is permitted.
