# KGSL IOMMU / SCM Linux 5.10 port plan

Target: SynThinkV1, POCO F1 / SDM845, pinned kernel source `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`.

## Confirmed compile boundary

Build #522 (`50182169510`) reaches `drivers/gpu/msm/kgsl_iommu.c` and stops on the following downstream Qualcomm API contracts that do not exist in the pinned generic Linux 5.10.3 tree:

- IOMMU fault flags: `IOMMU_FAULT_TRANSLATION`, `IOMMU_FAULT_PERMISSION`, `IOMMU_FAULT_EXTERNAL`, `IOMMU_FAULT_TRANSACTION_STALLED`.
- IOMMU domain attributes: `DOMAIN_ATTR_CONTEXT_BANK`, `DOMAIN_ATTR_USE_LLC_NWA`, `DOMAIN_ATTR_USE_UPSTREAM_HINT`, `DOMAIN_ATTR_SPLIT_TABLES`, `DOMAIN_ATTR_PROCID`, `DOMAIN_ATTR_TTBR0`, `DOMAIN_ATTR_CONTEXTIDR`.
- Secure monitor entry point: `qcom_scm_kgsl_set_smmu_aperture()`.

The pinned generic `include/linux/iommu.h` has only generic fault read/write flags and generic attributes. The pinned `include/linux/qcom_scm.h` does not declare the KGSL aperture operation. Therefore this cannot be fixed safely by adding declarations or compatibility macros in KGSL alone.

## Required coordinated implementation

1. Choose and pin a Qualcomm downstream SMMU implementation compatible with the target kernel's ARM-SMMU version and device tree; do not transplant an unrelated newer implementation wholesale.
2. Port the Qualcomm fault-reason encoding through the SMMU fault callback, preserving read/write and all four reason bits.
3. Port domain attribute get/set behavior in the actual SMMU provider for context-bank index, TTBR0, CONTEXTIDR, process ID, split tables, LLC NWA and upstream hint. Validate attribute lifecycle before attach versus after attach and exact data widths.
4. Port SCM aperture availability and invocation using the matching Qualcomm SCM service ID/argument contract. Preserve secure-world error handling and retry behavior. Never replace with a no-op.
5. Port any required io-pgtable quirks and Qualcomm ARM-LPAE implementation that those attributes depend on.
6. Compile the IOMMU provider and KGSL translation units, then link the built-in kernel. Run static checks for unresolved downstream symbols and verify SMMU/SCM dependencies in Kconfig/DTB.
7. Only then enable KGSL in the release configuration. Keep the experimental KGSL profile out of the default installer until runtime GPU, firmware, GMU, power, IOMMU and suspend/resume tests pass on the handset.

## Reference sources (semantics only; pin and review before porting)

- Qualcomm Android kernel IOMMU header with fault bits and Qualcomm domain attributes: https://android.googlesource.com/kernel/msm/+/f955ff1e3a41f656f754fd41d09c422e3694a610/include/linux/iommu.h
- Qualcomm ARM-SMMU domain attribute get implementation: https://android.googlesource.com/kernel/msm/+/5b322f219f563570b5ea7679b63ec9a3e1c8804e/drivers/iommu/arm-smmu.c
- Qualcomm KGSL SMMU aperture caller: https://android.googlesource.com/kernel/msm/+/65d04cc74660aea96262de6b5197177750047a1d/drivers/gpu/msm/kgsl_iommu.c
- Qualcomm SCM public API declarations: https://android.googlesource.com/kernel/msm/+/09e6f5604512255af760fd9178bc110dd9425b47/include/linux/qcom_scm.h
- Qualcomm graphics driver reference showing fault reason handling: https://android.googlesource.com/kernel/msm-modules/graphics/+/refs/heads/android-msm-eos-5.15-android14-wear/kgsl_iommu.c

These references establish semantics and call patterns, not drop-in compatibility with the pinned target. Every change must be reviewed against the exact target SMMU, SCM, io-pgtable and SDM845 DTS implementation.

## Gate status

- [x] Exact #522 compiler errors captured from diagnostic artifact.
- [x] Target generic IOMMU and SCM header contracts inspected.
- [ ] Qualcomm SMMU provider port.
- [ ] Qualcomm SCM aperture service port.
- [ ] io-pgtable quirks and dependencies closed.
- [ ] KGSL compile and link pass.
- [ ] DTB/firmware/power integration validated.
- [ ] Physical Adreno 630 runtime and suspend/resume validated.
- [ ] Release kernel ZIP and checksum generated.
- [ ] Physical boot on ArrowOS Linux 4.9.337 validated.


## 2026-12-18 reference pin update

The additional Beryllium-specific behavior reference is pinned to `LineageOS/android_kernel_xiaomi_sdm845@b6fde6a2f450b5bac9a3db05b3cae3aa835be608` (`lineage-22.2`). It confirms the Qualcomm fault-bit and domain-attribute behavior and the MP SCM aperture call pattern. This 4.9-derived source is semantic reference only; it is not a compatible drop-in replacement for the 5.10 provider.

See [QUALCOMM-IOMMU-PORT-PLAN.md](QUALCOMM-IOMMU-PORT-PLAN.md) for the detailed target-vs-reference analysis and implementation sequence. Latest result remains Build #522 failure at `kgsl_iommu.o`; no kernel image or recovery ZIP was produced. The scheduled workflow is a build/diagnostic runner, not an autonomous source-code repair agent.
