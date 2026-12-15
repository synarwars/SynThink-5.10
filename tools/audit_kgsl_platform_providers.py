#!/usr/bin/env python3
"""Audit KGSL Qualcomm platform providers, UAPI and config coverage."""
import argparse
import json
import re
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--target", required=True)
parser.add_argument("--reference", required=True)
parser.add_argument("--report", required=True)
args = parser.parse_args()
target = Path(args.target)
reference = Path(args.reference)

SEARCH_PATHS = [
    "drivers/gpu/msm", "drivers/clk/qcom", "drivers/mailbox",
    "drivers/soc/qcom", "drivers/firmware", "drivers/nvmem",
    "drivers/staging/android/ion", "include/linux", "include/soc",
    "include/uapi/linux", "arch/arm64/configs",
]
PROVIDER_PATHS = [
    "drivers/clk/qcom/common.c",
    "drivers/clk/qcom/clk-debug.c",
    "drivers/clk/qcom/clk-regmap.h",
    "drivers/clk/qcom/clk-aop-qmp.c",
    "drivers/mailbox/qcom-apcs-ipc-mailbox.c",
    "drivers/soc/qcom/qcom_aoss.c",
    "drivers/soc/qcom/secure_buffer.c",
    "drivers/soc/qcom/mdt_loader.c",
    "drivers/soc/qcom/msm_subsystem_restart.c",
    "drivers/soc/qcom/msm_minidump.c",
    "drivers/soc/qcom/msm_performance.c",
    "drivers/firmware/qcom_scm.c",
    "drivers/firmware/qtee_shmbridge.c",
    "drivers/nvmem/Kconfig",
    "drivers/staging/android/ion/Kconfig",
    "include/linux/clk/qcom.h",
    "include/linux/mailbox/qmp.h",
    "include/linux/msm_kgsl.h",
    "include/linux/soc/qcom/mdt_loader.h",
    "include/linux/qcom_scm.h",
    "include/linux/dma-buf.h",
    "include/linux/ion.h",
    "include/soc/qcom/secure_buffer.h",
    "include/soc/qcom/subsystem_restart.h",
    "include/soc/qcom/minidump.h",
    "include/soc/qcom/msm_performance.h",
    "include/uapi/linux/msm_ion.h",
    "include/uapi/linux/msm_ion_ids.h",
    "include/uapi/linux/msm_kgsl.h",
    "include/uapi/linux/ion.h",
]
SYMBOLS = {
    "qcom_clk_set_flags": r"qcom_clk_set_flags",
    "qcom_clk_dump": r"qcom_clk_dump",
    "qcom_clk_bulk_dump": r"qcom_clk_bulk_dump",
    "QMP packet type": r"struct[[:space:]]+qmp_pkt",
    "QCOM AOSS QMP driver": r"QMP_DESC_VERSION|qmp_send",
    "secure assignment API": r"hyp_assign_table",
    "secure VMID mapping": r"msm_secure_vmid_to_string",
    "SCM memory assignment": r"qcom_scm_assign_mem",
    "MDT size/load API": r"qcom_mdt_get_size|qcom_mdt_load",
    "SCM PAS auth/reset": r"qcom_scm_pas_auth_and_reset",
    "SCM PAS shutdown": r"qcom_scm_pas_shutdown",
    "ZAP subsystem loader": r"subsystem_get[[:space:]]*[(]",
    "ION cached flag": r"ION_FLAG_CACHED",
    "ION CP_PIXEL flag": r"ION_FLAG_CP_PIXEL",
    "subsystem restart API": r"subsystem_restart|subsys_notif_|subsys_get",
    "QCOM_SECURE_BUFFER Kconfig": r"config[[:space:]]+QCOM_SECURE_BUFFER",
    "QCOM_MINIDUMP Kconfig": r"config[[:space:]]+QCOM_MINIDUMP",
    "MSM_PERFORMANCE Kconfig": r"config[[:space:]]+MSM_PERFORMANCE",
    "QTEE shared memory bridge": r"QTEE_SHMBRIDGE",
    "QCOM_AOSS_QMP Kconfig": r"config[[:space:]]+QCOM_AOSS_QMP",
    "QCOM_QFPROM Kconfig": r"config[[:space:]]+QCOM_QFPROM",
}

def git_grep(root, pattern):
    command = ["git", "-C", str(root), "grep", "-n", "-E", pattern, "HEAD", "--"] + SEARCH_PATHS
    proc = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode not in (0, 1):
        raise RuntimeError(proc.stderr.strip() or "git grep failed")
    return proc.stdout.splitlines()

def inventory(root):
    paths = {rel: (root / rel).is_file() for rel in PROVIDER_PATHS}
    hits = {name: git_grep(root, pattern)[:120] for name, pattern in SYMBOLS.items()}
    config_path = root / "arch/arm64/configs/beryllium_defconfig"
    config_text = config_path.read_text(errors="ignore") if config_path.is_file() else ""
    config_symbols = {}
    for name in (
        "CONFIG_ION", "CONFIG_COMMON_CLK_QCOM", "CONFIG_MAILBOX",
        "CONFIG_ARM_SMMU", "CONFIG_QCOM_AOSS_QMP", "CONFIG_QCOM_QFPROM",
        "CONFIG_QCOM_SCM", "CONFIG_QCOM_MDT_LOADER", "CONFIG_INTERVAL_TREE",
        "CONFIG_TRACE_GPU_MEM", "CONFIG_MSM_SUBSYSTEM_RESTART",
        "CONFIG_QCOM_RPROC_COMMON", "CONFIG_QCOM_SECURE_BUFFER",
        "CONFIG_QCOM_MINIDUMP", "CONFIG_MSM_PERFORMANCE",
        "CONFIG_QCOM_KGSL", "CONFIG_DRM_MSM", "CONFIG_INTERCONNECT",
        "CONFIG_SYNC_FILE", "CONFIG_PM_DEVFREQ",
    ):
        match = re.search(r"^" + name + r"=(.+)$", config_text, re.M)
        config_symbols[name] = match.group(1) if match else "not explicitly set"
    return {"provider_paths": paths, "symbol_hits": hits,
            "beryllium_defconfig": config_symbols}

target_data = inventory(target)
reference_data = inventory(reference)
missing_paths = [
    path for path, present in reference_data["provider_paths"].items()
    if present and not target_data["provider_paths"].get(path, False)
]
symbol_gaps = [
    name for name in SYMBOLS
    if reference_data["symbol_hits"][name] and not target_data["symbol_hits"][name]
]
result = {
    "target": {"version": "pinned Linux 5.10.3", **target_data},
    "reference": {"version": "Akedore-neo Linux 5.4.302", **reference_data},
    "reference_provider_paths_missing_from_target": missing_paths,
    "symbol_gaps": symbol_gaps,
    "notes": [
        "Defconfig values are not the generated Build #26 .config; Kconfig selects may change final values.",
        "This is a source/path/config inventory, not a compile or runtime proof.",
        "A symbol hit can be a declaration, call site or definition; review the reported file and line before porting.",
        "The QMP, secure-buffer and subsystem-restart providers must be real implementations when enabled; do not add success stubs.",
        "ION UAPI definitions must preserve the exact Arrosos13 ioctl and flag ABI.",
        "No source files are copied, modified, compiled or flashed by this audit.",
    ],
}
out = Path(args.report)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2) + "\n")
lines = [
    "# KGSL Qualcomm platform-provider audit", "",
    "- Target: pinned Linux 5.10.3",
    "- Reference: Akedore-neo Linux 5.4.302",
    "- Reference provider paths missing from target: " + str(len(missing_paths)),
    "- Symbol groups present in donor but with no target hits: " + str(len(symbol_gaps)),
    "", "## Provider path comparison", "",
    "| Path | 5.4 donor | 5.10 target |", "|---|---:|---:|",
]
for path in PROVIDER_PATHS:
    lines.append("| " + path + " | " +
                 ("present" if reference_data["provider_paths"][path] else "absent") +
                 " | " + ("present" if target_data["provider_paths"][path] else "absent") + " |")
lines += ["", "## Beryllium defconfig values (reference → target)", "",
          "| Symbol | 5.4 donor defconfig | 5.10 target defconfig |",
          "|---|---:|---:|"]
for name in target_data["beryllium_defconfig"]:
    lines.append("| " + name + " | " + reference_data["beryllium_defconfig"][name] +
                 " | " + target_data["beryllium_defconfig"][name] + " |")
lines += ["", "## Symbol hits", ""]
for name in SYMBOLS:
    lines += ["### " + name, "", "Target:"]
    lines += ["- " + x for x in target_data["symbol_hits"][name]] or ["- No matches"]
    lines += ["", "5.4 donor:"]
    lines += ["- " + x for x in reference_data["symbol_hits"][name]] or ["- No matches"]
    lines.append("")
lines += ["## Interpretation notes", ""] + ["- " + x for x in result["notes"]]
out.with_suffix(".md").write_text("\n".join(lines) + "\n")
print(json.dumps({"missing_provider_paths": missing_paths,
                  "symbol_gaps": symbol_gaps,
                  "target_defconfig": target_data["beryllium_defconfig"]}, indent=2))
