#!/usr/bin/env python3
"""Compare upstream LZ4 v1.10.0 contracts with the pinned Linux 5.10 kernel port.

This is an evidence report, not an automatic source overlay. Upstream LZ4 is a
portable userspace library; the Linux kernel has allocator, preboot and crypto
consumer contracts which must be preserved during any backport.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys


def read(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"required source file missing: {path}")
    return path.read_text(errors="replace")


def has(text: str, pattern: str) -> bool:
    return re.search(pattern, text, re.MULTILINE | re.DOTALL) is not None


def mark(ok: bool) -> str:
    return "PRESENT" if ok else "ABSENT"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("kernel_dir", type=Path)
    parser.add_argument("upstream_dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-commit", required=True)
    args = parser.parse_args()

    kernel = args.kernel_dir.resolve()
    upstream = args.upstream_dir.resolve()
    actual_commit = subprocess.check_output(
        ["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual_commit != args.expected_commit:
        raise SystemExit(
            f"upstream LZ4 revision mismatch: expected {args.expected_commit}, got {actual_commit}"
        )

    kh = read(kernel / "include/linux/lz4.h")
    kcomp = read(kernel / "lib/lz4/lz4_compress.c")
    khc = read(kernel / "lib/lz4/lz4hc_compress.c")
    kdecomp = read(kernel / "lib/lz4/lz4_decompress.c")
    preboot = read(kernel / "lib/decompress_unlz4.c")
    kcrypto = read(kernel / "crypto/lz4.c")
    khcrypto = read(kernel / "crypto/lz4hc.c")

    uh = read(upstream / "lib/lz4.h")
    uhc = read(upstream / "lib/lz4hc.h")
    uc = read(upstream / "lib/lz4.c")
    uhcc = read(upstream / "lib/lz4hc.c")

    checks = [
        ("Kernel concrete LZ4_stream_t union", has(kh, r"typedef\\s+union\\s*\\{[^}]*\\}\\s*LZ4_stream_t\\s*;")),
        ("Upstream LZ4_stream_t public typedef", has(uh, r"typedef\\s+union\\s+LZ4_stream_u\\s+LZ4_stream_t")),
        ("Kernel concrete LZ4_streamHC_t union", has(kh, r"typedef\\s+union\\s*\\{[^}]*\\}\\s*LZ4_streamHC_t\\s*;")),
        ("Upstream LZ4_streamHC_t public typedef", has(uhc, r"typedef\\s+union\\s+LZ4_streamHC_u\\s+LZ4_streamHC_t")),
        ("Kernel LZ4_MEM_COMPRESS sizing macro", has(kh, r"#define\\s+LZ4_MEM_COMPRESS\\s+LZ4_STREAMSIZE")),
        ("Upstream LZ4_MEM_COMPRESS kernel macro", has(uh + uhc, r"#define\\s+LZ4_MEM_COMPRESS")),
        ("Kernel LZ4HC_MEM_COMPRESS sizing macro", has(kh, r"#define\\s+LZ4HC_MEM_COMPRESS\\s+LZ4_STREAMHCSIZE")),
        ("Upstream LZ4HC_MEM_COMPRESS kernel macro", has(uh + uhc, r"#define\\s+LZ4HC_MEM_COMPRESS")),
        ("Kernel PREBOOT fast decompressor caller", has(preboot, r"LZ4_decompress_fast\\s*\\(")),
        ("Upstream LZ4_decompress_fast implementation", has(uc, r"int\\s+LZ4_decompress_fast\\s*\\(")),
        ("Upstream marks fast decompression deprecated/unsafe", has(uh, r"LZ4_decompress_fast\\(\\).*deprecated|deprecated.*LZ4_decompress_fast")),
        ("Kernel compression implementation includes linux/lz4.h", has(kcomp + khc, r'#include\\s+[<"]linux/lz4\\.h[>"]')),
        ("Upstream compression implementation includes portable lz4.h", has(uc + uhcc, r'#include\\s+"lz4\\.h"')),
        ("Kernel crypto uses LZ4_MEM_COMPRESS", has(kcrypto, r"vmalloc\\s*\\(\\s*LZ4_MEM_COMPRESS\\s*\\)")),
        ("Kernel crypto uses LZ4HC_MEM_COMPRESS", has(khcrypto, r"vmalloc\\s*\\(\\s*LZ4HC_MEM_COMPRESS\\s*\\)")),
        ("Kernel safe decompressor implementation", has(kdecomp, r"LZ4_decompress_safe\\s*\\(")),
    ]

    lines = [
        "# Upstream LZ4 v1.10.0 → Linux 5.10 port compatibility audit",
        "",
        f"- Upstream repository: https://github.com/lz4/lz4/tree/v1.10.0",
        f"- Pinned upstream commit: `{actual_commit}`",
        f"- Target kernel tree: `{kernel}`",
        "- Scope: public stream declarations, kernel work-memory macros, compression/decompression callers, crypto and PREBOOT consumers.",
        "- This report is a source-contract comparison; it does not claim codec correctness, performance, or a completed backport.",
        "",
        "## Contract inventory",
        "",
    ]
    for name, ok in checks:
        lines.append(f"- **{mark(ok)}** — {name}")

    lines += [
        "",
        "## Integration decision",
        "",
        "Do **not** replace `include/linux/lz4.h`, `lib/lz4/*` or the PREBOOT decompressor by copying the portable upstream files wholesale. The kernel has its own work-memory sizing API and consumers in crypto and the freestanding boot decompressor. Upstream's fast decoder is retained but explicitly deprecated as unsafe; PREBOOT currently calls it, so changing that path requires a bounded-input design and boot-image compatibility tests.",
        "",
        "A safe v1.10.0 backport must be a reviewed kernel-adapted port: preserve the kernel-facing stream layouts and memory sizing contract, update both normal and HC implementations together, preserve crypto allocation semantics, keep PREBOOT freestanding, and add compression/decompression corpus tests plus boot decompression tests. No production LZ4 source is modified by this audit.",
        "",
        "## Current disposition",
        "",
        "**Audit only — LZ4 v1.10.0 source is pinned and compared; the kernel's in-tree LZ4 implementation remains unchanged.**",
        "",
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines))
    print("\n".join(lines), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
