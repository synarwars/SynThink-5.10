#!/usr/bin/env python3
"""Apply audited ArrowOS Beryllium reserved-memory contracts to the 5.10 DTS."""
from __future__ import annotations
import re
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-beryllium-rom-memory-map.py KERNEL_SOURCE")
dts = Path(sys.argv[1]) / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts"
text = dts.read_text()

old = "tz_mem: memory@86200000 {\n\t\t\treg = <0 0x86200000 0 0x4900000>;"
new = "tz_mem: memory@86200000 {\n\t\t\treg = <0 0x86200000 0 0x4700000>;"
if old in text:
    text = text.replace(old, new, 1)
elif new not in text:
    raise SystemExit("unexpected Beryllium TZ reservation; refusing to guess")

# The ROM marks fixed firmware carveouts as removed-dma-pool. Keep the
# original fixed addresses and no-map flags, but restore the vendor pool type.
fixed_labels = (
    "adsp_mem", "wlan_msa_mem", "mpss_region", "venus_mem",
    "cdsp_mem", "mba_region", "slpi_mem", "spss_mem",
)
for label in fixed_labels:
    pattern = re.compile(rf"(^\s*{label}:\s*memory@[0-9a-fA-F]+\s*\{{)(.*?)(^\s*\}};)", re.M | re.S)
    match = pattern.search(text)
    if not match:
        raise SystemExit(f"required fixed reservation not found: {label}")
    body = match.group(2)
    if 'compatible = "removed-dma-pool";' not in body:
        body = '\n\t\t\tcompatible = "removed-dma-pool";' + body
        text = text[:match.start(2)] + body + text[match.end(2):]

# Dynamic pools and diagnostic carveouts copied semantically from the
# extracted ArrowOS 4.9 golden FDT. Keep all sizes/alignments explicit.
dynamic = r"""
		adsp_region {
			compatible = "shared-dma-pool";
			alloc-ranges = <0 0 0 0xffffffff>;
			reusable;
			alignment = <0 0x400000>;
			size = <0 0x1000000>;
		};

		qseecom_ta_region {
			compatible = "shared-dma-pool";
			alloc-ranges = <0 0 0 0xffffffff>;
			reusable;
			alignment = <0 0x400000>;
			size = <0 0x1000000>;
		};

		secure_sp_region {
			compatible = "shared-dma-pool";
			alloc-ranges = <0 0 0 0xffffffff>;
			reusable;
			alignment = <0 0x400000>;
			size = <0 0x800000>;
		};

		cont_splash_region@9d400000 {
			reg = <0 0x9d400000 0 0x2400000>;
			label = "cont_splash_region";
		};

		secure_display_region {
			compatible = "shared-dma-pool";
			alloc-ranges = <0 0 0 0xffffffff>;
			reusable;
			alignment = <0 0x400000>;
			size = <0 0x5c00000>;
		};

		mem_dump_region {
			compatible = "shared-dma-pool";
			reusable;
			size = <0 0x2400000>;
		};

		linux,cma {
			compatible = "shared-dma-pool";
			alloc-ranges = <0 0 0 0xffffffff>;
			reusable;
			alignment = <0 0x400000>;
			size = <0 0x2000000>;
			linux,cma-default;
		};

		ramoops@b0000000 {
			compatible = "ramoops";
			reg = <0 0xb0000000 0 0x400000>;
			record-size = <0x40000>;
			console-size = <0x40000>;
			ftrace-size = <0x40000>;
			pmsg-size = <0x200000>;
			ecc-size = <0>;
		};

		ramdump_fb_region@af000000 {
			compatible = "removed-dma-pool";
			no-map;
			reg = <0 0xaf000000 0 0x1000000>;
		};
"""
if "cont_splash_region@9d400000" not in text:
    anchor = re.search(r"(^\s*spss_mem:\s*memory@97f00000\s*\{.*?^\s*\};)", text, re.M | re.S)
    if not anchor:
        raise SystemExit("cannot locate final fixed SPSS reservation for dynamic-pool insertion")
    text = text[:anchor.end()] + "\n" + dynamic + text[anchor.end():]
else:
    required_dynamic = (
        "adsp_region", "qseecom_ta_region", "secure_sp_region",
        "cont_splash_region@9d400000", "secure_display_region",
        "mem_dump_region", "linux,cma", "ramoops@b0000000",
        "ramdump_fb_region@af000000",
    )
    for node in required_dynamic:
        if node not in text:
            raise SystemExit(f"partial dynamic reservation set detected: {node}")

# Inherited fixed nodes from sdm845.dtsi retain their labels and addresses.
overlays = {
    "qseecom_mem": "shared-dma-pool",
    "camera_mem": "removed-dma-pool",
    "ipa_fw_mem": "removed-dma-pool",
    "ipa_gsi_mem": "removed-dma-pool",
    "gpu_mem": "removed-dma-pool",
}
for label, compatible in overlays.items():
    pattern = re.compile(rf"&{label}\s*\{{(.*?)\}};", re.S)
    match = pattern.search(text)
    if match:
        if f'compatible = "{compatible}";' not in match.group(1):
            raise SystemExit(f"conflicting existing {label} overlay")
    else:
        text += f'\n&{label} {{\n\tcompatible = "{compatible}";\n}};\n'

dts.write_text(text)
print("PASS: Beryllium fixed TZ reservation ends at the ROM golden boundary 0x8a900000.")
print("PASS: fixed firmware carveouts and shared-DMA pool contracts restored.")
print("PASS: dynamic secure/ADSP/CMA pools, splash, ramoops and ramdump framebuffer added.")
