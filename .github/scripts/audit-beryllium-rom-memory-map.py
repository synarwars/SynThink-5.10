#!/usr/bin/env python3
"""Audit the Beryllium 5.10 DTS reserved-memory contract against ArrowOS goldens."""
from __future__ import annotations
import argparse
import re
from pathlib import Path

FIXED = {
    "hyp": (0x85700000, 0x600000, None),
    "xbl": (0x85d00000, 0x200000, None),
    "aop": (0x85fc0000, 0x20000, None),
    "cmd-db": (0x85fe0000, 0x20000, "qcom,cmd-db"),
    "smem": (0x86000000, 0x200000, None),
    "tz": (0x86200000, 0x4700000, None),
    "qseecom": (0x8ab00000, 0x1400000, "shared-dma-pool"),
    "camera": (0x8bf00000, 0x500000, "removed-dma-pool"),
    "ipa-fw": (0x8c400000, 0x10000, "removed-dma-pool"),
    "ipa-gsi": (0x8c410000, 0x5000, "removed-dma-pool"),
    "gpu": (0x8c415000, 0x2000, "removed-dma-pool"),
    "adsp": (0x8c500000, 0x1e00000, "removed-dma-pool"),
    "wlan": (0x8e300000, 0x100000, "removed-dma-pool"),
    "modem": (0x8e400000, 0x7800000, "removed-dma-pool"),
    "video": (0x95c00000, 0x500000, "removed-dma-pool"),
    "cdsp": (0x96100000, 0x800000, "removed-dma-pool"),
    "mba": (0x96900000, 0x200000, "removed-dma-pool"),
    "slpi": (0x96b00000, 0x1400000, "removed-dma-pool"),
    "spss": (0x97f00000, 0x100000, "removed-dma-pool"),
    "splash": (0x9d400000, 0x2400000, None),
    "ramdump-fb": (0xaf000000, 0x1000000, "removed-dma-pool"),
    "ramoops": (0xb0000000, 0x400000, "ramoops"),
}
FIXED_NODES = {
    "hyp": ("hyp_mem", "memory@85700000"),
    "xbl": ("xbl-mem@85d00000",),
    "aop": ("aop_mem", "memory@85fc0000"),
    "cmd-db": ("aop_cmd_db_mem", "memory@85fe0000"),
    "smem": ("smem_mem", "memory@86000000"),
    "tz": ("tz_mem", "memory@86200000"),
    "qseecom": ("qseecom_mem", "memory@8ab00000"),
    "camera": ("camera_mem", "memory@8bf00000"),
    "ipa-fw": ("ipa_fw_mem", "memory@8c400000"),
    "ipa-gsi": ("ipa_gsi_mem", "memory@8c410000"),
    "gpu": ("gpu_mem", "memory@8c415000"),
    "adsp": ("adsp_mem", "memory@8c500000"),
    "wlan": ("wlan_msa_mem", "memory@8e300000"),
    "modem": ("mpss_region", "memory@8e400000"),
    "video": ("venus_mem", "memory@95c00000"),
    "cdsp": ("cdsp_mem", "memory@96100000"),
    "mba": ("mba_region", "memory@96900000"),
    "slpi": ("slpi_mem", "memory@96b00000"),
    "spss": ("spss_mem", "memory@97f00000"),
    "splash": ("cont_splash_region@9d400000",),
    "ramdump-fb": ("ramdump_fb_region@af000000",),
    "ramoops": ("ramoops@b0000000",),
}
DYNAMIC = {
    "adsp_region": 0x1000000,
    "qseecom_ta_region": 0x1000000,
    "secure_sp_region": 0x800000,
    "secure_display_region": 0x5c00000,
    "mem_dump_region": 0x2400000,
    "linux,cma": 0x2000000,
}

def node_body(text: str, name: str) -> str | None:
    overlay = re.search(rf"(?m)^&{re.escape(name)}\s*\{{(.*?)^\s*\}};", text, re.S)
    labelled = re.search(rf"(?m)^\s*{re.escape(name)}:\s*[^{{]+\{{(.*?)^\s*\}};", text, re.S)
    if overlay and labelled:
        return labelled.group(1) + "\n" + overlay.group(1)
    if overlay:
        return overlay.group(1)
    if labelled:
        return labelled.group(1)
    node = re.search(rf"(?m)^\s*{re.escape(name)}\s*\{{(.*?)^\s*\}};", text, re.S)
    return node.group(1) if node else None

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kernel")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    dts_dir = Path(args.kernel) / "arch/arm64/boot/dts/qcom"
    text = (dts_dir / "sdm845-xiaomi-beryllium.dts").read_text()
    text += "\n" + (dts_dir / "sdm845.dtsi").read_text()
    report = [
        "# ArrowOS Beryllium reserved-memory semantic audit",
        "",
        "- Reference: five extracted ArrowOS 13 Beryllium golden FDTs (ROM boot image, Linux 4.9.337).",
        "- Scope: fixed carveout addresses/sizes, pool compatibles, dynamic pool sizes and diagnostic regions.",
        "- This is a source-DTS contract audit; final compiled-FDT validation and physical boot are separate gates.",
        "",
    ]
    failures = []
    parsed_ranges = []
    for key, (address, size, compatible) in FIXED.items():
        body = None
        for candidate in FIXED_NODES[key]:
            body = node_body(text, candidate)
            if body is not None:
                break
        if body is None:
            failures.append(f"{key}: node missing")
            continue
        reg = re.search(r"reg\s*=\s*<([^>]+)>;", body)
        if not reg:
            failures.append(f"{key}: reg property missing")
            continue
        cells = [int(v, 0) for v in reg.group(1).split()]
        if len(cells) != 4:
            failures.append(f"{key}: expected four address/size cells, found {cells}")
            continue
        actual_address = (cells[0] << 32) | cells[1]
        actual_size = (cells[2] << 32) | cells[3]
        if (actual_address, actual_size) != (address, size):
            failures.append(f"{key}: expected {address:#x}+{size:#x}, got {actual_address:#x}+{actual_size:#x}")
        if compatible and f'compatible = "{compatible}";' not in body:
            failures.append(f"{key}: compatible {compatible!r} missing")
        parsed_ranges.append((address, address + size, key))
    parsed_ranges.sort()
    overlaps = 0
    for left, right in zip(parsed_ranges, parsed_ranges[1:]):
        if left[1] > right[0]:
            overlaps += 1
            failures.append(f"fixed carveout overlap: {left[2]} overlaps {right[2]}")
    for name, size in DYNAMIC.items():
        body = node_body(text, name)
        if body is None:
            failures.append(f"{name}: dynamic pool missing")
            continue
        match = re.search(r"size\s*=\s*<([^>]+)>;", body)
        if not match:
            failures.append(f"{name}: size property missing")
            continue
        cells = [int(v, 0) for v in match.group(1).split()]
        actual = cells[-1] if len(cells) == 1 else (cells[-2] << 32) | cells[-1]
        if actual != size:
            failures.append(f"{name}: expected size {size:#x}, got {actual:#x}")
        if 'compatible = "shared-dma-pool";' not in body:
            failures.append(f"{name}: shared-dma-pool compatible missing")
        if "reusable;" not in body:
            failures.append(f"{name}: reusable flag missing")
    if 'linux,cma-default;' not in (node_body(text, "linux,cma") or ""):
        failures.append("linux,cma: linux,cma-default flag missing")

    root_compat = re.search(r'(?m)^\s*compatible\s*=\s*"([^"]+)"', (dts_dir / "sdm845-xiaomi-beryllium.dts").read_text())
    root_model = re.search(r'(?m)^\s*model\s*=\s*"([^"]+)"', (dts_dir / "sdm845-xiaomi-beryllium.dts").read_text())
    report += [
        f"- Fixed regions checked: {len(FIXED)}",
        f"- Dynamic shared pools checked: {len(DYNAMIC)}",
        f"- Fixed carveout overlaps: {overlaps}",
        f"- Current root model: {root_model.group(1) if root_model else 'missing'}",
        f"- Current first compatible: {root_compat.group(1) if root_compat else 'missing'}",
        "- ROM golden root compatible chain: qcom,sdm845-mtp / qcom,sdm845 / qcom,mtp",
        "",
        "## Findings",
        "",
    ]
    if failures:
        report.extend("- BLOCKER: " + item for item in failures)
    else:
        report.append("All audited fixed and dynamic reserved-memory contracts match the golden manifest.")
    report += [
        "",
        "## Remaining root/panel/touch contract",
        "",
        "Root model/compatible and the four DSI panel alternatives plus NVT/FTS controller alternatives still require a separate semantic port. They are not silently rewritten by this memory-map stage.",
        "",
    ]
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text("\n".join(report) + "\n")
    print("\n".join(report))
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())
