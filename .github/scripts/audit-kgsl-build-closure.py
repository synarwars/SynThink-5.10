#!/usr/bin/env python3
"""Inventory KGSL Kconfig and Kbuild closure against the Linux 5.10 target.

This deliberately parses only the static Kconfig/Kbuild subset used by the
Qualcomm donor. It is an inventory, not a replacement for Kbuild or a compile.
"""
from __future__ import annotations
import argparse
import re
from pathlib import Path

CONFIG_DECL = re.compile(r"^\\s*(?:menu)?config\\s+([A-Z0-9_]+)\\b", re.M)
SYMBOL_REF = re.compile(r"\\b([A-Z][A-Z0-9_]{2,})\\b")
OBJECT_REF = re.compile(r"([A-Za-z0-9_./+-]+)\\.o\\b")
COMPOSITE_DECL = re.compile(r"^\\s*([A-Za-z0-9_./+-]+)-(?:y|objs|m)\\s*[:+]?=", re.M)
KCONFIG_BLOCK = re.compile(r"^config\\s+[A-Z0-9_]+\\b(.*?)(?=^config\\s+|^menuconfig\\s+|^endmenu\\b|\\Z)", re.M | re.S)

def kconfig_references(text: str) -> set[str]:
    refs: set[str] = set()
    for block in KCONFIG_BLOCK.findall(text):
        logical = re.sub(r"\\\\\\s*\\n\\s*", " ", block)
        for line in logical.splitlines():
            if re.match(r"^\\s*(?:depends on|select|imply)\\b", line):
                refs.update(SYMBOL_REF.findall(line))
    refs.difference_update({"AND", "OR", "NOT", "IF"})
    return refs

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kernel")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    root = Path(args.kernel)
    donor = root / "drivers/gpu/msm"
    if not (donor / "Kconfig").is_file() or not (donor / "Makefile").is_file():
        raise SystemExit("KGSL donor Kconfig/Makefile not staged")

    declared: set[str] = set()
    for path in root.rglob("Kconfig"):
        if any(part in {".git", "out"} for part in path.parts):
            continue
        declared.update(CONFIG_DECL.findall(path.read_text(errors="replace")))
    donor_kconfig = (donor / "Kconfig").read_text(errors="replace")
    referenced = kconfig_references(donor_kconfig)
    missing_configs = sorted(referenced - declared)

    makefiles = sorted(donor.rglob("Makefile")) + sorted(donor.rglob("Kbuild"))
    object_refs: dict[str, set[str]] = {}
    composite_targets: set[str] = set()
    for makefile in makefiles:
        text = makefile.read_text(errors="replace")
        composite_targets.update(COMPOSITE_DECL.findall(text))
        for obj in OBJECT_REF.findall(text):
            if "$" in obj or "%" in obj:
                continue
            object_refs.setdefault(obj, set()).add(str(makefile.relative_to(root)))

    missing_objects = []
    composite_objects = []
    for obj, sources in sorted(object_refs.items()):
        if obj in composite_targets:
            composite_objects.append(obj)
            continue
        found = False
        for source in sources:
            makefile_dir = root / Path(source).parent
            candidate = makefile_dir / (obj + ".c")
            asm_candidate = makefile_dir / (obj + ".S")
            if candidate.is_file() or asm_candidate.is_file():
                found = True
                break
            # Kbuild permits object paths relative to the kernel root.
            if (root / (obj + ".c")).is_file() or (root / (obj + ".S")).is_file():
                found = True
                break
        if not found:
            missing_objects.append((obj, sorted(sources)))

    lines = [
        "# KGSL Kconfig/Kbuild dependency closure audit",
        "",
        "- Target kernel: pinned Linux 5.10.3 source tree.",
        "- Scope: staged rebaseexp donor Kconfig and recursive Makefile/Kbuild object references.",
        "- Composite Kbuild targets (for example msm_kgsl.o built from msm_kgsl-y) are recognized separately.",
        "- This is a static inventory, not a compile or API compatibility proof.",
        "",
        f"- Target Kconfig symbols declared: {len(declared)}",
        f"- Donor Kconfig symbols referenced: {len(referenced)}",
        f"- Referenced symbols absent from target declarations: {len(missing_configs)}",
        f"- Distinct object references inspected: {len(object_refs)}",
        f"- Composite objects recognized: {len(composite_objects)}",
        f"- Object references without a matching donor .c/.S file: {len(missing_objects)}",
        "",
        "## Missing Kconfig declarations",
        "",
    ]
    if missing_configs:
        lines.extend("- CONFIG_" + name for name in missing_configs)
    else:
        lines.append("None detected.")
    lines += ["", "## Composite Kbuild targets", ""]
    lines.extend("- " + obj + ".o" for obj in sorted(composite_objects)) or lines.append("None detected.")
    lines += ["", "## Missing object source files", ""]
    if not missing_objects:
        lines.append("None detected by the static object scan.")
    for obj, sources in missing_objects:
        lines.append("- " + obj + ".o (referenced by " + ", ".join(sources) + ")")
    lines += [
        "",
        "## Integration rule",
        "",
        "Do not enable CONFIG_QCOM_KGSL until missing declarations and object references are reconciled, "
        "UAPI/ION/DMA-BUF, SMMU, GMU, clocks, regulators, interconnect, LLCC, firmware and trace dependencies "
        "are ported, and the complete driver builds against this exact 5.10 tree.",
    ]
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text("\\n".join(lines) + "\\n")
    print("\\n".join(lines))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
