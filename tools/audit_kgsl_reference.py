#!/usr/bin/env python3
"""Compare pinned KGSL/SDE donor files and header dependencies with the Linux 5.10 target."""
import argparse
import json
import re
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument("--target",required=True)
parser.add_argument("--reference",required=True)
parser.add_argument("--report",required=True)
args=parser.parse_args()
target=Path(args.target)
ref=Path(args.reference)

def files(path):
    return sorted(x for x in path.rglob("*") if x.is_file()) if path.exists() else []

def read(path):
    try:
        return path.read_text(errors="ignore")
    except OSError:
        return ""

def version(root):
    data=read(root/"Makefile")
    vals={}
    for key in ("VERSION","PATCHLEVEL","SUBLEVEL"):
        match=re.search(r"^"+key+r"\s*=\s*(\d+)",data,re.M)
        vals[key]=int(match.group(1)) if match else None
    return vals

kgsl=files(ref/"drivers/gpu/msm")
sde=files(ref/"techpack/display/msm")
board_dts=sorted(x.name for x in (ref/"arch/arm64/boot/dts/xiaomi/beryllium").glob("beryllium-*.dts"))
kconfig=read(ref/"drivers/gpu/msm/Kconfig")
makefile=read(ref/"drivers/gpu/msm/Makefile")

objects=[]
for line in makefile.splitlines():
    match=re.search(r"\b([A-Za-z0-9_./+-]+)\.o\b",line)
    if match:
        objects.append(match.group(1)+".o")
composites=set(re.findall(r"^([A-Za-z0-9_]+)-[ym]\s*=",makefile,re.M))
missing_objects=[]
for obj in sorted(set(objects)):
    base=obj[:-2]
    if Path(base).name in composites:
        continue
    if not (ref/"drivers/gpu/msm"/(base+".c")).exists():
        missing_objects.append(obj)

headers=set()
header_users={}
for source in kgsl:
    if source.suffix not in (".c",".h"):
        continue
    data=read(source)
    for inc in re.findall(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]',data,re.M):
        if inc.startswith(("linux/","uapi/","soc/","asm/")):
            headers.add(inc)
            header_users.setdefault(inc,[]).append(str(source.relative_to(ref)))

missing_headers=[]
for inc in sorted(headers):
    rel=inc[5:] if inc.startswith("uapi/") else inc
    candidates=[
        target/"include"/rel,
        target/"include/uapi"/rel,
        target/"arch/arm64/include"/rel,
    ]
    if not any(path.exists() for path in candidates):
        missing_headers.append(inc)

kgsl_section=re.search(r"config QCOM_KGSL(.*?)(?=\nconfig |\Z)",kconfig,re.S)
kgsl_dependencies=[]
if kgsl_section:
    kgsl_dependencies=[
        line.strip() for line in kgsl_section.group(1).splitlines()
        if line.strip().startswith(("depends on ","select "))
    ]

result={
    "reference":{
        "version":version(ref),
        "kgsl_files":len(kgsl),
        "kgsl_bytes":sum(path.stat().st_size for path in kgsl),
        "sde_files":len(sde),
        "sde_bytes":sum(path.stat().st_size for path in sde),
        "qcom_kgsl_kconfig":"config QCOM_KGSL" in kconfig,
        "qcom_kgsl_dependencies":kgsl_dependencies,
        "kgsl_makefile_entries":len(set(objects)),
        "board_dts_variants":board_dts,
    },
    "target":{
        "version":version(target),
        "drivers_gpu_msm":(target/"drivers/gpu/msm").exists(),
        "drivers_gpu_drm_msm":(target/"drivers/gpu/drm/msm").exists(),
        "techpack_display_msm":(target/"techpack/display/msm").exists(),
    },
    "dependency_probe":{
        "distinct_kernel_headers":len(headers),
        "missing_from_target":missing_headers[:250],
        "missing_header_count":len(missing_headers),
        "missing_header_users":{
            header:sorted(set(header_users.get(header,[]))) for header in missing_headers
        },
        "unresolved_makefile_objects":missing_objects[:100],
    },
    "notes":[
        "This is a path/header inventory, not a source/API compatibility proof.",
        "The reference and target kernel versions are recorded above; API changes can still break compilation even when headers exist.",
        "No source files are copied, patched, configured or compiled by this audit.",
        "The full KGSL and SDE trees are large; port them as separate stages, not as one bulk merge.",
    ],
}
out=Path(args.report)
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2)+"\n")

lines=[
    "# KGSL/SDE reference versus pinned target",
    "",
    f"- Reference kernel: {result['reference']['version']}",
    f"- Target kernel: {result['target']['version']}",
    f"- Reference KGSL files: {result['reference']['kgsl_files']} ({result['reference']['kgsl_bytes']} bytes)",
    f"- Reference SDE files: {result['reference']['sde_files']} ({result['reference']['sde_bytes']} bytes)",
    f"- Reference QCOM_KGSL Kconfig: {result['reference']['qcom_kgsl_kconfig']}",
    f"- Target drivers/gpu/msm: {result['target']['drivers_gpu_msm']}",
    f"- Target drivers/gpu/drm/msm: {result['target']['drivers_gpu_drm_msm']}",
    f"- Target techpack/display/msm: {result['target']['techpack_display_msm']}",
    f"- Reference Beryllium DTS variants: {', '.join(board_dts)}",
    f"- Distinct kernel headers referenced by KGSL: {len(headers)}",
    f"- Headers absent from target include paths: {len(missing_headers)}",
    "",
    "## QCOM_KGSL Kconfig dependencies",
    "",
]
lines += ["- "+item for item in kgsl_dependencies]
lines += ["","## Missing target headers and source users",""]
for header in missing_headers:
    users=sorted(set(header_users.get(header,[])))
    lines.append("- "+header+" — "+", ".join(users[:12]))
lines += ["","## Notes",""]+["- "+item for item in result["notes"]]
out.with_suffix(".md").write_text("\n".join(lines)+"\n")
print(json.dumps(result,indent=2))
