#!/usr/bin/env python3
"""Port the FT5452 wake-gesture RFC to the pinned Linux 5.10 I2C driver.

FT5452 and FT8719 intentionally use separate gesture implementations:
FT5452 uses the firmware gesture mask (D1) and a separate input device;
FT8719 retains its Beryllium vendor D1/D2/D5-D8 sequence.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys


MARKER = "SYNTHINK_FT5452_GESTURE_PORT_V1"


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    return text.replace(old, new, 1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("kernel_dir", type=Path)
    args = parser.parse_args()
    root = args.kernel_dir.resolve()
    driver_path = root / "drivers/input/touchscreen/edt-ft5x06.c"
    binding_path = root / "Documentation/devicetree/bindings/input/touchscreen/edt-ft5x06.yaml"
    driver = driver_path.read_text()
    binding = binding_path.read_text()

    required = (
        MARKER, "has_wake_gestures", "GESTURE_REGISTER_MASK",
        "edt_ft5x06_ts_setup_gestures", "event-tap-double",
        "edt_ft5x06_ts_set_gesture_mode",
    )
    if MARKER in driver:
        missing = [token for token in required if token not in driver]
        if missing:
            raise SystemExit(f"partial FT5452 port detected; missing {missing}")
        if "event-tap-double" not in binding:
            raise SystemExit("FT5452 driver port exists but DT binding event schema is missing")
        print("FT5452 gesture port already applied and verified.")
        return 0

    if "edt_ft5452_data" not in driver or "edt_ft8719_data" not in driver:
        raise SystemExit("FT5452/FT8719 match data must be applied before FT5452 gesture port")
    if "edt_ft5x06_disable_wakeup" not in driver:
        raise SystemExit("FT8719 wakeup cleanup helper must be applied before FT5452 gesture port")

    if "#include <linux/property.h>" not in driver:
        driver = replace_once(
            driver,
            "#include <linux/module.h>\n",
            "#include <linux/module.h>\n#include <linux/property.h>\n",
            "property header",
        )
    driver = replace_once(
        driver,
        "#define PMOD_REGISTER_OPMODE\t\t0xa5\n",
        "#define PMOD_REGISTER_OPMODE\t\t0xa5\n\n"
        "/* SYNTHINK_FT5452_GESTURE_PORT_V1: FT5452 firmware gesture protocol */\n"
        "#define GESTURE_REGISTER_EN\t\t0xd0\n"
        "#define GESTURE_REGISTER_MASK\t\t0xd1\n"
        "#define GESTURE_REGISTER_OUTPUT\t\t0xd3\n"
        "#define GESTURE_ID_DOUBLE_TAP\t\t0x24\n"
        "#define GESTURE_ID_FIRST\t\t0x20\n",
        "FT5452 gesture registers",
    )
    driver = replace_once(
        driver,
        "enum edt_pmode {\n",
        "struct edt_ft5x06_gesture {\n"
        "\tconst char *node;\n"
        "\tu8 id;\n"
        "};\n\n"
        "static const struct edt_ft5x06_gesture edt_ft5x06_gestures[] = {\n"
        "\t{ \"event-tap-double\", GESTURE_ID_DOUBLE_TAP },\n"
        "};\n\nenum edt_pmode {\n",
        "FT5452 gesture event table",
    )
    driver = replace_once(
        driver,
        "struct edt_ft5x06_ts_data {\n\tstruct i2c_client *client;\n\tstruct input_dev *input;\n",
        "struct edt_ft5x06_ts_data {\n"
        "\tstruct i2c_client *client;\n"
        "\tstruct input_dev *input;\n"
        "\tstruct input_dev *gesture_input;\n",
        "gesture input device field",
    )
    driver = replace_once(
        driver,
        "\tbool factory_mode;\n",
        "\tbool factory_mode;\n"
        "\tbool in_gesture_mode;\n",
        "gesture mode state field",
    )
    driver = replace_once(
        driver,
        "\tint report_rate;\n\tint max_support_points;\n",
        "\tint report_rate;\n"
        "\tint max_support_points;\n"
        "\tunsigned int gesture_code[ARRAY_SIZE(edt_ft5x06_gestures)];\n"
        "\tu8 gesture_mask;\n",
        "gesture code and mask fields",
    )
    driver = replace_once(
        driver,
        "struct edt_i2c_chip_data {\n\tint  max_support_points;\n\tbool has_gesture;\n};\n",
        "struct edt_i2c_chip_data {\n"
        "\tint  max_support_points;\n"
        "\tbool has_gesture;\n"
        "\tbool has_wake_gestures;\n"
        "};\n\n"
        "static void edt_ft5x06_ts_report_gesture(struct edt_ft5x06_ts_data *tsdata);\n",
        "chip gesture capability field",
    )
    driver = replace_once(
        driver,
        "\tint error;\n\n\tswitch (tsdata->version) {",
        "\tint error;\n\n"
        "\tif (tsdata->in_gesture_mode) {\n"
        "\t\tedt_ft5x06_ts_report_gesture(tsdata);\n"
        "\t\treturn IRQ_HANDLED;\n"
        "\t}\n\n"
        "\tswitch (tsdata->version) {",
        "FT5452 gesture IRQ dispatch",
    )

    helper_anchor = "\treturn rdbuf[0];\n}\n\nstruct edt_ft5x06_attribute {"
    helper_code = """\treturn rdbuf[0];
}

static int edt_ft5x06_ts_set_gesture_mode(struct edt_ft5x06_ts_data *tsdata,
                                          bool enable)
{
    int error;

    if (enable) {
        error = edt_ft5x06_register_write(tsdata, GESTURE_REGISTER_MASK,
                                          tsdata->gesture_mask);
        if (error)
            return error;
    } else {
        /* Drain a pending gesture IRQ before leaving gesture mode. */
        synchronize_irq(tsdata->client->irq);
    }

    error = edt_ft5x06_register_write(tsdata, GESTURE_REGISTER_EN, enable);
    if (error)
        return error;

    tsdata->in_gesture_mode = enable;
    return 0;
}

static void edt_ft5x06_ts_report_gesture(struct edt_ft5x06_ts_data *tsdata)
{
    struct device *dev = &tsdata->client->dev;
    unsigned int code = KEY_RESERVED;
    int id;
    int i;

    id = edt_ft5x06_register_read(tsdata, GESTURE_REGISTER_OUTPUT);
    if (id < 0) {
        dev_err_ratelimited(dev, "Unable to fetch FT5452 gesture: %d\\n", id);
        return;
    }

    for (i = 0; i < ARRAY_SIZE(edt_ft5x06_gestures); i++) {
        if (edt_ft5x06_gestures[i].id == id) {
            code = tsdata->gesture_code[i];
            break;
        }
    }

    if (code == KEY_RESERVED) {
        dev_dbg(dev, "Unhandled FT5452 gesture %#x\\n", id);
        return;
    }

    input_report_key(tsdata->gesture_input, code, 1);
    input_sync(tsdata->gesture_input);
    input_report_key(tsdata->gesture_input, code, 0);
    input_sync(tsdata->gesture_input);
}

/* Input open/close controls display blanking gesture mode. */
static int edt_ft5x06_ts_open(struct input_dev *input)
{
    struct edt_ft5x06_ts_data *tsdata = input_get_drvdata(input);

    if (!tsdata->in_gesture_mode)
        return 0;

    return edt_ft5x06_ts_set_gesture_mode(tsdata, false);
}

static void edt_ft5x06_ts_close(struct input_dev *input)
{
    struct edt_ft5x06_ts_data *tsdata = input_get_drvdata(input);
    struct device *dev = &tsdata->client->dev;
    int error;

    if (!device_may_wakeup(dev))
        return;

    error = edt_ft5x06_ts_set_gesture_mode(tsdata, true);
    if (error)
        dev_warn(dev, "Failed to enter FT5452 gesture mode: %d\\n", error);
}

static int edt_ft5x06_ts_setup_gestures(struct edt_ft5x06_ts_data *tsdata)
{
    struct device *dev = &tsdata->client->dev;
    struct input_dev *input = NULL;
    struct fwnode_handle *child;
    unsigned int code;
    int error;
    int i;

    for (i = 0; i < ARRAY_SIZE(edt_ft5x06_gestures); i++) {
        const struct edt_ft5x06_gesture *gesture = &edt_ft5x06_gestures[i];

        child = device_get_named_child_node(dev, gesture->node);
        if (!child)
            continue;

        error = fwnode_property_read_u32(child, "linux,code", &code);
        fwnode_handle_put(child);
        if (error) {
            dev_err(dev, "%s: failed to read linux,code: %d\\n",
                    gesture->node, error);
            return error;
        }

        if (code == KEY_RESERVED)
            continue;

        if (!input) {
            input = devm_input_allocate_device(dev);
            if (!input)
                return -ENOMEM;

            input->name = "edt-ft5x06 gestures";
            input->id.bustype = BUS_I2C;
        }

        input_set_capability(input, EV_KEY, code);
        tsdata->gesture_code[i] = code;
        tsdata->gesture_mask |= BIT(gesture->id - GESTURE_ID_FIRST);
    }

    if (!input)
        return 0;

    tsdata->gesture_input = input;
    return input_register_device(input);
}

struct edt_ft5x06_attribute {"""
    driver = replace_once(driver, helper_anchor, helper_code, "FT5452 gesture helpers")

    probe_anchor = "\ttouchscreen_parse_properties(input, true, &tsdata->prop);\n"
    probe_insert = """\ttouchscreen_parse_properties(input, true, &tsdata->prop);

    if (chip_data->has_wake_gestures &&
        device_property_read_bool(&client->dev, "wakeup-source")) {
        error = edt_ft5x06_ts_setup_gestures(tsdata);
        if (error)
            return error;

        if (tsdata->gesture_input) {
            error = device_init_wakeup(&client->dev, true);
            if (error)
                return error;

            error = devm_add_action_or_reset(&client->dev,
                                             edt_ft5x06_disable_wakeup,
                                             &client->dev);
            if (error)
                return error;

            input->open = edt_ft5x06_ts_open;
            input->close = edt_ft5x06_ts_close;
        }
    }
"""
    driver = replace_once(driver, probe_anchor, probe_insert, "FT5452 gesture probe setup")
    driver = replace_once(
        driver,
        "\ti2c_set_clientdata(client, tsdata);\n",
        "\ti2c_set_clientdata(client, tsdata);\n"
        "\tinput_set_drvdata(input, tsdata);\n",
        "main input driver data",
    )

    suspend_old = "\tif (device_may_wakeup(dev))\n\t\treturn 0;\n"
    suspend_new = """\tif (device_may_wakeup(dev)) {
        if (!tsdata->gesture_input || tsdata->in_gesture_mode)
            return 0;

        return edt_ft5x06_ts_set_gesture_mode(tsdata, true);
    }
"""
    if driver.count(suspend_old) != 2:
        raise SystemExit(
            f"FT5452 suspend/resume anchors: expected 2, found {driver.count(suspend_old)}"
        )
    driver = driver.replace(suspend_old, suspend_new, 1)
    resume_new = """\tif (device_may_wakeup(dev)) {
        if (!tsdata->in_gesture_mode)
            return 0;

        mutex_lock(&tsdata->input->mutex);
        if (tsdata->input->users)
            ret = edt_ft5x06_ts_set_gesture_mode(tsdata, false);
        mutex_unlock(&tsdata->input->mutex);
        return ret;
    }
"""
    driver = driver.replace(suspend_old, resume_new, 1)

    ft5452_old = """static const struct edt_i2c_chip_data edt_ft5452_data = {
\t.max_support_points = 5,
};"""
    ft5452_new = """static const struct edt_i2c_chip_data edt_ft5452_data = {
\t.max_support_points = 5,
\t.has_wake_gestures = true,
};"""
    driver = replace_once(driver, ft5452_old, ft5452_new, "FT5452-only gesture capability")

    schema_anchor = "additionalProperties: false\n"
    schema_insert = """patternProperties:
  "^event-tap-double$":
    type: object
    $ref: ../input.yaml#
    properties:
      linux,code: true
    required:
      - linux,code
    additionalProperties: false

additionalProperties: false
"""
    binding = replace_once(binding, schema_anchor, schema_insert, "FT5452 DT gesture event schema")

    driver_path.write_text(driver)
    binding_path.write_text(binding)

    checks = (
        MARKER, "GESTURE_REGISTER_MASK", "GESTURE_REGISTER_OUTPUT",
        "edt_ft5x06_ts_setup_gestures", "edt_ft5x06_ts_set_gesture_mode",
        "has_wake_gestures = true", "input->open = edt_ft5x06_ts_open",
        "input->close = edt_ft5x06_ts_close",
    )
    for token in checks:
        if token not in driver:
            raise SystemExit(f"FT5452 port verification failed: {token}")
    if driver.count(".has_wake_gestures = true") != 1:
        raise SystemExit("FT5452 gesture capability must be enabled exactly once")
    print("FT5452 gesture protocol port applied: mask D1, enable D0, report D3/0x24, separate input device and PM lifecycle.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
