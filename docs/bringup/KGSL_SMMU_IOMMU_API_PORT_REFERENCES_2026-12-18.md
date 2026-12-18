# KGSL SMMU/IOMMU + SCM API port references — 2026-12-18

## Current target gap

Pinned target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`, Linux 5.10.3.

- Target SMMU is split under `drivers/iommu/arm/arm-smmu/`.
- Target `include/linux/iommu.h` exposes only generic `enum iommu_attr` values including NESTING and DMA flush-queue; it does not define the Qualcomm KGSL context-bank, TTBR0, CONTEXTIDR, PROCID, LLC NWA, upstream-hint or split-table attributes used by the staged donor.
- Target `arm_smmu_domain_get_attr/set_attr` handles only generic nesting and DMA flush queue for the relevant domain types.
- Target IOMMU fault reasons do not expose the downstream Qualcomm translation/permission/external/transaction-stalled flags used by the donor.
- Target `qcom_scm.c` / `include/linux/qcom_scm.h` do not expose `qcom_scm_kgsl_set_smmu_aperture()` or its availability probe.
- Therefore adding enum values alone is insufficient. The attributes affect SMMU context-bank allocation, TTBR/ASID programming, page-table format, IOVA high bits and io-pgtable quirks.

## Pinned donor references

### Linux 5.10 Qualcomm SMMU implementation

- Repository: https://github.com/Pzqqt/android_kernel_xiaomi_marble
- Commit: `55417003ac8b26c09738da5585035a4a72f0e785`
- Kernel: Linux 5.10.276.
- Relevant files:
  - `drivers/iommu/arm/arm-smmu/arm-smmu.c` — Qualcomm SMMU fault reasons, context-bank/LLC/upstream-hint behavior.
  - `drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c` — Qualcomm-specific SMMU implementation hooks.
  - `include/linux/qcom-iommu-util.h` — extended domain attributes, vendor fault flags and IOMMU transaction flags.
  - `drivers/iommu/io-pgtable-arm.c` — page-table quirk handling must be reconciled with the extended attributes.
- This is a useful same-kernel-family reference, but its SoC is not Beryllium/SDM845. Port only verified semantics and required pieces.

### SDM845 Qualcomm KGSL/SMMU reference

- Repository: https://github.com/kerneltoast/android_kernel_google_floral
- Commit: `15240ce20cf0682726e4a99fdf7a993200220b82`
- Kernel: Linux 4.14.212, Pixel 3 / SDM845 family.
- Relevant files:
  - `drivers/iommu/arm-smmu.c`
  - `include/linux/iommu.h`
  - `drivers/gpu/msm/kgsl_iommu.c`
- It demonstrates the SDM845-era semantics for context-bank selection, TTBR0/CONTEXTIDR/PROCID and cache-policy attributes. It is older than target 5.10 and cannot be copied wholesale.

### Qualcomm SCM aperture call reference

- Repository: https://github.com/MotorolaMobilityLLC/kernel-msm
- Commit: `0450c5076a8ec9415a10888c8c183ef6ff5f91b8`
- Relevant files: `drivers/firmware/qcom_scm.c`, `include/linux/qcom_scm.h`.
- Provides the SCM MP service call pattern for KGSL SMMU aperture setup, including a runtime call-availability probe.
- The firmware command/service and aperture register must be verified against SDM845 secure firmware. Never assume a newer SoC's firmware command is supported on Beryllium.

## Required port sequence

1. Extract the exact `kgsl_iommu.c` call sites from the staged rebaseexp archive and classify every required domain attribute and fault flag by type, read/write semantics and call order.
2. Port the minimal required Qualcomm domain-attribute ABI into Linux 5.10 without colliding with generic enum values. Prefer the target tree's extension strategy and preserve ABI expectations.
3. Implement each attribute in the SMMU domain get/set paths with correct locking, attachment-state checks and context-bank ownership. No enum-only definitions.
4. Port required io-pgtable quirks for LLC NWA/upstream hint and split-table behavior only if the Beryllium KGSL call sites request them; verify that the target io-pgtable implementation actually consumes each flag.
5. Implement fault-reason translation with correct Qualcomm bit semantics and Linux 5.10 fault handler behavior, including stalled-transaction handling/recovery.
6. Port SCM aperture support only with the availability probe and a verified SDM845-compatible command contract. If firmware does not advertise the feature, KGSL must take a supported non-secure path or fail initialization cleanly.
7. Compile/link the isolated KGSL lane, inspect unresolved symbols and Kconfig, then validate firmware/PIL/SSR order and physical Adreno 630 rendering, context switching, memory mapping, suspend/resume and thermal behavior.

## Release rule

Keep `CONFIG_QCOM_KGSL=n` in the production lane until the entire SMMU/IOMMU + io-pgtable + SCM contract is implemented and verified. Do not add empty compatibility stubs, silently ignore failed attributes, or ship an experimental `msm_kgsl.ko` in the stable AnyKernel ZIP.

## Additional contract details

The pinned 5.10.276 `qcom-iommu-util.h` defines Qualcomm attributes in an extended range beginning at `DOMAIN_ATTR_MAX + 16`, rather than reusing generic enum slots. It also defines vendor fault flags for translation, permission, external and transaction-stalled faults, plus cache-policy flags. This is an ABI contract between KGSL, the SMMU driver and io-pgtable; the numeric range and each semantic effect must be preserved.

The same 5.10.276 SCM implementation uses MP service `0x0c`, command `0x1b`, and a CP aperture register field. These constants are donor evidence only. The inspected Beryllium 4.9.337 source does not expose this KGSL aperture helper, and secure-firmware feature availability on POCO F1 has not been confirmed. The port must query the secure monitor's call-availability interface and must not assume the command exists on SDM845.


The pinned 5.10.3 target `struct arm_smmu_domain` contains a context-bank index and ASID in `struct arm_smmu_cfg`, but no Qualcomm `procid` field or extended domain attribute state. The SDM845 4.14 and Qualcomm 5.10.276 donors carry additional domain state and checks. A correct port must add/manage that state in domain init/destroy, attach/detach, context-bank allocation and page-table setup; returning a fabricated zero for missing attributes would silently break per-process page tables.
