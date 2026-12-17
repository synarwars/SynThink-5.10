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


## 2026-12-18 pinned Linux 5.10 Qualcomm donor audit

A more appropriate downstream implementation source has now been identified and pinned for *audit only*: `facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`. It is a Linux 5.10 downstream tree and contains the complete Qualcomm SMMU and io-pgtable implementation missing from the pinned generic target. This is a materially better semantic port reference than copying a 4.9 `arm-smmu.c` wholesale.

Exact file-size comparison from the pinned source retrieval:

| File | Qualcomm 5.10 donor | SynThink target |
|---|---:|---:|
| `drivers/iommu/arm/arm-smmu/arm-smmu.c` | 119,607 bytes | 65,491 bytes |
| `drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c` | 70,366 bytes | 7,312 bytes |
| `drivers/iommu/qcom-io-pgtable-arm.c` | 47,076 bytes | 194 bytes |
| `drivers/firmware/qcom_scm.c` | 76,543 bytes | 33,014 bytes |
| `include/linux/iommu.h` | 35,080 bytes | 33,691 bytes |
| `include/linux/qcom_scm.h` | 20,826 bytes | 6,408 bytes |

This confirms that the target is missing more than identifiers: the Qualcomm SMMU implementation, Qualcomm ARM-LPAE page-table allocator/quirks, and SCM aperture operation have substantial provider-side code. The downstream SMMU has real fault reason decoding, context-bank/TTBR0/CONTEXTIDR/PROCID handling, LLC-NWA/upstream-hint table attributes, and the matching Qualcomm-specific SMMU implementation hooks.

The donor SCM aperture call is not a generic placeholder. It performs an availability check for the MP service command, then invokes `QCOM_SCM_SVC_MP / QCOM_SCM_MP_CP_SMMU_APERTURE_ID` with SIP ownership and the context-bank aperture register encoding plus three `0xffffffff` arguments. Preserve that exact ABI and error propagation if it is ported; do not infer that a different SCM ABI is interchangeable.

A new audit tool `tools/kgsl-510-donor/audit-qualcomm-smmu.py` inventories the six files, required symbols, file sizes and aggregate hashes. The donor comparison workflow now sparse-checks `drivers/iommu` and `drivers/firmware` for both source trees and runs this audit. This deliberately does not copy donor files or claim a successful port.

### Required port strategy

1. Use the pinned Linux 5.10 downstream SMMU and io-pgtable as the primary implementation reference; compare every target API and Kconfig dependency.
2. Port `arm-smmu.c`, `arm-smmu-qcom.c`, `qcom-io-pgtable-arm.c`, and their headers as a coordinated unit. Review all changed structures, locking, runtime PM, page-table memory ownership, DMA API, IOVA, fault retry, and secure/non-secure mapping paths.
3. Port the SCM aperture availability and invocation code into the target `drivers/firmware/qcom_scm.c` and `include/linux/qcom_scm.h`, including MP service constants and secure monitor return semantics.
4. Reconcile Kconfig/Makefile and target-version helpers before enabling any option. Compile the complete provider and KGSL; run link/modpost and unresolved-symbol audits.
5. Only after static and runtime validation on Beryllium should the KGSL overlay and KGSL-enabled image be selected for release.

The 4.9-derived LineageOS SDM845 reference remains useful to check Beryllium-specific behavior, but the pinned downstream 5.10 donor is the primary compatibility base. No code from either reference has yet been installed into the target provider.

### 2026-12-18 automated donor audit refinement

- Donor audit run #6 (`50185582234`) reached the new SMMU/SCM audit and confirmed that the target checkout has no usable `drivers/iommu/qcom-io-pgtable-arm.c` implementation (the donor has a 47 KB Qualcomm implementation). The initial audit script treated this expected absence as an infrastructure error; it has been corrected to report absent target files as a porting gap rather than abort.
- Audit run #7 (`50185727665`) is queued for commit `acff4ff5a7c919c4ba4f82a465a44f545bbbe957` and will verify the corrected report. The audit remains separate from the main kernel build.


### 2026-12-18 audit run #7 — important donor gap

- Corrected donor audit run #7 (`50185727665`) completed successfully and uploaded artifact `17175728392`. This validates the source inventory workflow, not a kernel build.
- The report confirms the pinned Linux 5.10 donor supplies only part of the exact RebaseExp KGSL contract. It has the four IOMMU fault reason flags, context-bank attribute, LLC-NWA/upstream-hint attributes, SCM aperture API, and Qualcomm io-pgtable quirks.
- The donor does **not** provide `DOMAIN_ATTR_SPLIT_TABLES`, `DOMAIN_ATTR_PROCID`, `DOMAIN_ATTR_TTBR0`, or `DOMAIN_ATTR_CONTEXTIDR` in the audited files. The target also lacks those APIs. These four must be ported from the Beryllium Qualcomm reference (or another exact implementation) with provider semantics, not just enum names.
- The target has no usable `drivers/iommu/qcom-io-pgtable-arm.c` file at all, while the donor contains a 47,076-byte implementation.
- A follow-up audit-tool update now reports both donor-missing and target-missing compile-contract symbols. Run #8 (`50185939485`) is queued to validate this more complete report.


### 2026-12-18 audit run #8 — verified compile-contract coverage

- Revised donor audit run #8 (`50185939485`) completed successfully and uploaded artifact `17175513823`.
- The expanded coverage table confirms **16** RebaseExp KGSL contract symbols are absent from the target. Of these, **12** are present in the pinned Linux 5.10 donor and **4** are absent even from that donor: `DOMAIN_ATTR_SPLIT_TABLES`, `DOMAIN_ATTR_PROCID`, `DOMAIN_ATTR_TTBR0`, and `DOMAIN_ATTR_CONTEXTIDR`.
- The target also has no usable `drivers/iommu/qcom-io-pgtable-arm.c`; the donor's implementation is 47,076 bytes. The donor is therefore a useful 5.10 baseline for the provider, but it is not a complete drop-in source for the RebaseExp KGSL contract.
- Next implementation work must combine the donor's 5.10 SMMU/io-pgtable/SCM code with a reviewed Beryllium Qualcomm implementation of the four missing domain attributes and any dependent SMMU state. Do not assume the 4.9 code is source-compatible with the 5.10 provider.
