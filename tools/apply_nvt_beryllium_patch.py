#!/usr/bin/env python3
"""Apply or validate the reviewed Beryllium NT36xxx binding/power fix.

This operates only on the disposable kernel submodule checkout used by CI.
It deliberately refuses partial or unexpected source states.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys


def replace_one(text: str, old: str, new: str, label: str,
                already_marker: str | None = None) -> str:
    count = text.count(old)
    if count == 1:
        return text.replace(old, new, 1)
    if count == 0 and already_marker and text.count(already_marker) == 1:
        return text
    raise RuntimeError(
        f"{label}: expected one original block or one already-applied marker; "
        f"found original={count}, marker={text.count(already_marker) if already_marker else 0}"
    )


def transform(root: Path) -> dict[Path, str]:
    driver_path = root / "drivers/input/touchscreen/nt36xxx.c"
    binding_path = root / "Documentation/devicetree/bindings/input/touchscreen/nt36xxx.yaml"
    dts_path = root / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts"
    for path in (driver_path, binding_path, dts_path):
        if not path.is_file():
            raise RuntimeError(f"missing target file: {path}")

    driver = driver_path.read_text()
    binding = binding_path.read_text()
    dts = dts_path.read_text()

    driver = replace_one(
        driver,
        "#define NT36XXX_NUM_SUPPLIES\t 2\n",
        "",
        "remove bulk-supply count",
        "struct regulator *vdd;",
    )
    driver = replace_one(
        driver,
        "\tstruct regulator_bulk_data *supplies;\n",
        "\tstruct regulator *vdd;\n\tstruct regulator *vio;\n",
        "replace regulator fields",
        "\tstruct regulator *vio;",
    )
    old_disable = (
        "static void nt36xxx_disable_regulators(void *data)\n"
        "{\n"
        "\tstruct nt36xxx_i2c *ts = data;\n\n"
        "\tregulator_bulk_disable(NT36XXX_NUM_SUPPLIES, ts->supplies);\n"
        "}\n"
    )
    new_regulator_helpers = (
        "static void nt36xxx_disable_regulators(void *data)\n"
        "{\n"
        "\tstruct nt36xxx_i2c *ts = data;\n\n"
        "\tif (ts->vio)\n"
        "\t\tregulator_disable(ts->vio);\n"
        "\tif (ts->vdd)\n"
        "\t\tregulator_disable(ts->vdd);\n"
        "}\n"
        "\n"
        "static int nt36xxx_enable_regulators(struct nt36xxx_i2c *ts)\n"
        "{\n"
        "\tint ret;\n\n"
        "\tif (ts->vdd) {\n"
        "\t\tret = regulator_enable(ts->vdd);\n"
        "\t\tif (ret)\n"
        "\t\t\treturn ret;\n"
        "\t}\n\n"
        "\tif (ts->vio) {\n"
        "\t\tret = regulator_enable(ts->vio);\n"
        "\t\tif (ret) {\n"
        "\t\t\tif (ts->vdd)\n"
        "\t\t\t\tregulator_disable(ts->vdd);\n"
        "\t\t\treturn ret;\n"
        "\t\t}\n"
        "\t}\n\n"
        "\treturn 0;\n"
        "}\n"
        "\n"
        "static int nt36xxx_get_optional_regulator(struct device *dev,\n"
        "\t\t\t\t\t  const char *supply,\n"
        "\t\t\t\t\t  struct regulator **reg)\n"
        "{\n"
        "\t*reg = devm_regulator_get_optional(dev, supply);\n"
        "\tif (IS_ERR(*reg)) {\n"
        "\t\tint ret = PTR_ERR(*reg);\n\n"
        "\t\t*reg = NULL;\n"
        "\t\treturn ret == -ENODEV ? 0 : ret;\n"
        "\t}\n\n"
        "\treturn 0;\n"
        "}\n"
    )
    driver = replace_one(
        driver, old_disable, new_regulator_helpers,
        "replace regulator cleanup with optional-rail helpers",
        "static int nt36xxx_get_optional_regulator(",
    )

    old_alloc = (
        "\tts->supplies = devm_kcalloc(&hw_client->dev,\n"
        "\t\t\t\t    NT36XXX_NUM_SUPPLIES,\n"
        "\t\t\t\t    sizeof(*ts->supplies),\n"
        "\t\t\t\t    GFP_KERNEL);\n"
        "\tif (!ts->supplies)\n"
        "\t\treturn -ENOMEM;\n\n"
    )
    driver = replace_one(
        driver, old_alloc, "",
        "remove bulk-supply allocation",
        "\tstruct regulator *vdd;",
    )

    old_supply_get = (
        "\t/* These supplies are optional */\n"
        "\tts->supplies[0].supply = \"vdd\";\n"
        "\tts->supplies[1].supply = \"vio\";\n"
        "\tret = devm_regulator_bulk_get(&hw_client->dev,\n"
        "\t\t\t\t\t      NT36XXX_NUM_SUPPLIES,\n"
        "\t\t\t\t\t      ts->supplies);\n"
        "\tif (ret)\n"
        "\t\treturn dev_err_probe(&hw_client->dev, ret,\n"
        "\t\t\t\t     \"Cannot get supplies: %d\\n\", ret);\n"
    )
    new_supply_get = (
        "\t/* These supplies are optional; at least one must be described. */\n"
        "\tret = nt36xxx_get_optional_regulator(&hw_client->dev, \"vdd\",\n"
        "\t\t\t\t\t     &ts->vdd);\n"
        "\tif (ret)\n"
        "\t\treturn dev_err_probe(&hw_client->dev, ret,\n"
        "\t\t\t\t     \"Cannot get VDD supply: %d\\n\", ret);\n"
        "\tret = nt36xxx_get_optional_regulator(&hw_client->dev, \"vio\",\n"
        "\t\t\t\t\t     &ts->vio);\n"
        "\tif (ret)\n"
        "\t\treturn dev_err_probe(&hw_client->dev, ret,\n"
        "\t\t\t\t     \"Cannot get VIO supply: %d\\n\", ret);\n"
        "\tif (!ts->vdd && !ts->vio)\n"
        "\t\treturn dev_err_probe(&hw_client->dev, -EINVAL,\n"
        "\t\t\t\t     \"No VDD/VIO supply described\\n\");\n"
    )
    driver = replace_one(
        driver, old_supply_get, new_supply_get,
        "replace regulator bulk-get with optional rails",
        "nt36xxx_get_optional_regulator(&hw_client->dev, \"vdd\"",
    )
    driver = replace_one(
        driver,
        "\tret = regulator_bulk_enable(NT36XXX_NUM_SUPPLIES, ts->supplies);\n",
        "\tret = nt36xxx_enable_regulators(ts);\n",
        "replace regulator bulk-enable",
        "\tret = nt36xxx_enable_regulators(ts);\n",
    )
    driver = replace_one(
        driver,
        '\t{ .compatible = "novatek,nt36525" },\n\t{ }\n',
        '\t{ .compatible = "novatek,nt36525" },\n'
        '\t{ .compatible = "novatek,nt36672a" },\n\t{ }\n',
        "add NT36672A OF match",
        '\t{ .compatible = "novatek,nt36672a" },',
    )

    binding = replace_one(
        binding,
        "  compatible:\n    const: novatek,nt36525\n",
        "  compatible:\n"
        "    enum:\n"
        "      - novatek,nt36525\n"
        "      - novatek,nt36672a\n",
        "add NT36672A binding compatible",
        "      - novatek,nt36672a\n",
    )
    binding = replace_one(
        binding,
        '        compatible = "novatek,nt36525";\n',
        '        compatible = "novatek,nt36672a";\n',
        "update binding example",
        '        compatible = "novatek,nt36672a";\n',
    )

    old_dts = (
        '                compatible = "novatek,nt36525"; /* Should be novatek,nt36672A instead #TODO */\n'
        "                reg = <0x62>;\n"
        "                vdd-supply = <&vreg_l14a_1p88>;\n"
        "                interrupt-parent = <&tlmm>;\n"
        "                interrupts = <31 IRQ_TYPE_EDGE_RISING>;\n"
        "                reset-gpio = <&tlmm 32 0x00 /* GPIO_ACTIVE_HIGH */ >;\n"
    )
    new_dts = (
        '                compatible = "novatek,nt36672a";\n'
        "                reg = <0x62>;\n"
        "                vdd-supply = <&vreg_l14a_1p88>;\n"
        "                interrupt-parent = <&tlmm>;\n"
        "                interrupts = <31 IRQ_TYPE_EDGE_RISING>;\n"
        "                reset-gpios = <&tlmm 32 0x00 /* GPIO_ACTIVE_HIGH */ >;\n"
    )
    dts = replace_one(
        dts, old_dts, new_dts,
        "update Beryllium NVT node",
        '                compatible = "novatek,nt36672a";\n',
    )

    if "NT36XXX_NUM_SUPPLIES" in driver or "ts->supplies" in driver:
        raise RuntimeError("bulk regulator references remain after NVT transformation")
    if "regulator_bulk_get" in driver or "regulator_bulk_enable" in driver:
        raise RuntimeError("bulk regulator API remains after NVT transformation")
    if "devm_add_action_or_reset(&hw_client->dev" not in driver:
        raise RuntimeError("regulator cleanup action registration was lost")
    if "regulator_disable(ts->vdd)" not in driver or "regulator_disable(ts->vio)" not in driver:
        raise RuntimeError("optional regulator cleanup is incomplete")
    if '.compatible = "novatek,nt36672a"' not in driver:
        raise RuntimeError("NT36672A OF match was not added")
    if "novatek,nt36672a" not in binding or 'compatible = "novatek,nt36672a";' not in dts:
        raise RuntimeError("NT36672A binding or board DTS update missing")

    return {
        driver_path: driver,
        binding_path: binding,
        dts_path: dts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="validate source context without modifying files")
    group.add_argument("--apply", action="store_true", help="apply the reviewed changes in the build workspace")
    parser.add_argument("kernel_root", type=Path)
    args = parser.parse_args()

    root = args.kernel_root.resolve()
    try:
        transformed = transform(root)
        if args.apply:
            for path, content in transformed.items():
                path.write_text(content)
            print("Beryllium NT36672A NVT binding and optional-supply changes applied.")
        else:
            print("Beryllium NT36672A NVT source context is valid; patch can be applied.")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
