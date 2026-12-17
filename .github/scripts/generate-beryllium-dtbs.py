#!/usr/bin/env python3
"""Generate Beryllium board DT sources from the reviewed MP v2.1 base."""
from __future__ import annotations

import pathlib
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: generate-beryllium-dtbs.py KERNEL_SOURCE")

root = pathlib.Path(sys.argv[1])
dts_dir = root / "arch/arm64/boot/dts/qcom"
base_path = dts_dir / "sdm845-xiaomi-beryllium.dts"
makefile = dts_dir / "Makefile"
for path in (base_path, makefile):
    if not path.is_file():
        raise SystemExit(f"required DTS input missing: {path}")

base = base_path.read_text()
if base.count("qcom,board-id = <69 0>;") != 1:
    raise SystemExit("base DTS is not the expected MP v2.1 board-id 69/0")
if base.count("qcom,msm-id = <321 0x20001>;") != 1:
    raise SystemExit("base DTS is not the expected SDM845 MSM-id 321/0x20001")
if "qcom,enable-ahb-bus-workaround;" in base or "qcom,no-asid-retention;" in base:
    raise SystemExit("MP v2.1 base unexpectedly contains P0 v2-only SPMI/SMMU flags")

# Two independently supplied Beryllium Linux 4.9 references disagree on
# P2 v2.1 board-id: ArrowOS reports 0x44; boot-4.9-gua reports 0x3e.
# Keep both exact identities until the target bootloader/FDT selection is
# proven on the handset. Do not silently collapse one reference into the other.
variants = (
    ("sdm845-xiaomi-beryllium-p0-v2", 60, "0x20000", True),
    ("sdm845-xiaomi-beryllium-p0-v2.1", 60, "0x20001", False),
    ("sdm845-xiaomi-beryllium-p1-v2.1", 61, "0x20001", False),
    ("sdm845-xiaomi-beryllium-p2-v2.1", 68, "0x20001", False),
    ("sdm845-xiaomi-beryllium-p2-v2.1-gua", 62, "0x20001", False),
)
for name, board_id, msm_rev, p0_v2 in variants:
    text = base.replace("qcom,board-id = <69 0>;",
                        f"qcom,board-id = <{board_id} 0>;")
    text = text.replace("qcom,msm-id = <321 0x20001>;",
                        f"qcom,msm-id = <321 {msm_rev}>;")
    if p0_v2:
        text += """
/* Exact P0 v2 hardware deltas recovered from the ArrowOS 4.9 DTB. */
&spmi_bus {
	qcom,enable-ahb-bus-workaround;
};

&apps_smmu {
	qcom,no-asid-retention;
};

&gcc {
	compatible = "qcom,gcc-sdm845-v2", "syscon";
};
"""
    target = dts_dir / f"{name}.dts"
    target.write_text(text)

mk = makefile.read_text()
entries = [f"dtb-$(CONFIG_ARCH_QCOM) += {name}.dtb" for name, *_ in variants]
for entry in entries:
    if entry not in mk:
        mk = mk.rstrip() + "\n" + entry + "\n"
makefile.write_text(mk)

for name, board_id, msm_rev, p0_v2 in variants:
    text = (dts_dir / f"{name}.dts").read_text()
    if f"qcom,board-id = <{board_id} 0>;" not in text:
        raise SystemExit(f"{name}: board-id generation failed")
    if f"qcom,msm-id = <321 {msm_rev}>;" not in text:
        raise SystemExit(f"{name}: msm-id generation failed")
    if p0_v2 and not all(x in text for x in (
        "qcom,enable-ahb-bus-workaround;",
        "qcom,no-asid-retention;",
        'compatible = "qcom,gcc-sdm845-v2", "syscon";',
    )):
        raise SystemExit("P0 v2 special SoC deltas are incomplete")

print(f"PASS: generated {len(variants)} board DTS profiles from MP v2.1 base.")
print("PASS: P2 v2.1 ArrowOS (0x44) and GUA (0x3e) identities are both retained.")
print("PASS: P0 v2 includes the three exact 4.9 SPMI/SMMU/GCC deltas.")
print("NOTE: panel/controller selection remains a separate profile-level task.")
