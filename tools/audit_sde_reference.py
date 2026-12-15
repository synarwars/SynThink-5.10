#!/usr/bin/env python3
"""Static Kbuild/include audit for the Qualcomm SDM845 techpack SDE display driver."""
import argparse
import json
import posixpath
import re
import subprocess
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--target",required=True)
p.add_argument("--reference",required=True)
p.add_argument("--report",required=True)
a=p.parse_args()
target=Path(a.target); reference=Path(a.reference)

def read(path):
    try: return path.read_text(errors="ignore")
    except OSError: return ""

def tree_paths(prefix):
    return subprocess.check_output(["git","-C",str(reference),"ls-tree","-r","--name-only","HEAD",prefix],text=True).splitlines()

paths=tree_paths("techpack/display")
target_paths=set(subprocess.check_output(
    ["git","-C",str(target),"ls-tree","-r","--name-only","HEAD"],text=True
).splitlines())
source_paths=[x for x in paths if Path(x).suffix in (".c",".S")]
source_stems={Path(x).with_suffix("").as_posix() for x in source_paths}
msm_make=read(reference/"techpack/display/msm/Makefile")
top_make=read(reference/"techpack/display/Makefile")
sdm_config=read(reference/"techpack/display/config/sdm845disp.conf")
all_objects=sorted(set(re.findall(r"\b([A-Za-z0-9_./+-]+)\.o\b",msm_make)))
resolved=[]
missing=[]
for obj in all_objects:
    if obj=="msm_drm":
        continue
    # Kbuild paths are relative to techpack/display/msm, but several
    # composite objects intentionally live in sibling display subtrees
    # (notably techpack/display/rotator and techpack/display/hdcp).
    candidates=[
        posixpath.normpath(posixpath.join("techpack/display/msm",obj)),
        posixpath.normpath(posixpath.join("techpack/display",obj)),
    ]
    found=next((candidate for candidate in candidates if candidate in source_stems),None)
    if found:
        resolved.append({"object":obj,"source":found+".c/.S"})
    else:
        missing.append({"object":obj,"searched_sources":[x+".c/.S" for x in candidates]})

# Collect external kernel include dependencies and their exact source users.
header_users={}
local_missing=[]
for rel in source_paths + [x for x in paths if Path(x).suffix==".h"]:
    source=reference/rel
    for no,line in enumerate(read(source).splitlines(),1):
        m=re.match(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]',line)
        if not m: continue
        name=m.group(1)
        if name.startswith(("linux/","uapi/","soc/","asm/","drm/","dt-bindings/","video/","media/","sound/","net/","crypto/")):
            header_users.setdefault(name,[]).append(f"{rel}:{no}")
        elif line.lstrip().startswith('#include "') and "/" in name:
            candidate_paths=[
                posixpath.normpath(posixpath.join(Path(rel).parent.as_posix(),name)),
                posixpath.normpath(posixpath.join("techpack/display/msm",name)),
                posixpath.normpath(posixpath.join("techpack/display",name)),
                posixpath.normpath(posixpath.join("techpack/display/include",name)),
                posixpath.normpath(posixpath.join("techpack/display/include/uapi/display",name)),
                posixpath.normpath(posixpath.join("include",name)),
            ]
            if not any(x in set(paths) for x in candidate_paths):
                local_missing.append({"include":name,"user":f"{rel}:{no}","searched_paths":candidate_paths})

def has_header(name):
    if name.startswith("uapi/"):
        candidates=[target/"include/uapi"/name[5:],target/"include"/name]
    elif name.startswith("asm/"):
        candidates=[target/"arch/arm64/include"/name,target/"include"/name]
    elif name.startswith("soc/"):
        candidates=[target/"include"/name,target/"include/linux"/name[4:]]
    else:
        candidates=[target/"include"/name,target/"include/uapi"/name]
    return any(x.relative_to(target).as_posix() in target_paths for x in candidates)

missing_headers=sorted(x for x in header_users if not has_header(x))
config_exports=[line.strip() for line in sdm_config.splitlines() if line.strip().startswith("export CONFIG_")]
sde_block=re.search(r"(?ms)^msm_drm-\$\(CONFIG_DRM_MSM_SDE\)\s*\+=\s*(.*?)(?=^[A-Za-z0-9_.$()+-]+\s*(?:\+=|:=|=)|\Z)",msm_make)
sde_objects=sorted(set(re.findall(r"([A-Za-z0-9_./+-]+)\.o",sde_block.group(1)))) if sde_block else []
target_drm_make=read(target/"drivers/gpu/drm/Makefile")
target_msm_make=read(target/"drivers/gpu/drm/msm/Makefile")
target_config=read(target/"arch/arm64/configs/beryllium_defconfig")
result={
 "reference":{"sde_files":len([x for x in paths if x.startswith("techpack/display/msm/")]),
              "display_source_files":len(source_paths),
              "msm_make_object_count":len(all_objects),
              "resolved_kbuild_objects":len(resolved),
              "unresolved_kbuild_objects":missing,
              "sde_core_object_count":len(sde_objects),
              "sde_core_objects":sde_objects,
              "sdm845_config_exports":config_exports,
              "techpack_display_makefile_present":bool(top_make),
              "techpack_display_msm_makefile_present":bool(msm_make)},
 "target":{"techpack_display_present":(target/"techpack/display").exists(),
           "upstream_drm_msm_present":(target/"drivers/gpu/drm/msm").exists(),
           "upstream_drm_msm_kbuild":'obj-$(CONFIG_DRM_MSM)' in target_drm_make,
           "upstream_msm_objects":len(re.findall(r"^\s*[A-Za-z0-9_+-]+\.o\s*\\\\?$",target_msm_make,re.M)),
           "config_drm_msm":bool(re.search(r"^CONFIG_DRM_MSM=y$",target_config,re.M)),
           "config_drm_msm_sde":bool(re.search(r"^CONFIG_DRM_MSM_SDE=y$",target_config,re.M))},
 "dependency_probe":{"distinct_external_kernel_headers":len(header_users),
                     "missing_from_target":missing_headers,
                     "missing_header_users":{x:sorted(set(header_users[x])) for x in missing_headers},
                     "unresolved_local_includes":local_missing},
 "notes":[
  "Static source/Kbuild/include inventory only; not an API compatibility or compile proof.",
  "The donor techpack SDE and upstream DRM/MSM DPU are separate source trees and bindings; do not assume they are interchangeable.",
  "The donor's sdm845disp.conf injects display config flags from the techpack top-level Makefile; those flags are not necessarily present in the target defconfig.",
  "No SDE source is copied, configured, compiled or enabled by this audit."
 ]
}
out=Path(a.report); out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2)+"\n")
lines=["# SDM845 SDE techpack dependency audit","",
 f"- Donor techpack SDE files: {result['reference']['sde_files']}",
 f"- Donor display C/ASM files: {result['reference']['display_source_files']}",
 f"- Makefile object tokens: {result['reference']['msm_make_object_count']}",
 f"- Resolved Kbuild objects: {result['reference']['resolved_kbuild_objects']}",
 f"- Unresolved Kbuild objects: {len(missing)}",
 f"- SDE core objects: {len(sde_objects)}",
 f"- Target techpack/display present: {result['target']['techpack_display_present']}",
 f"- Target upstream DRM/MSM present: {result['target']['upstream_drm_msm_present']}",
 f"- Target CONFIG_DRM_MSM=y: {result['target']['config_drm_msm']}",
 f"- Target CONFIG_DRM_MSM_SDE=y: {result['target']['config_drm_msm_sde']}",
 f"- Distinct external kernel headers: {len(header_users)}",
 f"- Headers missing from target: {len(missing_headers)}","",
 "## SDE Kbuild unresolved objects",""]
lines += ["- "+str(x) for x in missing] or ["- None"]
lines += ["","## Missing external kernel headers",""]
for h in missing_headers:
 lines.append("### "+h); lines += ["- "+u for u in sorted(set(header_users[h]))]
lines += ["","## Unresolved local includes",""]+["- "+str(x) for x in local_missing]
lines += ["","## SDM845 config exports",""]+["- "+x for x in config_exports]
lines += ["","## Notes",""]+["- "+x for x in result["notes"]]
out.with_suffix(".md").write_text("\n".join(lines)+"\n")
print(json.dumps(result,indent=2))
