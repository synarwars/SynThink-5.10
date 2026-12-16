#!/usr/bin/env python3
"""Inventory external header dependencies of the staged rebaseexp KGSL donor."""
from __future__ import annotations
import argparse
import re
from pathlib import Path

INCLUDE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', re.M)
SOURCE_SUFFIXES = {".c", ".h", ".S"}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kernel")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    root = Path(args.kernel)
    donor = root / "drivers/gpu/msm"
    if not (donor / "kgsl.c").is_file():
        raise SystemExit("staged rebaseexp KGSL source is missing")
    sources = sorted(p for p in donor.rglob("*") if p.is_file() and p.suffix in SOURCE_SUFFIXES)
    refs: dict[str, list[str]] = {}
    for source in sources:
        try:
            text = source.read_text(errors="replace")
        except OSError:
            continue
        for header in INCLUDE.findall(text):
            if header.startswith(("linux/", "uapi/", "asm/", "soc/", "dt-bindings/", "trace/")):
                refs.setdefault(header, []).append(str(source.relative_to(root)))
    roots = [
        root / "include", root / "arch/arm64/include", root / "arch/arm/include",
        root / "drivers", root / "arch/arm64", root / "arch/arm",
    ]
    missing = []
    for header, consumers in sorted(refs.items()):
        if not any((base / header).is_file() for base in roots):
            missing.append((header, sorted(set(consumers))))
    out = [
        "# rebaseexp KGSL external-header dependency inventory",
        "",
        f"- Donor source files scanned: {len(sources)}",
        f"- Distinct kernel-style headers referenced: {len(refs)}",
        f"- Headers not found in the pinned target source tree: {len(missing)}",
        "",
        "This is a source-tree existence scan, not a compile/API compatibility proof.",
        "",
        "## Missing headers",
        "",
    ]
    if not missing:
        out.append("None found by the simple source-tree scan.")
    for header, consumers in missing:
        out.append(f"- `{header}`")
        out.append("  - Consumers: " + ", ".join(consumers[:8]))
        if len(consumers) > 8:
            out.append(f"  - Additional consumers: {len(consumers) - 8}")
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text("\n".join(out) + "\n")
    print("\n".join(out))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
