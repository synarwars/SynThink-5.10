# Arrosos13 Linux 4.9 KGSL UAPI compatibility

## Scope

This report compares the ROM's pinned Linux 4.9.337 KGSL UAPI against the Beryllium KGSL donor (Linux 5.4.302) and a same-major Linux 5.10.251 API reference. The target build is pinned Linux 5.10.3. The audit compiles freestanding 64-bit probes against each tree's ARM64 UAPI headers; it does not compile the kernel driver or test 32-bit compat ioctls.

Source audit: [KGSL audit run 49643989278](https://github.com/synarwars/SynThink-5.10/actions/runs/49643989278), artifact `16927633569`, source commit `70a3cd2f3ea5c405713a3d7bd280aacbc4fb7653`.

## Compiled layout results

All three UAPI probes compile after defining the kernel's `size_t` as the compiler's native `__SIZE_TYPE__` in the freestanding test harness.

| Comparison | Common ioctl numbers | Unchanged ioctl values | Common struct sizes | Changed common sizes |
|---|---:|---:|---:|---:|
| ROM 4.9.337 → Beryllium 5.4.302 | 55 | 55 | 50 | 0 |
| ROM 4.9.337 → Linux 5.10.251 | 55 | 55 | 50 | 0 |
| Beryllium 5.4.302 → Linux 5.10.251 | 62 | 62 | 56 | 0 |

The ROM's 55 common ioctl numeric values match both donors. All 50 common ioctl-referenced structures have identical 64-bit sizes. The Beryllium donor adds seven timeline/GPU auxiliary ioctl definitions compared with the ROM header; the 5.10.251 reference adds additional newer interfaces. These additions are not evidence that the Arrosos13 userspace requires them.

## Compatibility constraints

- Keep the ROM's existing 55 ioctl numbers and the 50 common structure layouts unchanged when importing KGSL.
- Treat added ioctl definitions as additive only; preserve exact existing command numbers, structure fields, alignment and semantics.
- The 4.9 ROM's legacy `msm_ion.h` is materially different from the 5.4/5.10 donor header; its `ion.h` also exposes a different legacy ioctl set. Do not copy the newer ION UAPI wholesale. Audit the actual vendor import path and preserve the ROM's heap IDs/flags/legacy ioctl behavior.
- The target 5.10.3 currently lacks `msm_kgsl.h`, `msm_ion.h`, and `msm_ion_ids.h`; adding the required UAPI headers must be a deliberate, isolated patch.
- This is a 64-bit layout check only. 32-bit compat ioctl behavior, pointer conversion, nested structures, field offsets/semantics and runtime handling still need explicit review and test.
- No KGSL source or UAPI header has been imported into the pinned target by this audit. No device partitions were written.

## Next gate

CI now asserts that all three probes compile, all 55 common ROM ioctl values remain identical, and all 50 common structure sizes remain identical. Only after that assertion passes should Stage B begin with a narrow UAPI patch, followed by a compile-only KGSL import. The ext4 boot baseline remains the primary objective.


## 32-bit KGSL compat dispatch gap found — 2026-12-15

The ROM 4.9.337 and Akedore 5.4.302 Beryllium trees both enable `CONFIG_COMPAT=y`, and the pinned 5.10.3 target defconfig also enables it. Their KGSL compat dispatch tables are not functionally interchangeable without review.

The ROM 4.9 KGSL compat table maps handlers for seven sparse/GPU-object ioctl IDs that the 5.4 donor table lists with `NULL` handlers:
- `IOCTL_KGSL_GPUOBJ_SET_INFO`
- `IOCTL_KGSL_SPARSE_PHYS_ALLOC`
- `IOCTL_KGSL_SPARSE_PHYS_FREE`
- `IOCTL_KGSL_SPARSE_VIRT_ALLOC`
- `IOCTL_KGSL_SPARSE_VIRT_FREE`
- `IOCTL_KGSL_SPARSE_BIND`
- `IOCTL_KGSL_GPU_SPARSE_COMMAND`

This is a known 32-bit compatibility gap, even though the compiled 64-bit ioctl numbers and common structure sizes match. Do not silently map these to native 64-bit handlers. Inspect the compat structure definitions, pointer/size conversion and native ioctl implementations; either port correct compat wrappers or prove the ROM's 32-bit userspace never uses the affected calls. An automated dispatch-table audit has been added to the KGSL workflow. KGSL import remains blocked until this gap is explicitly resolved.


## Refined 32-bit/native KGSL ioctl gap — 2026-12-15

The automated compat dispatch report [run 49644712865](https://github.com/synarwars/SynThink-5.10/actions/runs/49644712865), artifact `16928778759`, confirms `CONFIG_COMPAT=y` in the target. The ROM 4.9 table has 36 entries; the 5.4 donor has 43. All 36 ROM command IDs are present in the donor table, but seven entries are NULL in the donor compat table.

The seven are not one uniform issue:
- `IOCTL_KGSL_GPUOBJ_SET_INFO`: donor has a native 64-bit handler, but its compat table is NULL; the 4.9 ROM maps a compat call. A correct 32-bit structure/pointer translation is still needed.
- Six sparse commands (`SPARSE_PHYS_ALLOC/FREE`, `SPARSE_VIRT_ALLOC/FREE`, `SPARSE_BIND`, `GPU_SPARSE_COMMAND`) are NULL in both donor native and compat tables. The 4.9 ROM has native and compat handlers. This is missing functionality, not just a compat wrapper omission.

All four Adreno-specific compat handlers match between ROM and donor. The KGSL workflow now asserts the exact known seven-entry delta so it cannot be silently overlooked. Do not claim full 32-bit or sparse ioctl compatibility until the missing behavior is ported or vendor usage is proven absent. See `docs/KGSL_ROM_4.9_UAPI_COMPATIBILITY.md` and generated `KGSL_COMPAT_DISPATCH.md`.


## Legacy ION UAPI is a separate unresolved ABI gate — 2026-12-15

The successful 55-ioctl/50-structure comparison above covers KGSL only. It does **not** validate the ION UAPI consumed by Arrosos13 vendor components.

Pinned source inspection found a material 4.9-to-5.4/5.10 ION interface change:

- ROM Linux 4.9.337 `include/uapi/linux/ion.h` defines legacy `ion_allocation_data` with `size_t len`, `size_t align`, `heap_id_mask`, `flags`, and an `ion_user_handle_t handle`; it also exposes the legacy handle/share/import/custom ioctl set.
- Beryllium Linux 5.4.302 and target Linux 5.10.3 use the newer ION UAPI layout: `ion_allocation_data` is `__u64 len`, `__u32 heap_id_mask`, `__u32 flags`, `__u32 fd`, `__u32 unused`; the standard heap-query and ABI-version interfaces differ as well.
- ROM 4.9 `msm_ion.h` carries its own heap type/ID and cache/content-protection definitions. The Beryllium 5.4 `msm_ion.h` is split across `msm_ion.h` and `msm_ion_ids.h`; the latter explicitly preserves legacy Beryllium heap-mask values for old vendor blobs, but this does not make the changed generic `ion.h` allocation/ioctl ABI equivalent.
- The 5.4 donor's `msm_ion.h` also changes the prefetch data representation to fixed-width pointer/size fields. Do not copy it as a drop-in replacement for the ROM's 4.9 custom ION API.

### Required action before KGSL import

1. Inventory Arrosos13 `/vendor` and `/system` binaries for `/dev/ion`, `ION_IOC_ALLOC`, `ION_IOC_IMPORT`, `ION_IOC_SHARE`, custom MSM ION ioctls, and DMA-BUF heap usage. Static strings/symbols are evidence only; inspect call sites where possible.
2. Build freestanding 32-bit and 64-bit UAPI probes for the ROM's legacy ION ioctl numbers, structure sizes/offsets and heap masks versus target 5.10.3. Include `ion_allocation_data`, `ion_fd_data`, `ion_handle_data`, `ion_custom_data`, `ion_flush_data`, prefetch structures and all vendor custom ioctl structs.
3. Decide whether a compatibility layer is required in the 5.10 kernel. Preserve old ioctl numbers and semantics for legacy userspace; do not replace the target UAPI header globally or silently reinterpret old structure layouts.
4. Keep the ION/KGSL memory-import integration blocked until legacy heap IDs, cached flags, CP flags, fd import/export and cache maintenance semantics are mapped to the actual 5.10 allocator implementation.

This finding changes the port order: the KGSL UAPI pass is not a general vendor memory ABI pass. The first KGSL compile must not enable secure ION, legacy ION imports or secure buffer allocation until their ABI/provider path is implemented. No source files were changed by this audit and no partitions were written.


## Compiled legacy ION ABI gate added — 2026-12-15

A new CI probe, `tools/audit_ion_uapi_layout.py`, cross-compiles the available legacy ION UAPI declarations for ARM32 (armv7) and ARM64 (aarch64). It records available ION ioctl constants and structure sizes/member offsets from the pinned ROM 4.9, Beryllium 5.4 donor and target 5.10.3 headers. The workflow checks that the ROM and donor probes compile for both architecture ABIs and publishes the comparison report as an artifact.

This is a measurement gate, not an ION compatibility implementation. It does not inspect proprietary vendor call sites, prove runtime ioctl semantics, or enable KGSL memory import. The target's missing `msm_ion.h` remains an explicit gap. A probe that cannot compile is a CI failure to diagnose, not evidence that the ABI matches. Keep secure ION/QTEE and legacy vendor allocation paths disabled until the exact ROM userspace contract and target allocator implementation are reconciled.


## Compiled ARM32/ARM64 ION ABI comparison — CI PASS

KGSL/SDE audit [run 49654887737](https://github.com/synarwars/SynThink-5.10/actions/runs/49654887737) completed successfully. The gate now requires the ROM's legacy ioctl set and the donor's newer ioctl set to be present separately, plus the relevant structures; it no longer incorrectly requires the 5.4 donor to expose obsolete 4.9 ioctl names.

| Probe | ROM 4.9.337 | Beryllium donor 5.4.302 |
|---|---:|---:|
| ARM32 sizeof(ion_allocation_data) | 20 | 24 |
| ARM64 sizeof(ion_allocation_data) | 32 | 24 |
| ARM32 sizeof(ion_prefetch_data) | 16 | 24 |
| ARM64 sizeof(ion_prefetch_data) | 32 | 24 |
| ARM32 ION_IOC_ALLOC | 3222554880 | 3222817024 |
| ARM64 ION_IOC_ALLOC | 3223341312 | 3222817024 |

The ROM exposes legacy ION_IOC_FREE, MAP, SHARE, IMPORT, CUSTOM and SYNC, plus Qualcomm MSM cache/prefetch/drain ioctl operations. The 5.4 donor instead exposes ION_IOC_ALLOC, ION_IOC_HEAP_QUERY and ION_IOC_ABI_VERSION. The donor lacks the old ion_fd_data/ion_handle_data/ion_custom_data structures and the ROM's ION_FLAG_CACHED_NEEDS_SYNC semantics. The compiled comparison also records changed prefetch structure offsets and ioctl encodings.

**Conclusion:** this is a confirmed ABI incompatibility, not a theoretical risk. The existing 4.9 vendor userspace cannot be pointed at the 5.4/5.10 generic ION UAPI without a compatibility implementation. Preserve the legacy ioctl numbers, structure layouts, heap IDs, cache maintenance and import/export semantics. Do not fake-success unsupported ioctls, and do not enable secure/QTEE paths until their real providers are implemented. This compile audit still does not prove proprietary vendor call-site behavior or runtime allocator correctness.
