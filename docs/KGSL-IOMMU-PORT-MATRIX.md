# KGSL / Qualcomm SMMU provider port matrix

Target kernel: SynThinkV1 Linux 5.10.246, pinned target tree pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903.

Device contract: POCO F1 / Beryllium, SDM845, Adreno 630; intended Android ROM/vendor baseline uses Linux 4.9.337. A 5.10 build must preserve the vendor-facing SMMU, KGSL, firmware, memory and DT contracts; kernel version alone does not establish compatibility.

## Evidence from CI

- Main kernel build #522 (50182169510) reached Clang and failed in drivers/gpu/msm/kgsl_iommu.c with 20 compiler errors. It did not produce Image.gz or reach recovery ZIP validation.
- Donor audit #8 (50185939485) passed. It compared the pinned Linux 5.10.246 donor facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f against the pinned target.
- KGSL donor inventory: 135 C/header/assembly files, 75 Makefile object references, 19 Adreno 6xx-named files. Recursive scan: 157 include-bearing files, 22 donor external headers absent from target, 62 internal KGSL headers.
- Provider comparison: ARM-SMMU core 119,607 bytes donor vs 65,491 target; Qualcomm glue 70,366 vs 7,312; ARM-SMMU header 22,036 vs 15,506; Qualcomm io-pgtable 47,076 vs absent; SCM implementation 76,543 vs 33,014; IOMMU header 35,080 vs 33,691; SCM header 20,826 vs 6,408. These size deltas indicate substantial downstream behavior, not a safe file copy.

## Missing KGSL-to-IOMMU contract

| Contract | In 5.10 donor | In target | Required implementation |
|---|---:|---:|---|
| IOMMU_FAULT_TRANSLATION, PERMISSION, EXTERNAL, TRANSACTION_STALLED | Yes | No | Decode ARM SMMU FSR/FSYNR0 and propagate fault reasons accurately. |
| DOMAIN_ATTR_CONTEXT_BANK | Yes | No | Read/assign a valid context-bank index with attach-state and ownership checks. |
| DOMAIN_ATTR_USE_LLC_NWA, USE_UPSTREAM_HINT | Yes | No | Persist domain policy and select matching ARM-LPAE TCR attributes. |
| qcom_scm_kgsl_set_smmu_aperture_available, qcom_scm_kgsl_set_smmu_aperture, QCOM_SCM_MP_CP_SMMU_APERTURE_ID | Yes | No | Implement real SCM availability and secure monitor call contract. |
| IO_PGTABLE_QUIRK_QCOM_USE_UPSTREAM_HINT, IO_PGTABLE_QUIRK_QCOM_USE_LLC_NWA | Yes | No | Implement matching page-table TCR behavior and wire it through provider config. |
| DOMAIN_ATTR_SPLIT_TABLES | No | No | Implement split LPAE tables, TTBR1 programming and domain geometry. |
| DOMAIN_ATTR_PROCID | No | No | Store process/context ID before attach; reject mutation after attach. |
| DOMAIN_ATTR_TTBR0 | No | No | Return actual stage-1 TTBR0 with ASID encoding where required. |
| DOMAIN_ATTR_CONTEXTIDR | No | No | Return attached context's programmed process ID. |

## Semantics traced from references

### Split tables / TTBR1

DOMAIN_ATTR_SPLIT_TABLES is not just an enum. The ARM-SMMU implementation must choose a split page-table format (ARM_64_LPAE_SPLIT_S1 in the cited series), prepare TTBR0/TTBR1 consistently, program the context-bank registers and update the domain aperture/geometry. The Adreno use case keeps global buffers in TTBR1 and per-process tables in TTBR0; the exact TTBR convention used by this KGSL donor must be reconciled before implementation. See [Jordan Crouse split-table patch](https://lkml.iu.edu/hypermail/linux/kernel/1905.3/04861.html) and [TTBR1 implementation patch](https://lkml.iu.edu/2001.3/04980.html).

### PROCiD / TTBR0 / CONTEXTIDR

The Qualcomm Android ARM-SMMU reference sets cfg.procid through DOMAIN_ATTR_PROCID before attachment. After attachment, DOMAIN_ATTR_CONTEXTIDR returns that process ID, while DOMAIN_ATTR_TTBR0 returns the actual stage-1 translation-table base with ASID bits applied when the context is not stage-2. These values must reflect the real attached context; do not fabricate them from KGSL caller data. See [Android Qualcomm ARM-SMMU reference](https://android.googlesource.com/kernel/msm/%2B/e92ad0d204333c5b5dceb9d1573a71a49a713db6/drivers/iommu/arm-smmu.c).

### Qualcomm page-table cache quirks

The pinned donor's qcom-io-pgtable-arm.c handles IO_PGTABLE_QUIRK_QCOM_USE_UPSTREAM_HINT and IO_PGTABLE_QUIRK_QCOM_USE_LLC_NWA in the ARM-LPAE stage-1 TCR configuration. In the donor, coherent walks take precedence; otherwise upstream-hint and LLC-NWA choose different outer-cache allocation attributes. The SMMU domain must select the correct quirk and avoid combining mutually exclusive settings. Confirm actual SDM845/Adreno 630 cache-coherency configuration before enabling either path.

### SCM aperture

The donor checks secure-monitor availability via __qcom_scm_is_call_available() for the MP service/command. The aperture call uses QCOM_SCM_SVC_MP, QCOM_SCM_MP_CP_SMMU_APERTURE_ID, ARM_SMCCC_OWNER_SIP, the context-bank aperture register encoding and four SCM arguments. The wrapper must preserve the SCM return code and the availability result; a no-op stub is not valid.

## Port sequence (release-blocking)

1. Reconcile the exact RebaseExp KGSL caller contract with the target ARM-SMMU provider. In particular, determine split-table direction and whether any TTBR/CONTEXTIDR read occurs before or after attach.
2. Port fault decoding, domain attribute storage/validation, context-bank lifecycle, and split-table geometry/register programming into the target's drivers/iommu/arm/arm-smmu/ implementation. Keep generic IOMMU behavior unchanged for non-Qualcomm devices.
3. Port Qualcomm ARM-LPAE io-pgtable quirks as a coordinated implementation, including format/quirk validation, TCR programming, page-table allocation/free and TLB invalidation behavior.
4. Port the SCM aperture API into the target's SCM implementation/header with exact ABI, availability query, argument metadata, secure-world error propagation and Kconfig linkage.
5. Resolve the 22 missing KGSL external headers selectively. Stage only the SDM845/Adreno 630-required source and headers; exclude unsupported A3xx/A5xx/Gen7 and Oculus-specific components unless their Kconfig, DT, firmware and consumers are proven necessary.
6. Compile the provider and KGSL in the pinned target, then run modpost/link checks, KGSL build-closure, DTB audits and the full Image.gz/AnyKernel3 packaging validation.
7. Validate Adreno 630 firmware/GMU, RPMh/OPP, clocks, regulators, interconnect, LLCC, SMMU fault handling, suspend/resume and runtime GPU rendering on Beryllium.

## Other release gates

- Beryllium DTB identity/root-compatible chain and all six board/revision profiles need authoritative ROM/vendor DTB confirmation.
- NVT, FT5452 and FT8719 controller binding, IRQ/reset GPIO, regulators, firmware and DT2W paths need panel-specific verification. DT2S remains Android display policy, not a kernel-only capability.
- Display/DSI/backlight, camera/ISP/VIDC, USB gadget/MTP/host, charging/PMIC, thermal, CPU/devfreq, memory reclaim/zRAM/LZ4, storage and suspend/resume remain subject to build and handset testing.
- Magisk and BakaSU/ReSukiSU hook source checks are not root-manager runtime certification.
- Produce exactly one SynThinkV1-beryllium-AnyKernel3.zip only after successful compile/link, DTB/module closure, installer and archive validation. Then test recovery installation and physical boot with a known-good boot image available.

## Release decision

**Blocked.** Audit #8 is green, but kernel build #522 is red. No Image.gz, recovery ZIP, checksum, or physical boot result is verified. Do not flash an unbuilt or unvalidated artifact.
