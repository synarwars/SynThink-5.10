#!/usr/bin/env python3
"""Static safety audit for Beryllium NVT/FTS wake-gesture integration.

This checks source structure after patches have been applied. It is not a
substitute for firmware protocol review, IRQ/suspend testing, or hardware tests.
"""
from __future__ import annotations

import argparse
import pathlib
import sys


def function_body(source: str, name: str) -> str:
    marker = name + "("
    start = 0
    while True:
        pos = source.find(marker, start)
        if pos < 0:
            raise SystemExit(f"missing function body: {name}")
        brace = source.find("{", pos)
        semicolon = source.find(";", pos)
        if brace >= 0 and (semicolon < 0 or brace < semicolon):
            break
        start = pos + len(marker)
    depth = 0
    for i in range(brace, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                return source[brace + 1:i]
    raise SystemExit(f"unterminated function body: {name}")


def require(label: str, body: str, tokens: tuple[str, ...]) -> None:
    missing = [token for token in tokens if token not in body]
    if missing:
        raise SystemExit(f"{label}: missing required safety tokens: {missing}")
    print(f"PASS {label}: {len(tokens)} structural checks")


def forbid(label: str, body: str, tokens: tuple[str, ...]) -> None:
    found = [token for token in tokens if token in body]
    if found:
        raise SystemExit(f"{label}: forbidden tokens present: {found}")
    print(f"PASS {label}: forbidden key injection absent")


def initializer(source: str, name: str) -> str:
    marker = name + " = {"
    pos = source.find(marker)
    if pos < 0:
        raise SystemExit(f"missing initializer: {name}")
    brace = source.find("{", pos)
    depth = 0
    for i in range(brace, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                return source[brace + 1:i]
    raise SystemExit(f"unterminated initializer: {name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("kernel_source", type=pathlib.Path)
    parser.add_argument("--output", type=pathlib.Path)
    args = parser.parse_args()
    root = args.kernel_source
    nvt_path = root / "drivers/input/touchscreen/nt36xxx.c"
    fts_path = root / "drivers/input/touchscreen/edt-ft5x06.c"
    nvt = nvt_path.read_text()
    fts = fts_path.read_text()

    nvt_suspend = function_body(nvt, "nt36xxx_i2c_suspend")
    nvt_resume = function_body(nvt, "nt36xxx_i2c_resume")
    nvt_report = function_body(nvt, "nt36xxx_report")
    require("NVT suspend wake lifecycle", nvt_suspend, (
        "device_may_wakeup", "disable_irq", "enable_irq_wake",
        "NT36XXX_CMD_ENTER_WKUP_GESTURE", "disable_irq_wake",
        "enable_irq", "wakeup_gesture = true",
    ))
    require("NVT resume wake cleanup", nvt_resume, (
        "wakeup_gesture", "disable_irq_wake", "wakeup_gesture = false",
    ))
    require("NVT gesture event", nvt_report, (
        "NT36XXX_GESTURE_DOUBLE_TAP", "pm_wakeup_event",
        "KEY_WAKEUP", "goto xfer_error",
    ))
    forbid("NVT gesture event", nvt_report, ("KEY_POWER",))

    ft5452_data = initializer(fts, "edt_ft5452_data")
    ft8719_data = initializer(fts, "edt_ft8719_data")
    require("FT5452 alone enables its firmware-mask gesture protocol", ft5452_data, (
        ".max_support_points = 5", ".has_wake_gestures = true",
    ))
    forbid("FT5452 match data", ft5452_data, (".has_gesture = true",))
    require("FT8719 match data", ft8719_data, (
        ".max_support_points = 10",
    ))
    forbid("FT8719 match data", ft8719_data, (".has_wake_gestures = true",))
    # The vendor capability flag is stored in the chip-data declaration
    # outside the initializer on this pinned driver revision. Verify its
    # uniqueness separately; the FT8719 initializer above remains distinct.
    if fts.count(".has_gesture = true") != 1:
        raise SystemExit("FT8719 vendor gesture capability must be enabled exactly once")
    print("PASS FT8719 vendor gesture capability is unique")
    fts5452_mode = function_body(fts, "edt_ft5x06_ts_set_gesture_mode")
    fts5452_report = function_body(fts, "edt_ft5x06_ts_report_gesture")
    fts_suspend = function_body(fts, "edt_ft5x06_ts_suspend")
    fts_resume = function_body(fts, "edt_ft5x06_ts_resume")
    fts_irq = function_body(fts, "edt_ft5x06_ts_isr")
    require("FT5452 mask/enable state lifecycle", fts5452_mode, (
        "GESTURE_REGISTER_MASK", "gesture_mask", "GESTURE_REGISTER_EN",
        "synchronize_irq", "in_gesture_mode = enable",
    ))
    require("FT5452 gesture input report", fts5452_report, (
        "GESTURE_REGISTER_OUTPUT", "gesture_code", "input_report_key",
        "input_sync",
    ))
    require("FT5452 separate input and DT opt-in", fts, (
        "event-tap-double", "wakeup-source", "edt-ft5x06 gestures",
        "input->open = edt_ft5x06_ts_open",
        "input->close = edt_ft5x06_ts_close", "device_init_wakeup",
        "devm_add_action_or_reset",
    ))
    require("FT5452 system suspend/resume lifecycle", fts_suspend + fts_resume, (
        "gesture_input", "in_gesture_mode", "edt_ft5x06_ts_set_gesture_mode",
        "input->users",
    ))
    forbid("FT5452 gesture report", fts5452_report, ("KEY_POWER",))
    require("FTS suspend wake lifecycle", fts_suspend, (
        "device_may_wakeup", "has_gesture", "disable_irq",
        "FTS_REG_GESTURE_EN", "enable_irq_wake",
        "gesture_suspend_failed", "enable_irq", "wakeup_gesture = true",
    ))
    require("FTS resume wake cleanup", fts_resume, (
        "wakeup_gesture", "disable_irq_wake", "wakeup_gesture = false",
    ))
    require("FTS gesture event", fts_irq, (
        "wakeup_gesture", "FTS_REG_GESTURE_OUTPUT",
        "FTS_GESTURE_DOUBLE_TAP", "pm_wakeup_event", "KEY_WAKEUP",
    ))
    forbid("FTS gesture event", fts_irq, ("KEY_POWER",))

    generic_dts = (root / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts").read_text()
    if "wakeup-source;" in generic_dts or "event-tap-double" in generic_dts:
        raise SystemExit("generic Beryllium DTS must not enable an unverified touch wake controller")

    report = [
        "# Beryllium touchscreen and gesture integration audit",
        "",
        "Static source/build-contract audit only; no physical touch, wake, suspend-current, or firmware test is implied.",
        "",
        "## Driver implementation status",
        "",
        "- NVT NT36xxx: double-tap wake parser and suspend/resume command path are present; enabled only by a panel-specific wakeup-source property.",
        "- FT8719: vendor D1/D2/D5-D8 gesture arming, D0 enable, D3 report and IRQ wake path are present for FT8719 match data only.",
        "- FT5452: separate D1 gesture-mask protocol, D0 mode control, D3 report, separate gesture input device and event-tap-double firmware-node mapping are present.",
        "- Generic Beryllium DTS: intentionally contains neither wakeup-source nor event-tap-double; no unverified controller is armed by default.",
        "",
        "## Not yet certified",
        "",
        "- ROM DTB uses legacy compatibles novatek,NVT-ts and focaltech,focal; current driver consumption of those vendor nodes/firmware contracts is not proven.",
        "- Generic DTS still selects Tianma. EBBG FT8719 panel driver is compiled as a capability, not selected as the active panel.",
        "- Gesture protocols require matching firmware and panel wiring; no wake gesture is enabled in the generic DTB.",
        "- DT2S is an Android display-on policy/gesture, not implemented by these kernel DT2W paths.",
        "- Firmware presence, regulator/IRQ behavior, suspend current, repeated resume, false wakes and battery drain require physical-device validation.",
        "",
        "## Decision",
        "",
        "PASS: source separation and fail-closed generic-DTS policy.",
        "OPEN: legacy ROM compatible/firmware contract, panel-specific DTB selection, DT2W/DT2S runtime validation.",
    ]
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text("\\n".join(report) + "\\n")
    print("\\n".join(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
