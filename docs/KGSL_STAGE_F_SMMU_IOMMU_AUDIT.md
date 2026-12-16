# KGSL Stage F — SMMU/IOMMU contract audit

Updated: 2026-12-16  
Target: POCO F1 (beryllium), pinned Linux 5.10.3 source  
Target kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`  
Reference donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed`

## Scope and decision

This is a source/API ownership audit before KGSL import. It is not an SMMU driver port, not a DT change and not a runtime validation.

**Decision: the target contains a usable Qualcomm ARM SMMU v2 provider and an Adreno-specific private interface, but the donor KGSL IOMMU integration depends on Qualcomm vendor IOMMU domain attributes and direct context-bank programming semantics that are not proven compatible with the target. KGSL SMMU integration remains BLOCKED. Do not add a second SMMU driver or let KGSL directly own SMMU global/context-bank registers.**

## Target provider findings

Pinned target contains:
- `drivers/iommu/arm/arm-smmu/arm-smmu.c`: ARM SMMU v1/v2 implementation, stream matching/indexing, AArch64/AArch32 page-table formats, context fault reporting and TLB invalidation/synchronization.
- `drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c`: Qualcomm SMMU implementation and SDM845 SMMU500 reset path. The SDM845 reset path calls `qcom_scm_qsmmu500_wait_safe_toggle(0)`.
- Qualcomm Adreno SMMU support: `qcom_adreno_smmu_impl` allocates context bank 0 for the GPU stream ID 0, initializes GPU split page tables, and provides `get_ttbr1_cfg` / `set_ttbr0_cfg` callbacks through `include/linux/adreno-smmu-priv.h`.
- Generic IOMMU API: domain allocation/free, attach/detach, map/unmap, fault handler, and domain get/set attribute entry points exist in `include/linux/iommu.h`.

This provider is already responsible for SMMU register setup, stream mapping, context bank allocation, page-table programming and fault/TLB operations. Preserve it as the single hardware owner.

## Donor KGSL dependency findings

Donor `drivers/gpu/msm/kgsl_iommu.c` uses the generic IOMMU API for:
- `iommu_domain_alloc(&platform_bus_type)`;
- `iommu_attach_device()` / `iommu_detach_device()`;
- `iommu_map()` / `iommu_unmap()`;
- `iommu_set_fault_handler()` and `iommu_domain_free()`.

However, it also requires Qualcomm vendor-specific domain attributes, including:
- `DOMAIN_ATTR_CONTEXT_BANK`;
- `DOMAIN_ATTR_TTBR0`;
- `DOMAIN_ATTR_SPLIT_TABLES`;
- `DOMAIN_ATTR_PT_BASE_ADDR`;
- additional domain controls for secure, fault and page-table behavior.

The donor `include/linux/iommu.h` defines these in its Qualcomm extended-attribute range (`EXTENDED_ATTR_BASE`). The pinned target `include/linux/iommu.h` does not define these Qualcomm attributes. A matching generic IOMMU function name is therefore not sufficient to compile or safely run donor KGSL unchanged.

Donor `kgsl_iommu.h` and `kgsl_iommu.c` also maintain KGSL-owned user/secure/LPAC page-table state, GPU virtual-address apertures, per-process page-table attachment, GPU context switching, fault stall/resume policy and register-derived context-bank details. This is a broader contract than simple DMA mapping.

## Important target/donor design difference

The target Qualcomm Adreno SMMU path exposes a private callback interface designed for coordination between the upstream Adreno DRM driver and the SMMU provider. It reserves GPU context bank 0 for SID 0 and uses the SMMU provider to manage split TTBR0/TTBR1 page-table configuration.

The donor KGSL path instead queries Qualcomm domain attributes and directly reads/programs context-bank state as part of its own MMU implementation. Importing that implementation without an adapter would risk conflicting with the target SMMU provider and DRM/MSM's Adreno-specific ownership model.

No proof has yet been established that the exact Beryllium DT stream IDs, GPU SID 0, context-bank count, secure context-bank allocation, IOVA aperture and ROM firmware/bootloader configuration match all donor KGSL assumptions.

## Required closure before port

1. Extract the exact Beryllium SMMU/GPU nodes from the ROM-selected DTB, including `iommus`, stream IDs, `qcom,adreno-smmu`, context-bank resources, interrupts and reserved-memory references.
2. Compare target and ROM SMMU provider bindings, stream IDs and context-bank reservations; prove GPU SID 0 and all non-GPU clients are consistent.
3. Inventory every donor KGSL `DOMAIN_ATTR_*` use and its implementation in the donor Qualcomm SMMU provider. Map each semantic requirement to a target provider API; do not invent compatibility attributes that merely compile.
4. Design one coordinated KGSL/Adreno SMMU adapter using the target provider's private callback contract where appropriate. It must preserve GPU page-table switching, ASID/TTBR semantics and provider-owned context-bank allocation.
5. Reconcile user, secure and LPAC page-table lifecycle; IOVA ranges; map/unmap rollback; TLB sync; DMA-BUF attachment lifetime; fault IRQ handling; stalled-fault resume; suspend/resume and teardown ordering.
6. Keep secure domains and CP_PIXEL disabled until Stage D SCM/HYP ownership and secure context-bank semantics are fully closed.
7. Compile and test incrementally only after API mapping is complete. No raw MMIO register ownership, fake domain attributes or placeholder fault handlers.

## Status

- [x] Target ARM SMMU v1/v2 provider source inspected.
- [x] Target Qualcomm SDM845 SMMU implementation inspected.
- [x] Target Adreno private SMMU callback interface inspected.
- [x] Donor KGSL IOMMU call sites and vendor domain-attribute dependencies inspected.
- [x] Identified target-vs-donor Qualcomm domain-attribute API gap.
- [ ] Exact ROM-selected DTB SMMU/GPU stream-ID and context-bank reconciliation.
- [ ] Complete mapping of donor extended domain attributes to target provider behavior.
- [ ] KGSL SMMU adapter design and reviewed implementation.
- [ ] Compile with complete KGSL MMU path and verify teardown/error paths.
- [ ] Device validation: GPU context switching, page faults, suspend/resume, memory pressure and rendering.

**Current status: TARGET PROVIDER SOURCE PRESENT; KGSL ADAPTER NOT IMPLEMENTED; SMMU RUNTIME NOT TESTED; PHYSICAL BOOT NOT TESTED.**

## Source references

- Target ARM SMMU: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/drivers/iommu/arm/arm-smmu/arm-smmu.c
- Target Qualcomm SMMU: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c
- Target Adreno private API: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/include/linux/adreno-smmu-priv.h
- Target IOMMU API: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/include/linux/iommu.h
- Donor KGSL IOMMU: https://github.com/umrsrn1318/akedore-neo/blob/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/gpu/msm/kgsl_iommu.c
- Donor Qualcomm IOMMU API: https://github.com/umrsrn1318/akedore-neo/blob/435c610eeec8938f69134a63e7723fdb9c8fe6ed/include/linux/iommu.h
