#!/usr/bin/env python3
"""Report whether generated Beryllium board DTS profiles contain real deltas."""
from __future__ import annotations
import argparse
import hashlib
import re
from pathlib import Path

PROFILES = (
    "sdm845-xiaomi-beryllium.dts",
    "sdm845-xiaomi-beryllium-p0-v2.dts",
    "sdm845-xiaomi-beryllium-p0-v2.1.dts",
    "sdm845-xiaomi-beryllium-p1-v2.1.dts",
    "sdm845-xiaomi-beryllium-p2-v2.1.dts",
    "sdm845-xiaomi-beryllium-p2-v2.1-gua.dts",
)
IDENTITY = re.compile(r"^\s*qcom,(?:board-id|msm-id)\s*=\s*<[^>]+>;\s*$", re.M)
P0_OVERLAY = re.compile(
    r"/\* Exact P0 v2 hardware deltas recovered from the ArrowOS 4\.9 DTB\. \*/"
    r"\s*&spmi_bus\s*\{.*?\};\s*&apps_smmu\s*\{.*?\};"
    r"\s*&gcc\s*\{.*?\};", re.S
)

def normalize(text: str) -> str:
    text = IDENTITY.sub("", text)
    text = P0_OVERLAY.sub("", text)
    return re.sub(r"\s+", " ", text).strip()

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dts_dir")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    root = Path(args.dts_dir)
    missing = [name for name in PROFILES if not (root / name).is_file()]
    if missing:
        raise SystemExit("missing generated board profiles: " + ", ".join(missing))
    hashes = {}
    for name in PROFILES:
        payload = normalize((root / name).read_text())
        hashes[name] = hashlib.sha256(payload.encode()).hexdigest()
    groups: dict[str, list[str]] = {}
    for name, digest in hashes.items():
        groups.setdefault(digest, []).append(name)
    lines = [
        "# Beryllium DTB profile differentiation audit",
        "",
        "This is a source-profile differentiation check, not a comparison against ROM golden FDTs.",
        "Board/MSM identity properties and the known P0 v2 SPMI/SMMU/GCC overlay are excluded.",
        "",
        "## Normalized profile groups",
        "",
    ]
    for digest, names in groups.items():
        lines.append("- SHA256 " + digest)
        lines.extend("  - " + name for name in names)
    duplicates = [names for names in groups.values() if len(names) > 1]
    if duplicates:
        lines += [
            "",
            "## Result: IDENTITY-ONLY PROFILES DETECTED",
            "",
            "At least two generated profiles have identical normalized hardware payloads. "
            "Do not treat these as fully ported board-revision DTBs or use them as evidence "
            "that board-specific pinctrl, PMIC, reserved-memory, clocks, regulators, or "
            "peripheral deltas match the ROM.",
        ]
    else:
        lines += ["", "## Result: profile payloads differ", "",
                  "Differences still require semantic validation against the five ROM golden FDTs."]
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
