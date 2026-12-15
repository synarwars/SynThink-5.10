#!/usr/bin/env python3
"""Inventory KGSL/SDE source dependencies against a pinned target kernel."""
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

def read(path):
    try:
        return path.read_text(errors="ignore")
    except OSError:
        return ""

def all_files(path):
    return sorted(p for p in path.rglob("*") if p.is_file()) if path.exists() else []

def version(root):
    text = read(root / "Makefile")
    result = {}
    for key in ("VERSION", "PATCHLEVEL", "SUBLEVEL"):
        match = re.search(r"^" + key + r"\s*=\s*(\d+)", text, re.M)
        result[key] = int(match.group(1)) if match else None
    return result

kgsl_files = all_files(reference / "drivers/gpu/msm")
sde_files = all_files(reference / "techpack/display/msm")
dts_dir = reference / "arch/arm64/boot/dts/xiaomi/beryllium"
board_dts = sorted(p.name for p in dts_dir.glob("beryllium-*.dts")) if dts_dir.exists() else []
kconfig = read(reference / "drivers/gpu/msm/Kconfig")
makefile = read(reference / "drivers/gpu/msm/Makefile")

# Resolve every include to the source file and line that requires it.
header_users = {}
for source in kgsl_files:
    if source.suffix not in (".c", ".h", ".S"):
        continue
    for line_no, line in enumerate(read(source).splitlines(), 1):
        match = re.match(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', line)
        if not match:
            continue
        header = match.group(1)
        if header.startswith(("linux/", "uapi/", "soc/", "asm/")):
            rel = source.relative_to(reference).as_posix()
            header_users.setdefault(header, []).append(f"{rel}:{line_no}")

def target_has_header(header):
    if header.startswith("uapi/"):
        rel = header[len("uapi/"):]
        candidates = [target / "include/uapi" / rel, target / "include" / rel]
    elif header.startswith("asm/"):
        candidates = [target / "arch/arm64/include" / header,
                      target / "include" / header]
    elif header.startswith("soc/"):
        candidates = [target / "include" / header,
                      target / "include/linux" / header[len("soc/"):]]
    else:
        candidates = [target / "include" / header,
                      target / "include/uapi" / header]
    return any(p.is_file() for p in candidates)

all_headers = sorted(header_users)
missing_headers = [h for h in all_headers if not target_has_header(h)]

# Composite Kbuild targets (e.g. msm_kgsl-y) are not standalone source files.
composite_targets = set(re.findall(r"^([A-Za-z0-9_]+)-(?:y|m|\$\(CONFIG_[A-Za-z0-9_]+\))\s*[:+]?=", makefile, re.M))
object_tokens = set(re.findall(r"\b([A-Za-z0-9_./+-]+)\.o\b", makefile))
# Read the pinned Git tree rather than relying on sparse-checkout working-tree
# traversal. This is deterministic even when files are marked skip-worktree.
tree_paths = subprocess.check_output(
    ["git", "-C", str(reference), "ls-tree", "-r", "--name-only", "HEAD", "drivers/gpu/msm"],
    text=True,
).splitlines()
source_stems = {
    Path(path).relative_to("drivers/gpu/msm").with_suffix("").as_posix()
    for path in tree_paths if Path(path).suffix in (".c", ".S")
}
a6xx_source_files = sorted(
    path for path in tree_paths
    if "a6xx" in Path(path).name.lower() and Path(path).suffix in (".c", ".h")
)
a6xx_kbuild_objects = sorted(
    obj for obj in object_tokens if "a6xx" in Path(obj).name.lower()
)
a630_source = read(reference / "drivers/gpu/msm/adreno_a6xx.c")
missing_objects = []
for obj in sorted(object_tokens):
    # re.findall captures the object stem, not the trailing ".o".
    stem = Path(obj).as_posix()
    if Path(stem).name in composite_targets:
        continue
    if stem not in source_stems:
        missing_objects.append(obj + ".o")


section = re.search(r"(?ms)^config QCOM_KGSL\s*\n(.*?)(?=^config |\Z)", kconfig)
kgsl_dependencies = []
if section:
    kgsl_dependencies = [
        line.strip() for line in section.group(1).splitlines()
        if line.strip().startswith(("depends on ", "select "))
    ]

result = {
    "reference": {
        "version": version(reference),
        "kgsl_files": len(kgsl_files),
        "kgsl_bytes": sum(p.stat().st_size for p in kgsl_files),
        "sde_files": len(sde_files),
        "sde_bytes": sum(p.stat().st_size for p in sde_files),
        "qcom_kgsl_kconfig": "config QCOM_KGSL" in kconfig,
        "qcom_kgsl_dependencies": kgsl_dependencies,
        "composite_kbuild_targets": sorted(x for x in composite_targets if x not in {"ccflags", "obj"}),
        "a6xx_source_files": a6xx_source_files,
        "a6xx_kbuild_objects": a6xx_kbuild_objects,
        "a6xx_kbuild_included": any(Path(x).name == "adreno_a6xx" for x in a6xx_kbuild_objects),
        "adreno_a630_gpudev_present": "adreno_a630_gpudev" in a630_source,
        "board_dts_variants": board_dts,
    },
    "target": {
        "version": version(target),
        "drivers_gpu_msm": (target / "drivers/gpu/msm").exists(),
        "drivers_gpu_drm_msm": (target / "drivers/gpu/drm/msm").exists(),
        "techpack_display_msm": (target / "techpack/display/msm").exists(),
    },
    "dependency_probe": {
        "distinct_kernel_headers": len(all_headers),
        "missing_from_target": missing_headers,
        "missing_header_count": len(missing_headers),
        "missing_header_users": {h: sorted(set(header_users[h])) for h in missing_headers},
        "source_inventory_count": len(source_stems),
        "unresolved_makefile_objects": missing_objects,
    },
    "notes": [
        "This is a static path/include inventory, not an API compatibility proof.",
        "Missing header paths must be classified by actual use and Kconfig before porting.",
        "Composite Kbuild targets are excluded from standalone-object checks.",
        "No source files are copied, patched, configured or compiled by this audit.",
    ],
}
output = Path(args.report)
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(result, indent=2) + "\n")
lines = [
    "# KGSL/SDE reference versus pinned target", "",
    f"- Reference kernel: {result['reference']['version']}",
    f"- Target kernel: {result['target']['version']}",
    f"- Reference KGSL files: {len(kgsl_files)} ({result['reference']['kgsl_bytes']} bytes)",
    f"- Reference SDE files: {len(sde_files)} ({result['reference']['sde_bytes']} bytes)",
    f"- QCOM_KGSL Kconfig: {result['reference']['qcom_kgsl_kconfig']}",
    f"- Kbuild composite targets: {', '.join(result['reference']['composite_kbuild_targets'])}",
    f"- A6xx source files present: {len(a6xx_source_files)}",
    f"- A6xx objects included in Kbuild: {', '.join(a6xx_kbuild_objects) or 'none'}",
    f"- Adreno A630 GPU device symbol: {result['reference']['adreno_a630_gpudev_present']}",
    f"- Distinct kernel headers: {len(all_headers)}",
    f"- Headers absent from target: {len(missing_headers)}",
    f"- C/ASM source files in reference Git tree: {len(source_stems)}", "",
    "## QCOM_KGSL Kconfig dependencies", "",
]
lines += ["- " + item for item in kgsl_dependencies] or ["- No dependency lines found"]
lines += ["", "## Missing headers and source users", ""]
for header in missing_headers:
    lines.append(f"### {header}")
    lines += ["- " + user for user in sorted(set(header_users[header]))]
lines += ["", "## Unresolved standalone Kbuild objects", ""]
lines += ["- " + item for item in missing_objects] or ["- None"]
lines += ["", "## Notes", ""] + ["- " + item for item in result["notes"]]
output.with_suffix(".md").write_text("\n".join(lines) + "\n")
print(json.dumps(result, indent=2))
