#!/usr/bin/env python3
"""Static completeness gate for the Beryllium Linux 5.10 source framework."""
import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--kernel-root", required=True)
p.add_argument("--report", required=True)
a = p.parse_args()
root = Path(a.kernel_root)
defconfig = root / "arch/arm64/configs/beryllium_defconfig"
board = root / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts"
soc = root / "arch/arm64/boot/dts/qcom/sdm845.dtsi"
required_paths = [
    "Makefile", "Kconfig", "arch/arm64/Kconfig", "arch/arm64/Makefile",
    "arch/arm64/kernel", "arch/arm64/mm", "arch/arm64/boot",
    "block", "crypto", "drivers", "fs", "init", "ipc", "kernel", "lib",
    "mm", "net", "security", "scripts", "include/linux", "include/uapi/linux",
    "drivers/scsi/ufs/ufs-qcom.c", "drivers/scsi/ufs/ufshcd.c",
    "drivers/md/dm.c", "fs/ext4/super.c", "drivers/android/binder.c",
    "drivers/staging/android/ashmem.c", "drivers/clk/qcom/gcc-sdm845.c",
    "drivers/clk/qcom/gpucc-sdm845.c", "drivers/interconnect/qcom",
    "drivers/soc/qcom/rpmh.c", "drivers/pinctrl/qcom/pinctrl-sdm845.c",
    "drivers/regulator/qcom-rpmh-regulator.c", "drivers/thermal/qcom",
    "drivers/cpufreq", "drivers/cpuidle", "drivers/iommu/arm/arm-smmu",
    "drivers/gpu/drm/msm/msm_drv.c", "drivers/usb/dwc3/core.c",
    "drivers/phy/qualcomm", "sound/soc/qcom", "drivers/input",
]
path_results = {x: (root / x).exists() for x in required_paths}
if not defconfig.is_file():
    raise SystemExit(f"Missing authoritative defconfig: {defconfig}")
if not board.is_file() or not soc.is_file():
    raise SystemExit("Missing Beryllium board DTS or shared SDM845 SoC DTSI")
cfg_text = defconfig.read_text(errors="replace")
def active(name):
    return any(line.strip() == f"{name}=y" for line in cfg_text.splitlines())
required_config = [
    "CONFIG_ARCH_QCOM", "CONFIG_ANDROID", "CONFIG_ANDROID_BINDER_IPC",
    "CONFIG_ASHMEM", "CONFIG_EXT4_FS", "CONFIG_BLK_DEV_DM",
    "CONFIG_DM_VERITY", "CONFIG_SCSI_UFSHCD", "CONFIG_SCSI_UFS_QCOM",
    "CONFIG_CPU_FREQ", "CONFIG_CPU_IDLE", "CONFIG_THERMAL",
    "CONFIG_CPU_THERMAL", "CONFIG_DRM_MSM", "CONFIG_SDM_GPUCC_845",
    "CONFIG_INTERCONNECT_QCOM", "CONFIG_INTERCONNECT_QCOM_OSM_L3",
    "CONFIG_INTERCONNECT_QCOM_SDM845", "CONFIG_USB_DWC3",
]
config_results = {x: active(x) for x in required_config}
board_text = board.read_text(errors="replace")
soc_text = soc.read_text(errors="replace")
board_tokens = [
    "compatible = \"xiaomi,beryllium\"", "qcom,board-id", "qcom,msm-id",
    "reserved-memory", "tz_mem", "adsp_mem", "wlan_msa_mem", "mpss_region",
    "venus_mem", "cdsp_mem", "mba_region", "slpi_mem", "spss_mem", "rmtfs_mem",
    "&apps_smmu", "&ufs_mem_hc", "&ufs_mem_phy", "&gpu", "&usb_1",
    "&wifi", "touchscreen:", "&sound", "&pm8998_gpio", "&apps_rsc",
]
soc_tokens = [
    "compatible = \"qcom,sdm845\"", "cpus {", "CPU0: cpu@0", "CPU7: cpu@700",
    "idle-states", "operating-points-v2", "reserved-memory", "gpu: gpu@",
    "apps_smmu:", "ufs_mem_hc:", "ufs_mem_phy:", "usb_1:",
]
board_results = {x: x in board_text for x in board_tokens}
soc_results = {x: x in soc_text for x in soc_tokens}
report = {
    "kernel_root": str(root), "source_paths": path_results,
    "defconfig_enabled": config_results, "beryllium_dts_tokens": board_results,
    "sdm845_dtsi_tokens": soc_results,
    "missing": {
        "source_paths": [x for x, ok in path_results.items() if not ok],
        "defconfig_options": [x for x, ok in config_results.items() if not ok],
        "beryllium_dts": [x for x, ok in board_results.items() if not ok],
        "sdm845_dtsi": [x for x, ok in soc_results.items() if not ok],
    },
    "limitations": [
        "This is a pinned-source and defconfig structure audit, not a kernel build.",
        "Presence of a driver source or DTS node does not prove probe success or runtime behavior.",
        "It does not prove Arrosos13 vendor ABI compatibility, firmware availability, physical board revision, or boot success.",
        "The current graphics path is DRM/MSM; this audit does not treat it as equivalent to downstream KGSL/SDE.",
        "ROM first-stage ext4 mount and boot-image compatibility remain separate gates.",
    ],
}
out = Path(a.report)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2) + "\n")
md = ["# Beryllium Linux 5.10 source structure audit", "",
      "This report checks source presence and selected defconfig/DTS declarations only.", "",
      "## Source paths", ""]
md += [f"- {'PASS' if ok else 'MISSING'}: {name}" for name, ok in path_results.items()]
md += ["", "## Required defconfig options", ""]
md += [f"- {'ON' if ok else 'OFF/MISSING'}: {name}" for name, ok in config_results.items()]
md += ["", "## Beryllium DTS declarations", ""]
md += [f"- {'PRESENT' if ok else 'MISSING'}: {name}" for name, ok in board_results.items()]
md += ["", "## SDM845 SoC DTSI declarations", ""]
md += [f"- {'PRESENT' if ok else 'MISSING'}: {name}" for name, ok in soc_results.items()]
md += ["", "## Interpretation", "",
       "- PASS means the source path, config line, or DTS token exists in the pinned source.",
       "- PASS does not establish that the driver probes or the hardware works.",
       "- A missing item fails this audit and must be investigated before boot packaging.",
       "", "## Limitations", ""]
md += ["- " + x for x in report["limitations"]]
out.with_suffix(".md").write_text("\n".join(md) + "\n")
print(json.dumps({"missing": report["missing"],
                  "source_path_count": len(path_results),
                  "enabled_config_count": sum(config_results.values()),
                  "board_dts_count": sum(board_results.values()),
                  "soc_dtsi_count": sum(soc_results.values())}, indent=2))
if any(report["missing"].values()):
    raise SystemExit(1)
