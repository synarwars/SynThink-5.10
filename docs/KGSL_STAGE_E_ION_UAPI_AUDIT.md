# KGSL Stage E — ION UAPI, legacy ABI, heap IDs and CP_PIXEL audit

Date: 2026-12-16  
Target kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)  
Beryllium donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed` (Linux 5.4.302)  
ROM/vendor reference still required: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.

## Verdict

**Stage E: source comparison complete; ION/KGSL integration remains BLOCKED. No kernel code, Kconfig, Kbuild or DTS was changed in this stage.**

The target already contains the generic Linux 5.10 ION core and generic UAPI. Its `include/uapi/linux/ion.h` is byte-identical to the donor's generic UAPI (blob `371e44662755322ca39e74c47e8882c6099d241f`). This is useful but insufficient for the Android 4.9 vendor ABI and the Beryllium KGSL donor.

The donor adds Qualcomm MSM ION ABI that is absent from the target:
- `include/uapi/linux/msm_ion.h` — blob `e68fc55405671e76fd35a28f8ef32ba3f72bea71`.
- `include/uapi/linux/msm_ion_ids.h` — blob `619e7b671b1fb367dd5b154378f2f0092df83155`.
- `drivers/staging/android/ion/compat_ion.c` — blob `6367b76e1b898763933695ec87b47a699f2ebab9`.
- `drivers/staging/android/ion/ion_legacy.h` — blob `f2fea9e0f1fa9c8a2bf4b9b96ffa41e53affa8e1`.
- Donor `drivers/staging/android/ion/Kconfig` adds `CONFIG_ION_LEGACY`; donor Makefile builds `compat_ion.o` only for that option.

The target tree has no `msm_ion.h`, no `msm_ion_ids.h`, no `compat_ion.c/.h`, no `ion_legacy.h`, and no `CONFIG_ION_LEGACY`. Target `drivers/staging/android/ion/ion.c` exposes the newer allocation/query/version ioctl set and wires `compat_ptr_ioctl`; that does not implement the old pre-4.12 handle-based allocation/free/share/map/import ABI. Donor compatibility code translates old 32-bit allocation and handle structures and forwards supported modern ioctls. A generic compat pointer handler is not a substitute for this translation.

## ABI details that must be preserved

The donor's MSM UAPI adds:
- `TARGET_ION_ABI_VERSION 3`.
- MSM heap type namespace beginning at 16, including secure DMA, system secure, HYP CMA, MSM carveout, secure carveout and MSM system heap types.
- Vendor flags: `ION_FLAG_CP_PIXEL = BIT(19)`; the content-protection flag mask is `0x6FFE8000`; secure allocation marker is `BIT(31)`; plus camera, bitstream, touch, non-pixel, secure-display, app and VM-sharing flags.
- MSM ioctl magic `'M'`, including prefetch and drain commands.
- Legacy Beryllium heap masks documented in donor IDs: display BIT(3), CP-MM BIT(8), secure BIT(9), secure-display BIT(10), SPSS BIT(13), secure-carveout BIT(14), TUI carveout BIT(16), audio carveout BIT(17), QSECOM-TA BIT(19), camera BIT(20), ADSP BIT(22), system BIT(25), user-contiguous BIT(26), QSECOM BIT(27), audio BIT(28). The donor explicitly labels these as Beryllium legacy IDs to keep old vendor blobs working.

The KGSL donor shared-memory path consumes the Qualcomm ION flags and heap semantics, including CP_PIXEL for protected buffers. These are not cosmetic constants: they select memory ownership, heap selection, cache behavior and secure allocation policy. Do not add only the missing header or map the flags to generic ION flags.

## Required implementation gates

1. Compare every Beryllium 4.9 ROM/vendor userspace and DT heap ID against the donor IDs before adopting them. The donor's comment is strong board-specific evidence, but not proof of the exact ROM build's heap map.
2. Port the complete legacy ABI path as a reviewed unit: `ion_legacy.h`, `compat_ion.h/.c`, Kconfig, Makefile wiring, ioctl dispatch and 32-bit compat behavior. Verify exact ioctl numbers, encoded sizes, struct alignment and behavior with both 64-bit and 32-bit probes.
3. Port Qualcomm MSM ION heap provider only after its dependencies and the Beryllium reserved-memory DT are mapped. This includes heap type creation, CMA/carveout/system-secure heaps, reserved-memory ownership and DMA-BUF attachment/synchronization behavior.
4. Port secure allocation semantics only together with the Stage D SCM/HYP ownership design. CP_PIXEL must fail closed if secure assignment is unavailable; never return ordinary unprotected memory as a successful secure allocation.
5. Validate KGSL's import/export, DMA-BUF attachment, cache maintenance, mmap, and 32-bit ioctl behavior against the actual ROM userspace. Preserve vendor ioctl ABI; do not replace ION with DMA-BUF heaps as a presumed drop-in.
6. Keep `CONFIG_ION` distinct from the vendor extension and legacy ABI options. Do not enable an incomplete MSM heap driver merely to make KGSL compile.

## Source-level evidence

| Item | Target Linux 5.10.3 | Beryllium Linux 5.4.302 donor |
|---|---|---|
| Generic ION UAPI | Present; blob `371e44662755322ca39e74c47e8882c6099d241f` | Present; same blob |
| Generic ION core | Present; `ion.c` blob `268c4610c25a4e51bc6c290fb092e7343df992bd` | Present |
| MSM ION UAPI | Absent (404 at both target paths) | Present; two headers above |
| Legacy v1 ABI | No `CONFIG_ION_LEGACY` / compatibility source | Present; `CONFIG_ION_LEGACY` and compat translation |
| MSM heap provider | Absent | Present under `drivers/staging/android/ion/heaps/` |
| KGSL consumer | No KGSL driver in target | KGSL shared memory consumes legacy/vendor ION contracts |

## What passed and what did not

- [x] Exact pinned target and donor trees inspected.
- [x] Generic ION UAPI identity verified by identical blob SHA.
- [x] Missing Qualcomm MSM headers and legacy compatibility files confirmed in target.
- [x] Donor Beryllium heap-ID and CP_PIXEL definitions captured.
- [x] Legacy compat implementation and Kconfig/Kbuild split inspected.
- [ ] 32-bit/64-bit ABI probe against actual Arrosos13 userspace.
- [ ] Confirm exact heap IDs and secure-memory DT regions against the target ROM/vendor image.
- [ ] Port and compile MSM ION provider/legacy ABI.
- [ ] KGSL import/export and protected-buffer runtime tests.
- [ ] Physical device validation.

## Decision

Do not import Stage E as a blind file copy. The next safe work item is Stage F: map SMMU/IOMMU domains, context banks, page tables, fault handling, DMA-BUF attachment lifecycle and KGSL address-space expectations. Stage E remains a hard prerequisite before KGSL can be considered integration-ready.
