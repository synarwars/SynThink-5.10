#!/usr/bin/env python3
"""Inventory KGSL Kconfig and Kbuild closure against the Linux 5.10 target."""
from __future__ import annotations
import argparse
import re
from pathlib import Path

CONFIG_DECL = re.compile(r"^\s*(?:menu)?config\s+([A-Z0-9_]+)\b", re.M)
SYMBOL_REF = re.compile(r"\b([A-Z][A-Z0-9_]{2,})\b")
OBJECT_REF = re.compile(r"([A-Za-z0-9_./+-]+)\.o\b")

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
    referenced: set[str] = set()
    for line in donor_kconfig.splitlines():
        if re.match(r"^\s*(?:depends on|select|imply)\b", line):
            referenced.update(SYMBOL_REF.findall(line))
    referenced.difference_update({"AND", "OR", "NOT"})
    missing_configs = sorted(referenced - declared)
    makefiles = sorted(donor.rglob("Makefile")) + sorted(donor.rglob("Kbuild"))
    object_refs: dict[str, set[str]] = {}
    for makefile in makefiles:
        text = makefile.read_text(errors="replace")
        for obj in OBJECT_REF.findall(text):
            if "$" in obj or "%" in obj:
                continue
            object_refs.setdefault(obj, set()).add(str(makefile.relative_to(root)))
    missing_objects = []
    for obj, sources in sorted(object_refs.items()):
        if not any((root / Path(source).parent / (obj + suffix)).is_file() for source in sources for suffix in (".c", ".S")):
            missing_objects.append((obj, sorted(sources)))
    lines = [
        "# KGSL Kconfig/Kbuild dependency closure audit",
        "",
        "- Target kernel: pinned Linux 5.10.3 source tree.",
        "- Scope: staged rebaseexp donor Kconfig and recursive Makefile/Kbuild object references.",
        "- This is a static inventory, not a compile or API compatibility proof.",
        "",
        f"- Target Kconfig symbols declared: {len(declared)}",
        f"- Donor Kconfig symbols referenced: {len(referenced)}",
        f"- Referenced symbols absent from target declarations: {len(missing_configs)}",
        f"- Distinct object references inspected: {len(object_refs)}",
        f"- Object references without a matching donor .c/.S file: {len(missing_objects)}",
        "",
        "## Missing Kconfig declarations",
        "",
    ]
    lines.extend("- CONFIG_" + name for name in missing_configs) or lines.append("None detected.")
    lines += ["", "## Missing object source files", ""]
    if not missing_objects:
        lines.append("None detected by the simple object-name scan.")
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
    Path(args.output).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
