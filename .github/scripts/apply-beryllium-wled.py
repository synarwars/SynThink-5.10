#!/usr/bin/env python3
"""Add the PMI8998 WLED backlight node using the Linux 5.10 binding."""

from pathlib import Path
import sys

kernel = Path(sys.argv[1])
path = kernel / "arch/arm64/boot/dts/qcom/pmi8998.dtsi"
if not path.is_file():
    raise SystemExit(f"missing PMI8998 DTSI: {path}")

text = path.read_text()
node = """		wled: leds@d800 {
			compatible = "qcom,pmi8998-wled";
			reg = <0xd800>, <0xd900>;
			reg-names = "qpnp-wled-ctrl-base", "qpnp-wled-sink-base";
			interrupts = <0x3 0xd8 0x1 IRQ_TYPE_EDGE_RISING>,
				     <0x3 0xd8 0x2 IRQ_TYPE_EDGE_RISING>;
			interrupt-names = "ovp", "short";
			label = "wled";
			default-brightness = <2048>;
			max-brightness = <4095>;
			qcom,current-boost-limit = <970>;
			qcom,current-limit-microamp = <20000>;
			qcom,ovp-millivolt = <29600>;
			qcom,switching-freq = <600>;
			qcom,num-strings = <0>;
			qcom,enabled-strings = <0>;
			qcom,cabc;
			status = "okay";
		};
"""

if "wled: leds@d800" in text:
    required = [
        'compatible = "qcom,pmi8998-wled";',
        "reg = <0xd800>, <0xd900>;",
        'interrupt-names = "ovp", "short";',
        "qcom,enabled-strings = <0>;",
    ]
    missing = [item for item in required if item not in text]
    if missing:
        raise SystemExit("existing WLED node is incomplete: " + ", ".join(missing))
    print("PASS: PMI8998 WLED node already present and validated")
    raise SystemExit(0)

marker = "pmi8998_lsid1: pmic@3"
if text.count(marker) != 1:
    raise SystemExit(f"expected one PMI8998 LSID1 node, found {text.count(marker)}")

start = text.index(marker)
open_brace = text.index("{", start)
depth = 0
close_brace = None
for i in range(open_brace, len(text)):
    if text[i] == "{":
        depth += 1
    elif text[i] == "}":
        depth -= 1
        if depth == 0:
            close_brace = i
            break

if close_brace is None:
    raise SystemExit("cannot find end of PMI8998 LSID1 node")

parent = text[open_brace:close_brace]
if "#address-cells = <1>;" not in parent or "#size-cells = <0>;" not in parent:
    raise SystemExit("PMI8998 LSID1 reg addressing differs from the audited source")

text = text[:close_brace] + node + text[close_brace:]
required = [
    'compatible = "qcom,pmi8998-wled";',
    "reg = <0xd800>, <0xd900>;",
    'interrupt-names = "ovp", "short";',
    "qcom,enabled-strings = <0>;",
]
missing = [item for item in required if item not in text]
if missing:
    raise SystemExit("WLED insertion verification failed: " + ", ".join(missing))

path.write_text(text)
print("PASS: added PMI8998 WLED backlight node from the Beryllium reference")
