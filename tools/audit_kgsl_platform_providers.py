#!/usr/bin/env python3
"""Audit KGSL's Qualcomm platform-provider APIs against the pinned 5.10 target."""
import argparse
import json
import subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--target", required=True)
p.add_argument("--reference", required=True)
p.add_argument("--report", required=True)
a = p.parse_args()
target = Path(a.target)
reference = Path(a.reference)

SEARCH_PATHS = [
    "drivers/gpu/msm", "drivers/clk/qcom", "drivers/mailbox",
    "drivers/soc/qcom", "drivers/firmware", "include/linux",
    "include/soc", "include/uapi/linux",
]
PROVIDER_PATHS = [
    "drivers/clk/qcom/common.c",
    "drivers/clk/qcom/clk-debug.c",
    "drivers/clk/qcom/clk-regmap.c",
    "drivers/clk/qcom/clk-aop-qmp.c",
    "drivers/mailbox/msm_qmp.c",
    "drivers/soc/qcom/secure_buffer.c",
    "drivers/soc/qcom/msm_subsystem_restart.c",
    "drivers/firmware/qcom_scm.c",
    "include/linux/clk/qcom.h",
    "include/linux/mailbox/qmp.h",
    "include/linux/msm_kgsl.h",
    "include/soc/qcom/secure_buffer.h",
    "include/soc/qcom/subsystem_restart.h",
    "include/uapi/linux/msm_ion.h",
    "include/uapi/linux/msm_ion_ids.h",
    "include/uapi/linux/msm_kgsl.h",
]
SYMBOLS = {
    "qcom_clk_set_flags": r"qcom_clk_set_flags",
    "qcom_clk_dump": r"qcom_clk_dump",
    "qcom_clk_bulk_dump": r"qcom_clk_bulk_dump",
    "qcom_clk_get_voltage": r"qcom_clk_get_voltage",
    "QMP packet type": r"struct[[:space:]]+qmp_pkt",
    "QMP mailbox provider": r"msm_qmp",
    "secure assignment API": r"hyp_assign_table",
    "secure VMID mapping": r"msm_secure_vmid_to_string",
    "subsystem restart API": r"subsys_notif_|subsystem_restart|subsys_get",
    "legacy ION flags": r"ION_FLAG_CACHED|ION_FLAG_CP_PIXEL",
    "SCM memory assignment": r"qcom_scm_assign_mem",
}

def git_grep(root, pattern):
    cmd = ["git", "-C", str(root), "grep", "-n", "-E", pattern, "HEAD", "--"] + SEARCH_PATHS
    proc = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode not in (0, 1):
        raise RuntimeError(proc.stderr.strip() or "git grep failed")
    return proc.stdout.splitlines()

def inventory(root):
    paths = {}
    for rel in PROVIDER_PATHS:
        paths[rel] = (root / rel).is_file()
    symbols = {}
    for name, pattern in SYMBOLS.items():
        symbols[name] = git_grep(root, pattern)[:120]
    return {"provider_paths": paths, "symbol_hits": symbols}

target_data = inventory(target)
reference_data = inventory(reference)
gaps = []
for name in SYMBOLS:
    if reference_data["symbol_hits"][name] and not target_data["symbol_hits"][name]:
        gaps.append(name)
missing_paths = [p for p, present in reference_data["provider_paths"].items()
                 if present and not target_data["provider_paths"].get(p, False)]

result = {
    "target": {"version": "pinned Linux 5.10.3", **target_data},
    "reference": {"version": "Akedore-neo Linux 5.4.302", **reference_data},
    "reference_provider_paths_missing_from_target": missing_paths,
    "symbol_gaps": gaps,
    "notes": [
        "This audit inventories source paths and textual symbol hits only; it is not a compile or runtime proof.",
        "A symbol hit can be a declaration, call site or definition; review the reported file and line before porting.",
        "The QMP mailbox, secure-buffer and subsystem-restart providers must be ported or adapted as real implementations when required; do not add success stubs.",
        "ION UAPI definitions must preserve the exact Arrosos13 ioctl/flag ABI.",
        "No source files are copied, modified, compiled or flashed by this audit.",
    ],
}
out = Path(a.report)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2) + "\n")
lines = [
    "# KGSL Qualcomm platform-provider audit", "",
    "- Target: pinned Linux 5.10.3",
    "- Reference: Akedore-neo Linux 5.4.302",
    "- Reference provider paths missing from target: " + str(len(missing_paths)),
    "- Symbol groups present in donor but with no target hits: " + str(len(gaps)),
    "", "## Provider path comparison", "",
    "| Path | 5.4 donor | 5.10 target |", "|---|---:|---:|",
]
for path in PROVIDER_PATHS:
    lines.append("| " + path + " | " +
                 ("present" if reference_data["provider_paths"][path] else "absent") +
                 " | " + ("present" if target_data["provider_paths"][path] else "absent") + " |")
lines += ["", "## Symbol hits", ""]
for name in SYMBOLS:
    lines += ["### " + name, "", "Target:"]
    lines += ["- " + x for x in target_data["symbol_hits"][name]] or ["- No matches"]
    lines += ["", "5.4 donor:"]
    lines += ["- " + x for x in reference_data["symbol_hits"][name]] or ["- No matches"]
    lines.append("")
lines += ["## Interpretation notes", ""] + ["- " + x for x in result["notes"]]
out.with_suffix(".md").write_text("\n".join(lines) + "\n")
print(json.dumps({"missing_provider_paths": missing_paths, "symbol_gaps": gaps}, indent=2))
