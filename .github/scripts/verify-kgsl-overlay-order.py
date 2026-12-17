#!/usr/bin/env python3
"""Fail early when top-level DT properties follow child nodes in KGSL overlays."""
from __future__ import annotations
import re
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("usage: verify-kgsl-overlay-order.py OVERLAY.dtsi")

path = Path(sys.argv[1])
source = path.read_text()

def block_for(label: str) -> str:
    match = re.search(rf"&{re.escape(label)}\s*\{{", source)
    if not match:
        raise SystemExit(f"missing &{label} overlay block")
    start = match.end()
    depth = 1
    for end, char in enumerate(source[start:], start):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start:end]
    raise SystemExit(f"unterminated &{label} overlay block")

def check(label: str) -> None:
    body = block_for(label)
    depth = 1
    seen_child = False
    for number, raw in enumerate(body.splitlines(), 1):
        line = re.sub(r"/\*.*?\*/", "", raw).strip()
        if not line or line.startswith("//"):
            continue
        if depth == 1:
            opens_child = "{" in line
            # Inline DTS child nodes may contain properties and end in `;`.
            is_child_decl = opens_child and not line.startswith(("/delete-property/", "/omit-if-no-ref/"))
            is_property = line.endswith(";") or line.startswith("/delete-property/")
            if is_property and not is_child_decl and seen_child:
                raise SystemExit(
                    f"{path}: &{label} has a property after a child node near block line {number}: {line}"
                )
            if is_child_decl:
                seen_child = True
        depth += raw.count("{") - raw.count("}")
    print(f"PASS: &{label} top-level properties precede child nodes")

for node in ("gpu", "gmu"):
    check(node)
