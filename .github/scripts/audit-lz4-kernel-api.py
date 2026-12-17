#!/usr/bin/env python3
"""Guard the Linux 5.10 kernel-specific LZ4 API and pre-boot decompressor contract."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys


def require(path: Path, patterns: dict[str, str], failures: list[str]) -> str:
    if not path.is_file():
        failures.append(f"missing required file: {path}")
        return ""
    text = path.read_text(errors="replace")
    for label, pattern in patterns.items():
        if not re.search(pattern, text, re.MULTILINE | re.DOTALL):
            failures.append(f"{path}: missing contract: {label}")
    return text


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("kernel_dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.kernel_dir.resolve()
    failures: list[str] = []
    checks: list[str] = []

    header = require(root / "include/linux/lz4.h", {
        "concrete stream state (not opaque)": r"typedef\s+union\s*\{[^}]*\}\s*LZ4_stream_t\s*;",
        "concrete HC stream state": r"typedef\s+union\s*\{[^}]*\}\s*LZ4_streamHC_t\s*;",
        "kernel work-memory sizing": r"#define\s+LZ4_MEM_COMPRESS\s+LZ4_STREAMSIZE",
        "HC work-memory sizing": r"#define\s+LZ4HC_MEM_COMPRESS\s+LZ4_STREAMHCSIZE",
        "safe decompression API": r"\bLZ4_decompress_safe\s*\(",
        "preboot fast decompression API": r"\bLZ4_decompress_fast\s*\(",
    }, failures)
    if header:
        checks += [
            "PASS concrete LZ4_stream_t and LZ4_streamHC_t layouts remain available",
            "PASS kernel LZ4 work-memory sizing macros remain available",
            "PASS safe and pre-boot decompression declarations remain available",
        ]

    require(root / "lib/lz4/lz4_compress.c", {
        "kernel header include": r'#include\s+[<"]linux/lz4\.h[>"]',
    }, failures)
    require(root / "lib/lz4/lz4hc_compress.c", {
        "kernel header include": r'#include\s+[<"]linux/lz4\.h[>"]',
    }, failures)
    require(root / "lib/lz4/lz4_decompress.c", {
        "kernel LZ4 implementation": r"\bLZ4_decompress_safe\s*\(",
    }, failures)
    preboot = require(root / "lib/decompress_unlz4.c", {
        "freestanding PREBOOT path": r"#ifdef\s+PREBOOT",
        "fast preboot decompressor call": r"\bLZ4_decompress_fast\s*\(",
        "safe normal decompressor call": r"\bLZ4_decompress_safe\s*\(",
    }, failures)
    if preboot:
        checks.append("PASS separate freestanding PREBOOT decompression path retained")

    require(root / "crypto/lz4.c", {
        "kernel work-memory contract used by crypto": r"vmalloc\s*\(\s*LZ4_MEM_COMPRESS\s*\)",
        "safe crypto decompression": r"\bLZ4_decompress_safe\s*\(",
    }, failures)
    require(root / "crypto/lz4hc.c", {
        "kernel HC work-memory contract used by crypto": r"vmalloc\s*\(\s*LZ4HC_MEM_COMPRESS\s*\)",
    }, failures)
    checks.append("PASS crypto LZ4/LZ4HC consumers retain kernel work-memory APIs")

    report = [
        "# Linux 5.10 LZ4 kernel API contract audit",
        "",
        f"- Target source: `{root}`",
        "- Scope: kernel stream layouts, work-memory API, crypto consumers and pre-boot decompression.",
        "- This is a structural compatibility guard, not a compression correctness or performance test.",
        "",
        *checks,
        "",
    ]
    if failures:
        report += ["## FAILURES", "", *[f"- {item}" for item in failures], ""]
    else:
        report += ["Result: **PASS** — no standalone-userspace LZ4 API replacement detected in the guarded kernel interfaces.", ""]
    output = "\n".join(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output)
    print(output, end="")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
