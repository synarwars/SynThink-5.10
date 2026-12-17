#!/usr/bin/env python3
"""Inventory known KGSL donor API incompatibilities against pinned Linux 5.10.3.

This is deliberately an evidence collector, not an automatic source rewriter.
It records call sites and target declarations so semantic ports can be reviewed.
"""
from __future__ import annotations
import argparse
import re
from pathlib import Path

PATTERNS = {
    "legacy mmap_sem locking": re.compile(r"\\b(?:mmap_sem|down_read|up_read)\\b"),
    "DMA ops reset": re.compile(r"\\bset_dma_ops\\s*\\("),
    "Qualcomm FDT DDR type": re.compile(r"\\bof_fdt_get_ddrtype\\s*\\("),
    "vendor marker hook": re.compile(r"\\bplace_marker\\s*\\("),
}
TARGET_SYMBOLS = {
    "mmap_lock": re.compile(r"\\bmmap_(?:read_lock|read_unlock|write_lock|write_unlock)\\s*\\("),
    "DMA ops interfaces": re.compile(r"\\b(?:set_dma_ops|dma_set_mask_and_coherent|dev->dma_ops)\\b"),
    "DDR type properties/hooks": re.compile(r"\\b(?:ddr[-_]type|memory-type|of_property_read.*ddr)\\b", re.I),
    "marker interfaces": re.compile(r"\\b(?:trace_printk|trace_.*marker|atrace|place_marker)\\b"),
}

def scan(root: Path, files: list[Path], patterns: dict[str, re.Pattern[str]]) -> dict[str, list[str]]:
    found = {name: [] for name in patterns}
    for path in files:
        try:
            lines = path.read_text(errors="replace").splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            for name, pattern in patterns.items():
                if pattern.search(line):
                    found[name].append(f"{path.relative_to(root)}:{number}: {line.strip()}")
    return found

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kernel")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    root = Path(args.kernel)
    donor = root / "drivers/gpu/msm"
    if not donor.is_dir():
        raise SystemExit("KGSL donor tree is not staged")
    donor_files = sorted(p for p in donor.rglob("*") if p.suffix in {".c", ".h"})
    target_files = [p for base in (root / "include", root / "arch/arm64/include", root / "mm", root / "drivers/base", root / "drivers/of") if base.exists() for p in base.rglob("*") if p.suffix in {".c", ".h"}]
    donor_hits = scan(root, donor_files, PATTERNS)
    target_hits = scan(root, target_files, TARGET_SYMBOLS)
    lines = [
        "# KGSL Linux 5.10.3 API port inventory",
        "",
        "- Target: pinned Beryllium Linux 5.10.3 source.",
        "- Donor: staged rebaseexp KGSL source.",
        "- This report inventories call sites and candidate target APIs; it does not assert semantic equivalence or rewrite donor code.",
        "- KGSL remains CONFIG_QCOM_KGSL=n in the normal kernel until every blocker is ported and compiled.",
        "",
        "## Donor incompatibility call sites",
        "",
    ]
    for name, hits in donor_hits.items():
        lines += [f"### {name}", ""]
        lines.extend(f"- {item}" for item in hits) if hits else lines.append("- No call sites found.")
        lines.append("")
    lines += ["## Candidate interfaces found in target source", ""]
    for name, hits in target_hits.items():
        lines += [f"### {name}", ""]
        lines.extend(f"- {item}" for item in hits[:80]) if hits else lines.append("- No candidate declarations/call sites found.")
        if len(hits) > 80:
            lines.append(f"- ... {len(hits)-80} additional matches omitted.")
        lines.append("")
    lines += [
        "## Porting rule",
        "",
        "Do not replace unresolved APIs with empty stubs. mmap_sem must become correctly paired mmap_lock operations. DMA ops reset, DDR-type discovery, and marker semantics require an implementation justified by the target's actual ownership and call contracts. Keep the KGSL test DTB isolated from the normal boot profile.",
        "",
    ]
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\\n".join(lines))
    print(f"KGSL API inventory written: {out}; donor source files scanned: {len(donor_files)}")
    for name, hits in donor_hits.items():
        print(f"{name}: {len(hits)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
