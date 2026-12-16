# Secure-buffer / Qualcomm SCM region-assignment compatibility audit

Last updated: 2026-12-16

## Scope and pinned source baselines

- Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- Device-specific donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed` (Beryllium Linux 5.4.302).
- ROM baseline: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66` (Beryllium Linux 4.9.337).
- Related KGSL provider matrix: `docs/KGSL_STAGE_B_PROVIDER_AUDIT.md`.

## Target-side APIs confirmed

Target 5.10.3 provides:

- `include/linux/qcom_scm.h`: `struct qcom_scm_vmperm`, VMID and permission constants, and `qcom_scm_assign_mem(phys_addr_t mem_addr, size_t mem_sz, unsigned int *src, const struct qcom_scm_vmperm *newvm, unsigned int dest_cnt)`.
- `drivers/firmware/qcom_scm.c`: the implementation allocates one coherent descriptor block, expands the source VMID bitmask into a VMID array, describes exactly one contiguous `mem_addr/mem_sz` region, builds destination permission records and invokes the internal SCM assignment call. On success it updates the caller's source VMID bitmask.
- `qcom_scm_pas_init_image()`, `qcom_scm_pas_mem_setup()`, `qcom_scm_pas_auth_and_reset()` and `qcom_scm_pas_shutdown()` are also exposed for firmware loading; these are separate from secure-buffer assignment.

The target does **not** expose `qcom_scm_assign_mem_regions()` or the donor's `struct qcom_scm_mem_map_info` / `qcom_scm_current_perm_info` interface to clients.

## Donor secure-buffer behavior

The Beryllium 5.4 donor adds:

- `include/soc/qcom/secure_buffer.h` with VMID values including CP_PIXEL, CP_NON_PIXEL, CP_CAMERA, CP_SEC_DISPLAY, ADSP/CDSP and WLAN clients; permission constants; and `hyp_assign_table()`, `hyp_assign_phys()`, `msm_secure_vmid_to_string()`, `msm_secure_get_vmid_perms()` and `page_accessible()`.
- `drivers/soc/qcom/secure_buffer.c`, wired by `CONFIG_QCOM_SECURE_BUFFER` and `secure_buffer.o`.
- A platform driver matching `qcom,secure-buffer` and obtaining its DMA device from the platform device.
- SG-table assignment with source/destination descriptor buffers mapped for DMA, destination VMID permission construction, and batched memory-region assignment through `qcom_scm_assign_mem_regions()`.
- Batching over SG entries (bounded by `BATCH_MAX_SECTIONS` and `BATCH_MAX_SIZE`), not a single contiguous physical interval.
- Page accessibility bookkeeping using `SECURE_PAGE_MAGIC = 0xEEEEEEEE` stored in `page_private`, with `page_accessible(pfn)` checking that marker.
- Error handling that treats `-EADDRNOTAVAIL` as potentially unusable memory; clients must not continue accessing pages after an ownership-transfer failure.

The donor SCM source implements and exports `qcom_scm_assign_mem_regions()`, which accepts an array of region descriptors plus source VMID and destination permission buffers. It forwards the physical addresses and sizes of those caller-prepared buffers to the internal SCM assignment primitive. The donor secure-buffer caller performs DMA mapping and cache-alignment preparation around that call.

## API incompatibility — no direct wrapper

| Concern | Target 5.10.3 | Donor 5.4.302 |
|---|---|---|
| Region shape | One contiguous physical range per call | SG table with multiple regions |
| Source VMIDs | Bitmask expanded internally | Explicit VMID array |
| Destination permissions | `qcom_scm_vmperm[]` | `qcom_scm_current_perm_info[]` records |
| SCM descriptor preparation | Internal coherent descriptor block | Caller-prepared, DMA-mapped region/source/destination buffers |
| Batch support | No exposed region-array API | Explicit batched region assignment |
| Page access state | No matching secure-page provider established | `page_private` sentinel plus `page_accessible()` |

A loop around target `qcom_scm_assign_mem()` is **not** an approved substitute. It would need to preserve the exact SG segment boundaries, source-owner transitions, cache maintenance, DMA address semantics, partial-batch failure behavior, rollback policy and page accessibility state. A partial transfer can leave a subset of memory assigned away from HLOS; returning a generic error without tracking which regions moved is unsafe.

Likewise, `qcom_scm_assign_mem()` is not equivalent to donor `hyp_assign_table()`. Do not add a header-only compatibility shim, fake success implementation, or silently map SG tables to one guessed contiguous range.

## Device-tree and board evidence

- Donor Beryllium 5.4 `sdm845.dtsi` contains a platform node with `compatible = "qcom,secure-buffer"`; it also contains a `qtee_shmbridge` node.
- The pinned target 5.10.3 generic SDM845 DTSI and pinned ROM 4.9.337 generic SDM845 DTSI do not contain `qcom,secure-buffer`.
- This does not prove that no downstream board overlay or firmware path requests secure allocations. The exact ROM DTB/DTBO and vendor GPU/camera/display userspace must be checked before choosing whether secure buffers are mandatory for the first KGSL/display path.
- QTEE shared-memory bridge is a separate API and must not be conflated with secure-buffer ownership assignment. The donor's bridge code has its own SCM, ION and TEE dependencies; it is not part of the minimal secure-buffer port by default.

## Required implementation gates

1. Inventory every donor callsite of `hyp_assign_table()`, `hyp_assign_phys()`, `page_accessible()` and the secure-buffer VMID/perms helpers in KGSL, ION, camera, display and memory-management code.
2. Inspect the exact Arrosos13 boot DTB/DTBO and vendor firmware to confirm the AOP/TrustZone ownership protocol, secure carveouts and required VMID/permission matrix.
3. Decide whether to backport `qcom_scm_assign_mem_regions()` plus the secure-buffer provider as a coherent API, or design a target-native SG implementation with identical semantics. Do not implement until the SCM argument layout, DMA mapping and cache-alignment requirements are reviewed.
4. Define partial-batch failure and memory ownership recovery semantics. Preserve the donor's “memory may no longer be accessible” contract.
5. Audit all `page_private` users and page accessibility hooks before adding the sentinel. Add locking/ordering if required by the actual MM callsites.
6. Add Kconfig/Kbuild and the exact DT platform node only after device-tree/firmware evidence confirms the provider is required and correctly described.
7. Build the provider in isolation with `W=1`, test success/failure injection where possible, then integrate KGSL protected allocations. Validate protected-content paths on hardware.

## Current result

**Audit complete; implementation NOT STARTED; protected GPU memory NOT supported/verified.**

- No secure-buffer source/header/Kconfig/Makefile changes have been applied to the target.
- No SCM API stub or wrapper has been added.
- No secure-buffer DT node has been added to the target.
- No KGSL secure allocation is claimed to work.
- No physical device has been flashed or tested.


## Stage D exact source comparison — 2026-12-16

- Target 5.10.3 header blob `0165824c5128bb53d59d56ac10e6b77f350b9b75`; SCM implementation blob `6f431b73e617d8a6446b94af7dc77f1bc8082790`.
- Donor 5.4 header blob `5b292531dd2f20f8e18cb769f83f9c8939b28214`; SCM implementation blob `96b71bc4cd990f11cfc01ce71952f860f4b049c9`.
- Target `qcom_scm_assign_mem()` serializes one contiguous address/size descriptor and destination permissions into a coherent allocation. Donor adds `qcom_scm_assign_mem_regions()` for caller-prepared arrays of SG regions/source VMIDs/destination permissions.
- Donor KGSL `kgsl_sharedmem.c` calls `hyp_assign_table()` for `VMID_CP_PIXEL` protected memory. Donor secure-buffer batches SG sections (up to 32 entries / 2 MiB), DMA maps descriptor buffers and sets `SECURE_PAGE_MAGIC` page-private state after successful ownership transfer.
- A loop around target contiguous `qcom_scm_assign_mem()` is not equivalent. Partial batch failure can leave ownership split between HLOS and secure VMIDs; cache/DMA alignment, rollback and page-accessibility semantics must be preserved.
- Decision: no wrapper, fake success stub, or secure-buffer DT node. Stage D audit is complete; implementation remains blocked pending firmware/DT requirement proof and a reviewed region-array SCM port design.
- Detailed report: `docs/KGSL_STAGE_D_SECURE_BUFFER_AUDIT.md`.
