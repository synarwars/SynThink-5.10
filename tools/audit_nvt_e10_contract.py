#!/usr/bin/env python3
"""Report whether the built-in generic NT36xxx path meets the Beryllium NVT E10 vendor contract.

This is a read-only source/DT audit. A successful process exit means the audit
ran, NOT that NVT E10 support passed. The JSON status is the acceptance result.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read(root: Path, rel: str) -> str:
    path = root / rel
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel-root", type=Path, required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    root = args.kernel_root

    driver = read(root, "drivers/input/touchscreen/nt36xxx.c")
    binding = read(root, "Documentation/devicetree/bindings/input/touchscreen/nt36xxx.yaml")
    dts = read(root, "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts")
    firmware = read(root, "drivers/input/touchscreen/nt36xxx_fw_update.c")
    checks = {
        "rom_vendor_of_compatible": "novatek,NVT-ts" in driver and "novatek,NVT-ts" in dts,
        "vendor_compatible_binding": "novatek,NVT-ts" in binding,
        "e10_vddio_rail": "vddio" in driver and "vddio-supply" in dts,
        "e10_lab_rail": "lab" in driver.lower() and "lab-supply" in dts,
        "e10_ibb_rail": "ibb" in driver.lower() and "ibb-supply" in dts,
        "balanced_irq_wake": "enable_irq_wake(" in driver and "disable_irq_wake(" in driver,
        "gesture_packet_path": any(token in driver for token in (
            "nvt_ts_wakeup_gesture_report", "GESTURE_DOUBLE_CLICK", "KEY_WAKEUP"
        )),
        "e10_firmware_revision_selection": (
            "novatek_nt36672_e10_hw01.fw" in firmware
            and "novatek_nt36672_e10_hw02.fw" in firmware
        ),
    }
    missing = [name for name, passed in checks.items() if not passed]
    report = {
        "scope": "read-only source/DT markers; not a runtime test",
        "target": "POCO F1 Beryllium / NVT NT36672 E10",
        "status": "STATIC_CONTRACT_MARKERS_PRESENT" if not missing else "BLOCKED",
        "checks": checks,
        "missing_contracts": missing,
        "interpretation": (
            "Static markers are present; probe, firmware validity, gesture behavior and hardware tests remain required."
            if not missing else
            "The generic NT36xxx compile path is not a complete NVT E10 vendor port. Do not claim E10, DT2W or DT2S support."
        ),
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
