# Donor source inspection — 2026-12-16

- Source intake artifact: `complete-source-intake-linux-5.10.zip`
- Artifact SHA-256: `68259f893b4f3e496aa569faec0c1942f8706c818d72d02917e75b6750066292`
- Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)
- Akedore donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed` (Linux 5.4.302)
- Supplied archives verified against the SHA-256 values in `SOURCE_MANIFEST.md`.

## Supplied archive comparison

- `hydra5.4.zip`: 1,131 ZIP entries
- `rebaseexp.zip`: 1,131 ZIP entries
- Shared paths: 825
- Paths unique to each archive: 306 each
- Shared paths with different content: 23
- `rebaseexp.zip` `gpu-msm/` subtree: 106 entries

The archives are not interchangeable and must not be overlaid blindly.
The user's compatibility statement is recorded in the repo manifest:
`rebaseexp` is the booting reference for the user's Linux 4.9 ROM; `hydra5.4`
is an additional implementation reference.

## KGSL blocker confirmed

The pinned Linux 5.10.3 target has DRM/MSM but no `drivers/gpu/msm` KGSL core.
It also lacks `include/linux/msm_kgsl.h` and `include/uapi/linux/msm_kgsl.h`.
The Akedore 5.4 KGSL source references 12 kernel headers absent at their
expected paths in the 5.10.3 target, including KGSL UAPI, QTEE shared memory,
QCOM minidump, subsystem restart, secure buffer, and MSM performance headers.

Therefore, copying the 5.4 KGSL subtree and enabling `CONFIG_QCOM_KGSL` would
be an unverified cross-version port and risks breaking the kernel build or
GPU initialization. The 5.10.246 KGSL donor should be reconciled first,
using `rebaseexp` for the known 4.9 ROM hardware/ABI behavior.

## Status boundary

Source intake and donor comparison are complete. KGSL, camera/ISP, VIDC,
display/panel, charger, USB/DRD, and full ROM boot integration are not yet
implemented or proven by this inspection. A successful build is not a boot
test; physical POCO F1 testing is still required.
