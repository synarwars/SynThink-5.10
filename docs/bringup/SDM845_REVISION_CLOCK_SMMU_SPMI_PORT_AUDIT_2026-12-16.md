# SDM845 revision, GCC, SMMU and SPMI port audit — 2026-12-16

## Golden FDT semantic comparison

All five DTBs extracted from the supplied `boot-working.img` were parsed and compared property-by-property. The comparison covered the union of 14,243 node/property keys. After excluding the root `model`, `qcom,board-id` and `qcom,msm-id`, exactly three non-identity properties differed across the five blobs:

| Node | Property | P0 v2 | P0 v2.1 / P1 v2.1 / P2 v2.1 / MP v2.1 |
|---|---|---|---|
| `/soc/qcom,gcc@100000` | `compatible` | `qcom,gcc-sdm845-v2` | `qcom,gcc-sdm845-v2.1` |
| `/soc/apps-smmu@0x15000000` | `qcom,no-asid-retention` | present (boolean) | absent |
| `/soc/qcom,spmi@c440000` | `qcom,enable-ahb-bus-workaround` | present (boolean) | absent |

This is a strong indication that the five Beryllium ROM DTBs share the same remaining device-tree properties, with these SoC-revision differences and root identity values. It does not prove that the current upstream-style 5.10 DTS already has semantic parity with the ROM goldens.

## Common display and touch hardware observed in all five working-image goldens

- Active display node: `/soc/qcom,dsi-display@21`.
- Active display label: `dsi_tianma_fhd_nt36672a_video_display`.
- Referenced panel: `/soc/qcom,mdss_dsi_tianma_fhd_nt36672a_video`, panel name `tianma fhd video dsi panel`.
- Panel power rails on the active display: `vddio`, `lab`, `ibb`; panel reset GPIO is TLMM 6.
- Novatek touch node: `/soc/i2c@a98000/novatek@62`, compatible `novatek,NVT-ts`, status `ok`, rails `vddio/lab/ibb`, reset-TDDI GPIO TLMM 6, reset GPIO TLMM 32, IRQ GPIO TLMM 31, two configuration arrays.
- FocalTech node: `/soc/i2c@a98000/focaltech@38`, compatible `focaltech,focal`, address `0x38`, rails `vddio/lab/ibb`, reset GPIO TLMM 32, IRQ GPIO TLMM 31, maximum 10 touches and 1080x2246 coordinate space.

The DTBs expose both touch nodes, but that alone does not prove both controller types are populated or should probe on the same physical handset. The active panel is the Tianma NT36672A video mode in all five *working-image* variants; other panel alternatives observed in the original boot image are a separate ROM image/configuration dimension.

## Driver support comparison

### Selected Linux 5.10.3 source

Pinned source: `pundiramit/linux`, commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.

Direct inspection of the corresponding driver files found:

- `drivers/iommu/arm/arm-smmu/arm-smmu.c`: no `qcom,no-asid-retention` option/property handling.
- `drivers/spmi/spmi-pmic-arb.c`: no `qcom,enable-ahb-bus-workaround` handling.
- `drivers/clk/qcom/gcc-sdm845.c`: OF match table only includes `qcom,gcc-sdm845`; no v2/v2.1 compatible match or SoC-revision fixup.

Therefore, adding the three ROM properties to generated DTBs without driver support would be insufficient. In particular, a property ignored by the 5.10 driver is not a successful hardware port.

### Linux 4.9.337 Beryllium reference

Pinned source: `Kaiyaa77Ar/aozora_kernel_beryllium`, commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.

The 4.9 reference implements the three behaviors:

1. **SMMU no-ASID-retention:** `ARM_SMMU_OPT_NO_ASID_RETENTION` is populated from `qcom,no-asid-retention`. The invalidation path uses stage-1 `TLBIALL` rather than ASID-scoped `TLBIASID/TLBIVA` operations when this option is set.
2. **SPMI AHB workaround:** `qcom,enable-ahb-bus-workaround` enables a dummy read of `SPMI_PROTOCOL_IRQ_STATUS` followed by a memory barrier before PMIC-arbiter write transactions, to avoid write corruption on affected PMIC arbiter v5 platforms.
3. **GCC SoC revision:** the match table accepts `qcom,gcc-sdm845-v2` and `qcom,gcc-sdm845-v2.1`; the v2 fixup adjusts QUPv3 wrapper, UFS and vsensor clock frequency tables/limits.

These behaviors must be ported deliberately to the 5.10 implementation. The 4.9 driver source is a behavioral reference, not a drop-in patch.

### Linux 5.10.246 vendor donor

The inspected `facebookincubator/oculus-linux-kernel` commit `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f` contains 5.10 KGSL and SMMU code with `qcom,no-asid-retention` handling, but its inspected GCC and SPMI drivers do not contain the two SDM845 revision/PMIC workaround properties. It is not a complete donor for this Beryllium revision matrix.

## Required next implementation sequence

1. Port and test the SMMU no-ASID-retention behavior in the 5.10 ARM SMMU implementation, preserving the existing 5.10 API and locking/TLB sync rules.
2. Port the PMIC arbiter AHB workaround into the 5.10 SPMI driver, preserving the dummy-read + barrier ordering and applying it only when the DT property is present.
3. Port the SDM845 v2/v2.1 GCC match and the necessary clock-table/frequency differences. The 4.9 fixup refers to voltage-level rate limits not present in the selected 5.10 mainline-style implementation, so this requires a deliberate adaptation rather than copying the function verbatim.
4. Only after the three driver changes compile and their semantics are reviewed, generate five board wrappers from one common Beryllium DTS and encode the three observed differences exactly.
5. Compile all five DTBs; assert identity and these three properties; run semantic comparisons against the ROM goldens.
6. Validate UFS, QUP/I2C, PMIC, IOMMU clients, GPU and touch behavior on hardware.

## Status

- [x] Five working-image FDTs parsed and compared (14,243 property keys).
- [x] Common active Tianma NT36672A panel and touch node contracts recorded.
- [x] Three SoC-revision-specific FDT properties identified.
- [x] 4.9.337 behavior for each property located in source.
- [x] Selected 5.10.3 lack of all three behaviors confirmed by direct source inspection.
- [x] 5.10.246 donor checked; not a complete donor for these three behaviors.
- [ ] SMMU no-ASID-retention port implemented and tested.
- [ ] SPMI AHB workaround port implemented and tested.
- [ ] GCC v2/v2.1 frequency/clock adaptation implemented and tested.
- [ ] Five 5.10 board wrappers generated and semantically validated.
- [ ] Device boot and hardware tests passed.

No completed driver port or five-DTB Linux 5.10 build is claimed here.
