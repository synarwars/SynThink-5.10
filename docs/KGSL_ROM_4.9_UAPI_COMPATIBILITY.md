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
