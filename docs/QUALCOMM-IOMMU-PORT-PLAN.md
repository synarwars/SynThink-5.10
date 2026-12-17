# Qualcomm IOMMU / KGSL port plan — SynThinkV1

## Source pins

- Target kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`, branch `beryllium-android-5.10`.
- Qualcomm behavior reference: `LineageOS/android_kernel_xiaomi_sdm845@b6fde6a2f450b5bac9a3db05b3cae3aa835be608`, branch `lineage-22.2`.
- Donor GPU driver: user-supplied `rebaseexp.zip`, currently staged and byte-parity checked at 105 files.

## What the latest compiler proved

Build #522 reaches `drivers/gpu/msm/kgsl_iommu.c` and fails because the donor expects Qualcomm-specific IOMMU extensions not provided by the target's generic 5.10 SMMU provider. Missing compile contracts include:
- Fault status bits: translation, permission, external and transaction-stalled.
- Domain attributes: context bank, LLC NWA, upstream hint, split tables, process ID, TTBR0 and CONTEXTIDR.
- SCM aperture entry point: `qcom_scm_kgsl_set_smmu_aperture()`.

## Reference behavior (4.9-derived Beryllium tree)

The pinned LineageOS reference defines the fault flags and vendor domain attributes in `include/linux/iommu.h`. Its `drivers/iommu/arm-smmu.c` implements real domain get/set operations:
- Context-bank index is returned from the allocated SMMU context-bank configuration and is invalid before attach.
- TTBR0 is read from the active page-table configuration and includes ASID bits when the context is stage-1.
- CONTEXTIDR and PROCID use the allocated/configured process identifier.
- LLC NWA and upstream-hint are not just metadata: the SMMU page-table allocation path consumes them to select Qualcomm IO-pgtable quirks.
- The KGSL aperture call is a secure monitor operation (MP service, command 0x1B), passing context-bank and aperture register information. The legacy source uses an SCM descriptor, not an empty success return.

## Why the 5.10 port is not a header-only patch

The target uses `drivers/iommu/arm/arm-smmu/arm-smmu.c`, a smaller generic `struct arm_smmu_domain`, and only generic unmanaged nesting / DMA flush-queue domain attributes. The Qualcomm-specific provider state and page-table quirks are absent. Merely declaring enum names would compile the donor call sites without implementing their hardware behavior. A no-op SCM function could incorrectly let KGSL continue without programming the secure aperture.

## Required implementation sequence

1. Extend the 5.10 IOMMU contract with Qualcomm fault and domain attributes, preserving existing enum values and generic API behavior.
2. Add provider-owned state for Qualcomm domain attributes with lifecycle rules: set-only-before-attach where required; readback only after context bank/page table is initialized.
3. Port context-bank allocation/readback and TTBR0/ASID/CONTEXTIDR semantics to the actual 5.10 provider structs and attach lifecycle.
4. Port Qualcomm IO-pgtable quirks for LLC NWA/upstream hint/split tables and validate the resulting page-table format against SDM845 hardware expectations.
5. Port the MP SCM aperture operation through the target's modern `qcom_scm_desc` interface; preserve command ID, argument encoding, return status and availability checks.
6. Map SMMU fault status to the 5.10 fault-reporting contract without losing transaction-stall/resume behavior.
7. Compile provider + KGSL, resolve link/config dependencies, audit DTB and firmware closure, then perform handset tests. Keep KGSL experimental until all gates pass.

## Explicit safety rule

Do not add enum-only shims, dummy fault bits, empty callbacks, or SCM functions that return success without making the secure call. Keep the KGSL experimental build blocked until the provider semantics are implemented and tested.

## Reference links

- [Pinned Beryllium 4.9-derived kernel reference](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/b6fde6a2f450b5bac9a3db05b3cae3aa835be608)
- [Reference ARM SMMU implementation](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/b6fde6a2f450b5bac9a3db05b3cae3aa835be608/drivers/iommu/arm-smmu.c)
- [Reference IOMMU contract](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/b6fde6a2f450b5bac9a3db05b3cae3aa835be608/include/linux/iommu.h)
- [Reference KGSL IOMMU implementation](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/b6fde6a2f450b5bac9a3db05b3cae3aa835be608/drivers/gpu/msm/kgsl_iommu.c)
- [Target 5.10 ARM SMMU provider](https://github.com/pundiramit/linux/tree/8675b51ec28a3feafed4e230dd9f62f11b3d8903/drivers/iommu/arm/arm-smmu)

