#!/usr/bin/env python3
"""Compare pinned 5.4.302 KGSL/SDE reference files against the pinned 5.10 target."""
import argparse, json, re
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--target",required=True)
p.add_argument("--reference",required=True)
p.add_argument("--report",required=True)
a=p.parse_args()
target=Path(a.target); ref=Path(a.reference)
def files(path):
    return sorted(x for x in path.rglob("*") if x.is_file()) if path.exists() else []
kgsl=files(ref/"drivers/gpu/msm")
sde=files(ref/"techpack/display/msm")
board_dts=sorted(x.name for x in (ref/"arch/arm64/boot/dts/xiaomi/beryllium").glob("beryllium-*.dts"))
def read(path):
    try:return path.read_text(errors="ignore")
    except OSError:return ""
kconfig=read(ref/"drivers/gpu/msm/Kconfig")
makefile=read(ref/"drivers/gpu/msm/Makefile")
objects=[]
for line in makefile.splitlines():
    m=re.search(r"\b([A-Za-z0-9_./+-]+)\.o\b",line)
    if m: objects.append(m.group(1)+".o")
missing_objects=[]
composites=set(re.findall(r"^([A-Za-z0-9_]+)-[ym]\s*=",makefile,re.M))
for obj in sorted(set(objects)):
    base=obj[:-2]
    if Path(base).name in composites:
        continue
    if not (ref/"drivers/gpu/msm"/(base+".c")).exists():
        missing_objects.append(obj)
headers=set()
for f in kgsl:
    if f.suffix not in (".c",".h"): continue
    data=read(f)
    for inc in re.findall(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]',data,re.M):
        if inc.startswith(("linux/","uapi/","soc/","asm/")):
            headers.add(inc)
missing_headers=[]
for inc in sorted(headers):
    rel=inc[5:] if inc.startswith("uapi/") else inc
    candidates=[target/"include"/rel,target/"include/uapi"/rel,target/"arch/arm64/include"/rel]
    if not any(x.exists() for x in candidates):
        missing_headers.append(inc)
kgsl_section=re.search(r"config QCOM_KGSL(.*?)(?=\\nconfig |\\Z)",kconfig,re.S)\nkgsl_dependencies=[line.strip() for line in kgsl_section.group(1).splitlines() if line.strip().startswith(("depends on ","select "))] if kgsl_section else []\n\ndef version(root):
    m=read(root/"Makefile")
    vals={}
    for key in ("VERSION","PATCHLEVEL","SUBLEVEL"):
        z=re.search(r"^"+key+r"\s*=\s*(\d+)",m,re.M)
        vals[key]=int(z.group(1)) if z else None
    return vals
result={
 "reference":{"version":version(ref),"kgsl_files":len(kgsl),"kgsl_bytes":sum(x.stat().st_size for x in kgsl),
              "sde_files":len(sde),"sde_bytes":sum(x.stat().st_size for x in sde),
              "qcom_kgsl_kconfig":"config QCOM_KGSL" in kconfig,\n              "qcom_kgsl_dependencies":kgsl_dependencies,
              "kgsl_makefile_entries":len(set(objects)),"board_dts_variants":board_dts},
 "target":{"version":version(target),"drivers_gpu_msm":(target/"drivers/gpu/msm").exists(),
           "drivers_gpu_drm_msm":(target/"drivers/gpu/drm/msm").exists(),
           "techpack_display_msm":(target/"techpack/display/msm").exists()},
 "dependency_probe":{"distinct_kernel_headers":len(headers),"missing_from_target":missing_headers[:250],
                     "missing_header_count":len(missing_headers),\n                     "missing_header_users":{h:sorted(set(header_users.get(h,[]))) for h in missing_headers},\n                     "unresolved_makefile_objects":missing_objects[:100]},
 "notes":[
  "This is a path/header inventory, not a source/API compatibility proof.",
  "The reference and target kernel versions are recorded above; API changes can still break compilation even when headers exist.",
  "No source files are copied, patched, configured or compiled by this audit.",
  "The full KGSL and SDE trees are large; port them as separate stages, not as one bulk merge."
 ]}
out=Path(a.report);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2)+"\n")
lines=["# KGSL/SDE reference versus pinned target","",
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
 "", "## Missing target headers",""]+["- "+x for x in missing_headers[:150]]
lines += ["","## Notes",""]+["- "+x for x in result["notes"]]
out.with_suffix(".md").write_text("\n".join(lines)+"\n")
print(json.dumps(result,indent=2))
