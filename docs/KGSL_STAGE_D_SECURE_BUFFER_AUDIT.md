# KGSL Stage D — secure-buffer / SCM region-assignment closure

Updated: 2026-12-16
Target: Linux 5.10.3, `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`
Donor: Beryllium Linux 5.4.302, `umrsrn1318/akedore-neo`
Scope: source-level API and call-site audit. No secure-memory code or DT node was imported.

## Result

<badge color="danger">BLOCKED — SCM API is not a drop-in match</badge>

The target and donor share the same basic SCM memory-assignment service shape, but the donor exposes an additional region-array API needed by the secure-buffer provider. The donor secure-buffer implementation relies on DMA-mapped SG-region descriptors and batches. The target public API accepts one contiguous physical range and internally creates a single region descriptor.

## Pinned source evidence

### Target 5.10.3

- Header blob: `include/linux/qcom_scm.h`, `0165824c5128bb53d59d56ac10e6b77f350b9b75`.
- Implementation blob: `drivers/firmware/qcom_scm.c`, `6f431b73e617d8a6446b94af7dc77f1bc8082790`.
- Public `qcom_scm_assign_mem(mem_addr, mem_sz, srcvm, newvm, dest_cnt)`.
- Internally it allocates a coherent descriptor buffer, expands the source VMID bitmask, creates one `qcom_scm_mem_map_info` containing one address/size pair, serializes destination permissions, and invokes the SCM MP_ASSIGN call.
- No target `qcom_scm_assign_mem_regions()`, `qcom_scm_current_perm_info` public descriptor API, or donor region-array helper was found in the inspected pinned header/source.

### Beryllium 5.4 donor

- Header blob: `include/linux/qcom_scm.h`, `5b292531dd2f20f8e18cb769f83f9c8939b28214`.
- SCM implementation blob: `drivers/firmware/qcom_scm.c`, `96b71bc4cd990f11cfc01ce71952f860f4b049c9`.
- Adds `struct qcom_scm_current_perm_info` and `struct qcom_scm_mem_map_info`.
- Adds `qcom_scm_assign_mem_regions()`, passing caller-prepared physical buffers for an array of regions, source VMIDs and destination permission records to the SCM assignment primitive.
- The donor secure-buffer provider uses SG lists, DMA maps descriptor buffers, batches at up to 32 sections / 2 MiB, and records secure page accessibility state.

### KGSL consumer

- Donor `drivers/gpu/msm/kgsl_sharedmem.c` blob: `d77ec299ae04e922ce2d6af8f1393214d131fcaa`.
- Protected KGSL allocation/import paths call `hyp_assign_table()` under `CONFIG_QCOM_SECURE_BUFFER` and transfer pages to `VMID_CP_PIXEL`.
- The provider is not just a convenience wrapper; it defines memory ownership and page-accessibility semantics for protected GPU memory.

## Why a simple loop is unsafe

Wrapping target `qcom_scm_assign_mem()` in a loop over SG entries is not approved. The donor API has caller-prepared region/source/destination descriptor buffers, DMA mapping and cache alignment requirements, batched ownership transitions, and an explicit failure contract. If a later batch fails after earlier batches transferred, memory ownership is partially changed. A loop must track each moved region, preserve source VMID transitions, handle rollback or mark pages inaccessible, and prevent any HLOS access to pages already transferred. A naïve loop or a stub can create memory corruption or a secure-world ownership violation.

## Next engineering gates

1. Inspect the actual ROM DTB/DTBO and vendor ION/GPU/display/camera clients to establish whether secure-buffer is required on this first bring-up target.
2. Audit all donor callsites of `hyp_assign_table`, `hyp_assign_phys`, `page_accessible`, VMID mapping and permission helpers across KGSL, ION, display and camera.
3. Compare SCM firmware ABI and the exact argument ordering/descriptor memory requirements, not only C signatures.
4. Determine whether the target can safely backport the donor region-array SCM API without conflicting with the target SCM transport, DMA API, cache maintenance and secure firmware ABI.
5. If the region-array API is ported, validate descriptor alignment, DMA address vs physical address use, cache coherency, batch boundaries, source VMID updates and partial-batch failure recovery.
6. Audit all existing `page_private` consumers before adopting `SECURE_PAGE_MAGIC`; ensure no collision with page owner/private semantics.
7. Only then port the secure-buffer platform driver, Kconfig/Kbuild and exact DT node if the installed firmware/DT contract requires it.
8. Build with `W=1`; add failure-injection tests for DMA map failure, first/middle/final batch SCM failure, ownership rollback and page accessibility.
9. Test protected content and GPU/ION clients on physical Beryllium hardware.

## Explicit status

- Audit: completed for the inspected pinned source files.
- Target SCM implementation: unchanged.
- Secure-buffer provider: not imported.
- DT node: not added.
- KGSL protected allocations: not supported/verified.
- Physical boot/runtime: not tested.
