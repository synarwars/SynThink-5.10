#!/usr/bin/env python3
"""Compare the pinned Qualcomm 5.10 SMMU/SCM donor against SynThink's target.

This is an evidence/audit tool only. It never copies driver files or fabricates
compatibility declarations: the donor contains a large downstream SMMU and
io-pgtable implementation whose dependencies must be ported and reviewed.
"""
from __future__ import annotations
import argparse
import difflib
import hashlib
from pathlib import Path

FILES = [
    "drivers/iommu/arm/arm-smmu/arm-smmu.c",
    "drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c",
    "drivers/iommu/arm/arm-smmu/arm-smmu.h",
    "drivers/iommu/qcom-io-pgtable-arm.c",
    "drivers/firmware/qcom_scm.c",
    "include/linux/iommu.h",
    "include/linux/qcom_scm.h",
]
KGSL_REQUIRED = [
    "IOMMU_FAULT_TRANSLATION", "IOMMU_FAULT_PERMISSION",
    "IOMMU_FAULT_EXTERNAL", "IOMMU_FAULT_TRANSACTION_STALLED",
    "DOMAIN_ATTR_CONTEXT_BANK", "DOMAIN_ATTR_USE_LLC_NWA",
    "DOMAIN_ATTR_USE_UPSTREAM_HINT", "DOMAIN_ATTR_SPLIT_TABLES",
    "DOMAIN_ATTR_PROCID", "DOMAIN_ATTR_TTBR0", "DOMAIN_ATTR_CONTEXTIDR",
    "qcom_scm_kgsl_set_smmu_aperture_available",
    "qcom_scm_kgsl_set_smmu_aperture", "QCOM_SCM_MP_CP_SMMU_APERTURE_ID",
    "IO_PGTABLE_QUIRK_QCOM_USE_UPSTREAM_HINT",
    "IO_PGTABLE_QUIRK_QCOM_USE_LLC_NWA",
]
REQUIRED = {
    "Qualcomm fault reasons": [
        "IOMMU_FAULT_TRANSLATION", "IOMMU_FAULT_PERMISSION",
        "IOMMU_FAULT_EXTERNAL", "IOMMU_FAULT_TRANSACTION_STALLED",
    ],
    "KGSL SMMU domain attributes": [
        "DOMAIN_ATTR_CONTEXT_BANK", "DOMAIN_ATTR_USE_LLC_NWA",
        "DOMAIN_ATTR_USE_UPSTREAM_HINT", "DOMAIN_ATTR_SPLIT_TABLES",
        "DOMAIN_ATTR_PROCID", "DOMAIN_ATTR_TTBR0", "DOMAIN_ATTR_CONTEXTIDR",
    ],
    "SMMU aperture SCM": [
        "qcom_scm_kgsl_set_smmu_aperture_available",
        "qcom_scm_kgsl_set_smmu_aperture",
        "QCOM_SCM_MP_CP_SMMU_APERTURE_ID",
    ],
    "Qualcomm ARM-LPAE page-table quirks": [
        "IO_PGTABLE_QUIRK_QCOM_USE_UPSTREAM_HINT",
        "IO_PGTABLE_QUIRK_QCOM_USE_LLC_NWA",
    ],
}

def read_tree(root: Path, rel: str) -> str:
    p = root / rel
    return p.read_text(errors="replace") if p.is_file() else ""

def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("donor", type=Path)
    ap.add_argument("target", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    lines = [
        "# Qualcomm SMMU / io-pgtable / SCM donor audit",
        "",
        "- Donor: facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f (Linux 5.10 downstream reference).",
        "- Target: pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903 (SynThink Linux 5.10 target).",
        "- This is a source inventory and diff-size audit, not a semantic port or compile test.",
        "- No donor file is copied into the target by this script.",
        "",
        "## File comparison",
        "",
        "| File | Donor bytes | Target bytes | Unified diff lines |",
        "|---|---:|---:|---:|",
    ]
    donor_all, target_all = "", ""
    target_missing_files = []
    for rel in FILES:
        d, t = read_tree(a.donor, rel), read_tree(a.target, rel)
        if not d:
            raise SystemExit(f"pinned donor file missing or empty: {rel}")
        if not t:
            target_missing_files.append(rel)
        donor_all += "\n" + d
        target_all += "\n" + t
        diff = list(difflib.unified_diff(d.splitlines(), t.splitlines(), fromfile="donor/"+rel, tofile="target/"+rel, lineterm=""))
        lines.append(f"| `{rel}` | {len(d.encode())} | {len(t.encode())} | {len(diff)} |")
    lines += ["", "## Required donor API inventory", ""]
    missing = []
    for group, tokens in REQUIRED.items():
        lines += [f"### {group}", "", "| Symbol | Donor | Target |", "|---|---:|---:|"]
        for token in tokens:
            donor_has = token in donor_all
            target_has = token in target_all
            lines.append(f"| `{token}` | {'yes' if donor_has else 'no'} | {'yes' if target_has else 'no'} |")
            if donor_has and not target_has:
                missing.append(token)
        lines.append("")
    missing_from_donor = [x for x in KGSL_REQUIRED if x not in donor_all]
    missing_from_target = [x for x in KGSL_REQUIRED if x not in target_all]
    lines += [
        "## RebaseExp KGSL compile-contract coverage",
        "",
        "| Required symbol | 5.10 donor | SynThink target |",
        "|---|---:|---:|",
    ]
    for token in KGSL_REQUIRED:
        lines.append(f"| \`{token}\` | {'yes' if token in donor_all else 'no'} | {'yes' if token in target_all else 'no'} |")
    lines += [
        "",
        "## Findings",
        "",
        f"- Required KGSL contract symbols absent from donor: **{len(missing_from_donor)}**.",
        f"- Required KGSL contract symbols absent from target: **{len(missing_from_target)}**.",
        f"- Required downstream symbols found in donor but absent from the selected target files: **{len(missing)}**.",
        "- The donor's SMMU implementation is substantially larger than the target's generic driver; replacing only enum values or adding a KGSL-side shim cannot implement the missing provider behavior.",
        "- The donor's Qualcomm io-pgtable implementation carries page-table quirks for upstream-hint and LLC-NWA attributes. These affect actual translation-table cache attributes and must be ported together with the SMMU provider.",
        "- The SCM aperture API must preserve the availability query, MP service command, SIP owner, context-bank register encoding, all four arguments, and secure-monitor return status.",
        "- Review donor Kconfig/Makefile closure, target struct/API differences, SDM845 DT binding, secure-context behavior, firmware availability, and all call-site lifecycle before any source transplant.",
        "",
        "## Required KGSL symbols also missing from donor",
        "",
    ]
    lines.extend(f"- \`{x}\`" for x in missing_from_donor) if missing_from_donor else lines.append("- None.")
    lines += [
        "",
        "## Target files absent or empty",
        "",
    ]
    lines.extend(f"- `{x}`" for x in target_missing_files) if target_missing_files else lines.append("- None.")
    lines += ["", "## Missing target symbols", "",]
    lines.extend(f"- `{x}`" for x in missing) if missing else lines.append("- None in the audited files.")
    lines += [
        "",
        "## Release rule",
        "",
        "Do not add dummy enum aliases, no-op SCM stubs, or copy the whole downstream driver without dependency review. Keep KGSL experimental until the coordinated provider/io-pgtable/SCM port compiles and links, then validate Adreno 630 runtime, firmware, power, suspend/resume and the Beryllium ROM's Linux 4.9 vendor contract.",
        "",
        f"- Donor aggregate SHA-256: `{digest(donor_all)}`",
        f"- Target aggregate SHA-256: `{digest(target_all)}`",
        "",
    ]
    a.out.mkdir(parents=True, exist_ok=True)
    report = a.out / "qualcomm-smmu-scm-donor-audit.md"
    report.write_text("\n".join(lines))
    (a.out / "qualcomm-smmu-missing-symbols.txt").write_text("\n".join(missing) + "\n")
    print(report.read_text())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
