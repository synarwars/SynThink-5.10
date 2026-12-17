#!/usr/bin/env python3
"""Summarize compiler warnings without suppressing or reclassifying them as harmless."""
import argparse
import collections
import pathlib
import re
import sys

def classify(message):
    m = message.lower()
    # Clang 24 diagnoses the intentionally uninitialized temporary created by
    # the kernel's typecheck() macro when typeof(x) preserves const qualifiers.
    # This is distinct from an uninitialized value read by kernel code.
    if "default initialization of an object" in m and "typeof (" in m:
        return "const-qualified typeof temporary (typecheck diagnostic)"
    if "default initialization of an object" in m and "const member" in m:
        return "const-member aggregate initialization diagnostic"
    if any(x in m for x in ("uninitialized", "uninitialised", "maybe-uninitialized", "uninit")):
        return "initialization / uninitialized-state"
    if any(x in m for x in ("array-bounds", "buffer-overflow", "stringop-overflow", "out of bounds")):
        return "bounds / memory-safety"
    if any(x in m for x in ("alignment", "misaligned")):
        return "alignment"
    if any(x in m for x in ("overflow", "shift-count", "integer-conversion")):
        return "integer / overflow"
    if "default initialization" in m and "const" in m:
        return "const initialization extension"
    if "bitwise" in m and "boolean" in m:
        return "boolean bitwise operator"
    if "deprecated" in m:
        return "deprecated API"
    if "unused" in m:
        return "unused code"
    if "truncation" in m or "bit-field" in m:
        return "bitfield / truncation"
    return "other"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log", type=pathlib.Path)
    ap.add_argument("--output", type=pathlib.Path, required=True)
    args = ap.parse_args()
    if not args.log.is_file():
        ap.error(f"build log not found: {args.log}")
    lines = args.log.read_text(errors="replace").splitlines()
    warnings = [line.strip() for line in lines if re.search(r"\bwarning:", line)]
    errors = [line.strip() for line in lines if re.search(r"\berror:", line)]
    groups = collections.Counter()
    samples = collections.defaultdict(list)
    for line in warnings:
        msg = line.split("warning:", 1)[1].strip()
        category = classify(msg)
        groups[category] += 1
        if len(samples[category]) < 3:
            samples[category].append(line[:500])
    high_attention = sum(groups[k] for k in (
        "initialization / uninitialized-state", "bounds / memory-safety",
        "alignment", "integer / overflow", "const initialization extension"))
    out = [
        "# Compiler warning inventory",
        "",
        f"- Input: `{args.log}`",
        f"- Warning lines: **{len(warnings)}**",
        f"- Error lines: **{len(errors)}**",
        f"- High-attention review bucket (not a severity verdict): **{high_attention}**",
        "- This report does not suppress warnings or prove that any warning is harmless.",
        "",
        "| Category | Count |",
        "|---|---:|",
    ]
    for category, count in groups.most_common():
        out.append(f"| {category} | {count} |")
    out += ["", "## Representative diagnostics", ""]
    for category, _ in groups.most_common():
        out += [f"### {category}", ""]
        out += [f"- `{sample}`" for sample in samples[category]]
        out.append("")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(out) + "\n")
    print(f"Compiler warning inventory: {len(warnings)} warnings, {len(errors)} errors -> {args.output}")
    if errors:
        print("Compiler errors were found in the log; inspect the build result.", file=sys.stderr)

if __name__ == "__main__":
    main()
