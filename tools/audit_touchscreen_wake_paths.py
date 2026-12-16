#!/usr/bin/env python3
"""Read-only static audit: target 5.10 NVT/FTS gesture and IRQ-wake readiness."""
import argparse
import json
import re
from pathlib import Path

def read(path):
    if not path.is_file():
        raise SystemExit(f"required source file missing: {path}")
    return path.read_text(encoding="utf-8", errors="replace")

def count(pattern, source):
    return len(re.findall(pattern, source, flags=re.MULTILINE))

def audit_nvt(source):
    wake_enable = count(r"\benable_irq_wake\s*\(", source)
    wake_disable = count(r"\bdisable_irq_wake\s*\(", source)
    gesture_parser = bool(re.search(
        r"(?:gesture_id|gesture_type|GESTURE_DOUBLE_CLICK|KEY_WAKEUP)", source))
    gesture_command = bool(re.search(r"NT36XXX_CMD_ENTER_WKUP_GESTURE", source))
    sleep_command = bool(re.search(r"NT36XXX_CMD_ENTER_SLEEP", source))
    ready = wake_enable > 0 and wake_disable > 0 and gesture_parser
    return {
        "driver": "nt36xxx generic NVT",
        "gesture_command_constant_or_use": gesture_command,
        "sleep_command": sleep_command,
        "gesture_packet_parser_markers": gesture_parser,
        "enable_irq_wake_calls": wake_enable,
        "disable_irq_wake_calls": wake_disable,
        "status": "READY_STATIC_ONLY" if ready else "BLOCKED",
        "reason": "Generic target path lacks a complete gesture parser and/or balanced IRQ-wake lifecycle."
    }

def audit_fts(source):
    aliases = {
        "ft5452": "focaltech,ft5452" in source,
        "ft8719": "focaltech,ft8719" in source,
    }
    wake_enable = count(r"\benable_irq_wake\s*\(", source)
    wake_disable = count(r"\bdisable_irq_wake\s*\(", source)
    gesture_parser = bool(re.search(
        r"(?:gesture_id|gesture_mode|fts_gesture_readdata|GESTURE_DOUBLECLICK)", source))
    ready = all(aliases.values()) and gesture_parser and wake_enable > 0 and wake_disable > 0
    return {
        "driver": "edt-ft5x06 generic FocalTech",
        "OF_compatible_aliases": aliases,
        "gesture_packet_parser_markers": gesture_parser,
        "enable_irq_wake_calls": wake_enable,
        "disable_irq_wake_calls": wake_disable,
        "status": "READY_STATIC_ONLY" if ready else "BLOCKED",
        "reason": "OF aliases alone do not port the vendor FT8719/FT5452 protocol, firmware/pramboot, power sequencing or gestures."
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel-root", type=Path, required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    ts = args.kernel_root / "drivers/input/touchscreen"
    report = {
        "scope": "static source markers only; no runtime or hardware claim",
        "nvt": audit_nvt(read(ts / "nt36xxx.c")),
        "fts": audit_fts(read(ts / "edt-ft5x06.c")),
        "acceptance": "BLOCKED",
        "warnings": [
            "DT2W needs verified controller firmware/protocol, IRQ wake and repeated suspend/resume tests.",
            "DT2S is display/system policy and must not be implemented by abruptly cutting panel power in the touch driver.",
            "Tianma/NT36672A NVT and EBBG/FT8719 FTS are alternate Beryllium panel variants; do not bind both to shared GPIO31/GPIO32 resources."
        ]
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
