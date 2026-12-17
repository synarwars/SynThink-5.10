# Beryllium board-revision driver compatibility audit — 2026-12-17

## Purpose

The extracted Linux 4.9 working image contains five board DTBs. The previous binary diff established that four are simple board-ID/model variants of MP v2.1, while P0 v2 has additional SPMI, SMMU and GCC differences. This audit checks whether the pinned Linux 5.10.3 target actually implements those hardware-specific properties.

## P0 v2 findings

### SPMI AHB write workaround — missing in 5.10.3

- Golden P0 v2 DTB (appended-dtb-02.dtb) contains qcom,enable-ahb-bus-workaround on /soc/qcom,spmi@c440000.
- The pinned 5.10.3 drivers/spmi/spmi-pmic-arb.c has no reader for this property.
- The Linux 4.9.337 Beryllium reference reads the boolean in probe and, when enabled, performs a dummy read from cnfg + 0x6000 followed by mb() before writes to the PMIC arbiter channel register block.
- Target 5.10 has the same cnfg resource mapping in sdm845.dtsi (reg-names includes cnfg; base 0x0c40a000, size 0x26000), so the 0x6000 offset is within the mapped resource. The workaround still needs a narrowly scoped 5.10 backport and compile test.

Reference source: Kaiyaa77Ar/aozora_kernel_beryllium commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66, drivers/spmi/spmi-pmic-arb.c (field ahb_bus_wa, pmic_arb_base_write, probe property read).

### SMMU ASID retention workaround — missing in 5.10.3

- Golden P0 v2 DTB contains qcom,no-asid-retention on /soc/apps-smmu@0x15000000.
- The pinned 5.10.3 drivers/iommu/arm/arm-smmu/arm-smmu.c and arm-smmu-qcom.c do not consume this property.
- The property means the hardware can lose ASID state across retention; ASID-specific TLB invalidations must not be used. The 4.9 reference switches stage-1 context and range invalidations to TLBIALL (context-bank register offset 0x618) and synchronizes the context.
- A correct 5.10 backport must cover both context invalidation and range invalidation, not merely add a DT parser or a header define. It must also document the property in the target binding schema and be compile-tested.

References:
- Kaiyaa77Ar/aozora_kernel_beryllium commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66, drivers/iommu/arm-smmu.c (ARM_SMMU_OPT_NO_ASID_RETENTION, arm_smmu_tlb_inv_context, arm_smmu_tlb_inv_range_nosync).
- Qualcomm binding description: https://android.googlesource.com/kernel/msm/%2B/975cca6a674717743cd614b8728cf27efb0b9215/Documentation/devicetree/bindings/iommu/arm%2Csmmu.txt

### GCC SDM845 v2 clock fixup — missing in 5.10.3

- Golden P0 v2 DTB uses qcom,gcc-sdm845-v2; v2.1 boards use qcom,gcc-sdm845-v2.1.
- The pinned 5.10.3 drivers/clk/qcom/gcc-sdm845.c match table only accepts qcom,gcc-sdm845. It has no v2/v2.1 match or revision-specific fixup.
- The 4.9 Beryllium driver handles both v2 and v2.1 via gcc_sdm845_fixup_sdm845v2(), replacing QUPv3 and UFS clock frequency tables and adjusting CX rate limits; v2.1 additionally avoids enabling the PCIe TBU aggregate clock.
- The corresponding _sdm845_v2 frequency tables and rate_max voltage-level handling are absent from the pinned 5.10.3 driver. Merely adding a compatible alias or relabeling the node would bypass the hardware-specific clock fixup and is not accepted as a safe port.

Reference source: Kaiyaa77Ar/aozora_kernel_beryllium commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66, drivers/clk/qcom/gcc-sdm845.c (gcc_sdm845_fixup_sdm845v2, gcc_sdm845_probe).

## Release impact

- MP v2.1 remains the only currently built 5.10 DTB identity.
- P2 v2.1, P1 v2.1 and P0 v2.1 are not yet built as separate 5.10 DTBs. Their 4.9 golden blobs differ from MP v2.1 only in root board ID/model, but the target GCC revision behavior still needs validation.
- P0 v2 is a hard blocker until all three revision-specific paths above are implemented and tested.
- Do not append/reuse the old 4.9 DTBs in the 5.10 kernel image.
- Do not claim all five revisions supported based on a single MP v2.1 build.
- No changes were made to these three drivers based only on this audit; this document records the exact missing compatibility contracts before implementation.

## Status

- [x] Extract and hash all five 4.9 golden DTBs.
- [x] Differentially compare the five FDT property trees.
- [x] Inspect pinned 5.10.3 SPMI, SMMU and GCC driver matches.
- [x] Confirm the 4.9 reference implementation of the three P0 v2 properties.
- [ ] Backport and test SPMI AHB workaround.
- [ ] Backport and test SMMU no-ASID-retention context and range invalidation.
- [ ] Port GCC v2/v2.1 frequency and power-rate fixups.
- [ ] Generate and build all five native 5.10 board DTBs.
- [ ] Compare generated 5.10 board identities and critical hardware properties.
- [ ] Physical boot, PMIC, UFS/USB, GPU, suspend/resume and thermal tests on each supported board revision.
