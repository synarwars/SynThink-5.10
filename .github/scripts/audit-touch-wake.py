#!/usr/bin/env python3
"""Static safety audit for Beryllium NVT/FTS wake-gesture integration.

This checks source structure after patches have been applied. It is not a
substitute for firmware protocol review, IRQ/suspend testing, or hardware tests.
"""
from __future__ import annotations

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
    if len(sys.argv) != 2:
        raise SystemExit("usage: audit-touch-wake.py KERNEL_SOURCE")
    root = pathlib.Path(sys.argv[1])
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
    gesture_flag = ".has_gesture = true"
    ft8719_start = fts.find("edt_ft8719_data = {")
    ft8719_end = fts.find("};", ft8719_start)
    if ft8719_start < 0 or ft8719_end < 0:
        raise SystemExit("FT8719 chip-data initializer not found")
    gesture_pos = fts.find(gesture_flag)
    print(
        f"DEBUG FT8719 gesture flag: count={fts.count(gesture_flag)} "
        f"start={ft8719_start} flag={gesture_pos} end={ft8719_end} "
        f"block={fts[ft8719_start:ft8719_end]!r}"
    )
    if fts.count(gesture_flag) != 1 or not (
        ft8719_start < gesture_pos < ft8719_end
    ):
        raise SystemExit("FT8719 must be the sole match data enabling its vendor gesture path")
    print("PASS FT8719 alone enables its vendor gesture capability")
    require("FT5452/FT8719 OF matches remain distinct", fts, (
        '"focaltech,ft5452", .data = &edt_ft5452_data',
        '"focaltech,ft8719", .data = &edt_ft8719_data',
    ))

    fts_suspend = function_body(fts, "edt_ft5x06_ts_suspend")
    fts_resume = function_body(fts, "edt_ft5x06_ts_resume")
    fts_irq = function_body(fts, "edt_ft5x06_ts_isr")
    fts5452_mode = function_body(fts, "edt_ft5x06_ts_set_gesture_mode")
    fts5452_report = function_body(fts, "edt_ft5x06_ts_report_gesture")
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
        "has_wake_gestures", "gesture_input", "edt_ft5x06_ts_set_gesture_mode",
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

    print("NOTE: static structure only; no firmware, IRQ electrical, suspend-current, or device behavior is proven.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
