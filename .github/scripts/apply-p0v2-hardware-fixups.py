#!/usr/bin/env python3
"""Apply narrowly scoped P0-v2 SPMI and SMMU retention workarounds.

The properties are only emitted in the P0 v2 board DTB. This helper ports
verified Linux 4.9 Beryllium behavior into the pinned Linux 5.10.3 tree.
It does not implement the separate GCC v2 clock fixup.
"""
from __future__ import annotations

from pathlib import Path
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def apply_spmi(root: Path) -> None:
    path = root / "drivers/spmi/spmi-pmic-arb.c"
    source = path.read_text()
    marker = "SYNTHINK_P0V2_SPMI_AHB_WORKAROUND"

    if marker not in source:
        source = replace_once(
            source,
            "#define PMIC_ARB_TIMEOUT_US\t\t100\n",
            "#define PMIC_ARB_TIMEOUT_US\t\t100\n"
            "#define SPMI_PROTOCOL_IRQ_STATUS\t0x6000\n",
            "SPMI protocol IRQ status offset",
        )
        source = replace_once(
            source,
            "\tu16 last_apid;\n\tstruct apid_data\tapid_data[PMIC_ARB_MAX_PERIPHS];\n",
            "\tu16\t\t\tlast_apid;\n"
            "\tstruct apid_data\tapid_data[PMIC_ARB_MAX_PERIPHS];\n"
            "\t/* " + marker + ": v5 PMIC arbiter write corruption workaround */\n"
            "\tbool ahb_bus_wa;\n",
            "SPMI workaround state",
        )
        source = replace_once(
            source,
            "static inline void pmic_arb_base_write(struct spmi_pmic_arb *pmic_arb,\n"
            "\t\t\t\t       u32 offset, u32 val)\n"
            "{\n"
            "\twritel_relaxed(val, pmic_arb->wr_base + offset);\n"
            "}\n",
            "static inline void pmic_arb_base_write(struct spmi_pmic_arb *pmic_arb,\n"
            "\t\t\t\t\t       u32 offset, u32 val)\n"
            "{\n"
            "\tif (pmic_arb->ahb_bus_wa) {\n"
            "\t\t/* Dummy read flushes the AHB write path on affected v5 parts. */\n"
            "\t\treadl_relaxed(pmic_arb->cnfg + SPMI_PROTOCOL_IRQ_STATUS);\n"
            "\t\tmb();\n"
            "\t}\n\n"
            "\twritel_relaxed(val, pmic_arb->wr_base + offset);\n"
            "}\n",
            "SPMI base write workaround",
        )
        source = replace_once(
            source,
            "\tpmic_arb->ee = ee;\n",
            "\tpmic_arb->ee = ee;\n"
            "\tpmic_arb->ahb_bus_wa = of_property_read_bool(pdev->dev.of_node,\n"
            "\t\t\t\t\t\t\t\t\"qcom,enable-ahb-bus-workaround\");\n",
            "SPMI probe property",
        )
        path.write_text(source)

    for token in (
        marker, "SPMI_PROTOCOL_IRQ_STATUS\t0x6000", "bool ahb_bus_wa;",
        "qcom,enable-ahb-bus-workaround",
        "readl_relaxed(pmic_arb->cnfg + SPMI_PROTOCOL_IRQ_STATUS);",
        "mb();",
    ):
        if token not in source:
            raise SystemExit(f"SPMI P0 v2 workaround verification failed: {token}")


def apply_smmu(root: Path) -> None:
    header = root / "drivers/iommu/arm/arm-smmu/arm-smmu.h"
    source_path = root / "drivers/iommu/arm/arm-smmu/arm-smmu.c"
    source = source_path.read_text()
    header_text = header.read_text()
    marker = "SYNTHINK_P0V2_SMMU_NO_ASID_RETENTION"

    if marker not in header_text:
        header_text = replace_once(
            header_text,
            "#define ARM_SMMU_CB_S1_TLBIASID\t\t0x610\n",
            "#define ARM_SMMU_CB_S1_TLBIASID\t\t0x610\n"
            "#define ARM_SMMU_CB_S1_TLBIALL\t\t0x618\n",
            "SMMU stage-1 TLBIALL register",
        )
        header_text = replace_once(
            header_text,
            "\tconst struct arm_smmu_impl\t*impl;\n",
            "\tconst struct arm_smmu_impl\t*impl;\n"
            "\t/* " + marker + ": ASID state is lost across retention on P0 v2. */\n"
            "\tbool\t\t\t\tno_asid_retention;\n",
            "SMMU no-ASID-retention state",
        )
        header.write_text(header_text)

    if marker not in source:
        source = replace_once(
            source,
            "static void arm_smmu_tlb_inv_context_s1(void *cookie)\n"
            "{\n"
            "\tstruct arm_smmu_domain *smmu_domain = cookie;\n",
            "static void arm_smmu_tlb_inv_context_s1(void *cookie)\n"
            "{\n"
            "\tstruct arm_smmu_domain *smmu_domain = cookie;\n"
            "\tstruct arm_smmu_device *smmu = smmu_domain->smmu;\n",
            "SMMU context invalidation device reference",
        )
        source = replace_once(
            source,
            "\tarm_smmu_cb_write(smmu_domain->smmu, smmu_domain->cfg.cbndx,\n"
            "\t\t\t  ARM_SMMU_CB_S1_TLBIASID, smmu_domain->cfg.asid);\n",
            "\tif (smmu->no_asid_retention)\n"
            "\t\tarm_smmu_cb_write(smmu, smmu_domain->cfg.cbndx,\n"
            "\t\t\t\t  ARM_SMMU_CB_S1_TLBIALL, 0);\n"
            "\telse\n"
            "\t\tarm_smmu_cb_write(smmu, smmu_domain->cfg.cbndx,\n"
            "\t\t\t\t  ARM_SMMU_CB_S1_TLBIASID, smmu_domain->cfg.asid);\n",
            "SMMU context ASID/TLBIALL selection",
        )
        source = replace_once(
            source,
            "\tif (smmu->features & ARM_SMMU_FEAT_COHERENT_WALK)\n"
            "\t\twmb();\n\n"
            "\tif (cfg->fmt != ARM_SMMU_CTX_FMT_AARCH64) {\n",
            "\tif (smmu->features & ARM_SMMU_FEAT_COHERENT_WALK)\n"
            "\t\twmb();\n\n"
            "\tif (smmu->no_asid_retention) {\n"
            "\t\tarm_smmu_cb_write(smmu, idx, ARM_SMMU_CB_S1_TLBIALL, 0);\n"
            "\t\treturn;\n"
            "\t}\n\n"
            "\tif (cfg->fmt != ARM_SMMU_CTX_FMT_AARCH64) {\n",
            "SMMU range ASID/TLBIALL selection",
        )
        source = replace_once(
            source,
            "\tsmmu->dev = dev;\n",
            "\tsmmu->dev = dev;\n"
            "\t/* " + marker + " */\n"
            "\tsmmu->no_asid_retention = dev->of_node &&\n"
            "\t\tof_property_read_bool(dev->of_node, \"qcom,no-asid-retention\");\n",
            "SMMU device-tree option read",
        )
        source_path.write_text(source)

    for token in (
        marker, "ARM_SMMU_CB_S1_TLBIALL\t\t0x618",
        "bool\t\t\t\tno_asid_retention;",
    ):
        if token not in header_text:
            raise SystemExit(f"SMMU header verification failed: {token}")
    for token in (
        marker, "qcom,no-asid-retention",
        "if (smmu->no_asid_retention)",
        "ARM_SMMU_CB_S1_TLBIALL, 0",
        "ARM_SMMU_CB_S1_TLBIASID, smmu_domain->cfg.asid",
    ):
        if token not in source:
            raise SystemExit(f"SMMU implementation verification failed: {token}")


def update_bindings(root: Path) -> None:
    smmu_binding = root / "Documentation/devicetree/bindings/iommu/arm,smmu.yaml"
    if smmu_binding.exists():
        text = smmu_binding.read_text()
        marker = "qcom,no-asid-retention:"
        if marker not in text:
            text = replace_once(
                text,
                "  stream-match-mask:\n",
                "  qcom,no-asid-retention:\n"
                "    type: boolean\n"
                "    description: |\n"
                "      Some SDM845 revisions lose SMMU ASID state across retention.\n"
                "      Use context-wide TLBIALL invalidation instead of ASID-based\n"
                "      invalidation when this property is present.\n\n"
                "  stream-match-mask:\n",
                "SMMU no-ASID-retention binding",
            )
            smmu_binding.write_text(text)

    spmi_binding = root / "Documentation/devicetree/bindings/spmi/qcom,spmi-pmic-arb.txt"
    if spmi_binding.exists():
        text = spmi_binding.read_text()
        marker = "qcom,enable-ahb-bus-workaround"
        if marker not in text:
            text = replace_once(
                text,
                "Example:\n",
                "Optional properties:\n"
                "- qcom,enable-ahb-bus-workaround: boolean; enable the dummy AHB\n"
                "  status-register read and memory barrier before PMIC arbiter writes\n"
                "  on affected PMIC Arbiter v5 revisions with write corruption.\n\n"
                "Example:\n",
                "SPMI AHB workaround binding",
            )
            spmi_binding.write_text(text)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: apply-p0v2-hardware-fixups.py KERNEL_SOURCE")
    root = Path(sys.argv[1]).resolve()
    apply_spmi(root)
    apply_smmu(root)
    update_bindings(root)
    print("P0 v2 SPMI AHB and SMMU no-ASID-retention backports applied and verified.")
    print("NOTE: GCC SDM845 v2/v2.1 clock fixup remains a separate release blocker.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
