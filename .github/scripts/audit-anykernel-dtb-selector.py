#!/usr/bin/env python3
"""Validate the AnyKernel recovery-time Beryllium DTB selector.

This is a static contract check: it proves selector coverage and package naming,
not that the chosen DTB contains the correct hardware tree or boots on-device.
"""
from __future__ import annotations
import argparse
import re
from pathlib import Path

EXPECTED = {
    (60, 131072): "sdm845-xiaomi-beryllium-p0-v2.dtb",
    (60, 131073): "sdm845-xiaomi-beryllium-p0-v2.1.dtb",
    (61, 131073): "sdm845-xiaomi-beryllium-p1-v2.1.dtb",
    (62, 131073): "sdm845-xiaomi-beryllium-p2-v2.1-gua.dtb",
    (68, 131073): "sdm845-xiaomi-beryllium-p2-v2.1.dtb",
    (69, 131073): "sdm845-xiaomi-beryllium.dtb",
}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("installer", type=Path)
    ap.add_argument("--payload-dir", type=Path)
    args = ap.parse_args()
    text = args.installer.read_text()
    if "read_be32_hex" not in text or "qcom,board-id" not in text or "qcom,msm-id" not in text:
        raise SystemExit("installer does not read both live FDT identity properties")
    if '*)' not in text or 'Refusing to flash a guessed DTB.' not in text:
        raise SystemExit("installer must fail closed for unknown board identities")

    found = {}
    for line in text.splitlines():
        match = re.search(r'^\s*(\d+):(\d+)\)\s+selected_dtb="([^"]+)"\s*;;', line)
        if match:
            key = (int(match.group(1)), int(match.group(2)))
            if key in found:
                raise SystemExit(f"duplicate board identity selector: {key}")
            found[key] = match.group(3)

    if found != EXPECTED:
        raise SystemExit(f"DTB selector map mismatch; expected={EXPECTED}, found={found}")

    names = set(EXPECTED.values())
    if len(names) != 6:
        raise SystemExit("expected six distinct DTB payload names")
    if args.payload_dir:
        missing = sorted(name for name in names if not (args.payload_dir / name).is_file())
        if missing:
            raise SystemExit("recovery payload is missing selected DTBs: " + ", ".join(missing))

    print("PASS: all six Beryllium board/MSM identities map to the expected distinct DTB filenames.")
    print("PASS: unknown identities fail closed; selector reads the live recovery FDT.")
    if args.payload_dir:
        print("PASS: every runtime-selectable DTB exists in the recovery payload directory.")
    print("NOTE: selector coverage does not validate DTB hardware contents or physical boot.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
