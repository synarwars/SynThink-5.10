#!/usr/bin/env python3
"""Inventory KGSL versus DRM GPU source support in the pinned kernel submodule."""
import argparse, json, re
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--kernel-root",required=True)
p.add_argument("--report",required=True)
a=p.parse_args()
root=Path(a.kernel_root)
if not (root/"drivers/gpu").is_dir(): raise SystemExit("Kernel source tree missing drivers/gpu")
gpu=root/"drivers/gpu"
scan_roots=[gpu,root/"include/uapi",root/"include/linux"]
kgsl_files=[]; kconfig_symbols=set(); makefile_lines=[]
for base in scan_roots:
    if not base.exists(): continue
    for f in base.rglob("*"):
        if not f.is_file() or f.stat().st_size>4*1024*1024: continue
        if f.suffix not in (".c",".h",".S",".Kconfig","") and f.name not in ("Kconfig","Makefile"): continue
        try: data=f.read_text(errors="ignore")
        except OSError: continue
        if re.search(r"kgsl",data,re.I):
            kgsl_files.append(str(f.relative_to(root)))
        if f.name=="Kconfig":
            kconfig_symbols.update(re.findall(r"^config\s+([A-Z0-9_]*KGSL[A-Z0-9_]*)",data,re.M))
        if f.name=="Makefile":
            makefile_lines.extend(f"{f.relative_to(root)}: {line.strip()}" for line in data.splitlines() if "kgsl" in line.lower())
def exists(path): return (root/path).exists()
def symbols(path):
    if not (root/path).exists(): return {}
    text=(root/path).read_text(errors="ignore")
    return {x:bool(re.search(r"^"+re.escape(x)+r"=",text,re.M)) for x in ("CONFIG_DRM_MSM","CONFIG_MSM_KGSL","CONFIG_QCOM_KGSL")}
result={
 "kernel_root":str(root),
 "directories":{"drivers/gpu/msm":exists("drivers/gpu/msm"),"drivers/gpu/drm/msm":exists("drivers/gpu/drm/msm")},
 "kgsl_source_files":sorted(set(kgsl_files)),
 "kgsl_kconfig_symbols":sorted(kconfig_symbols),
 "kgsl_makefile_entries":makefile_lines,
 "uapi_headers":[str(x.relative_to(root)) for x in (root/"include/uapi").rglob("*") if x.is_file() and "kgsl" in x.name.lower()] if (root/"include/uapi").exists() else [],
 "beryllium_defconfig_symbols":symbols("arch/arm64/configs/beryllium_defconfig"),
 "assessment":"KGSL source presence must be established from actual Kconfig/Makefile/UAPI and build output; DRM MSM is not assumed to provide the Android KGSL ioctl ABI."
}
out=Path(a.report); out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2)+"\n")
lines=["# Pinned kernel GPU ABI source audit","",
 f"- drivers/gpu/msm directory: {result['directories']['drivers/gpu/msm']}",
 f"- drivers/gpu/drm/msm directory: {result['directories']['drivers/gpu/drm/msm']}",
 f"- KGSL source files mentioning KGSL: {len(result['kgsl_source_files'])}",
 f"- KGSL Kconfig symbols: {', '.join(result['kgsl_kconfig_symbols']) or 'none found'}",
 f"- KGSL UAPI headers: {', '.join(result['uapi_headers']) or 'none found'}",
 f"- beryllium_defconfig DRM_MSM: {result['beryllium_defconfig_symbols'].get('CONFIG_DRM_MSM')}",
 f"- beryllium_defconfig MSM_KGSL: {result['beryllium_defconfig_symbols'].get('CONFIG_MSM_KGSL')}",
 "", "## KGSL source file matches",""]+["- "+x for x in result["kgsl_source_files"][:150]]
lines += ["","## Makefile entries",""]+["- "+x for x in makefile_lines[:100]]
lines += ["","## Assessment","",result["assessment"]]
out.with_suffix(".md").write_text("\n".join(lines)+"\n")
print(json.dumps(result,indent=2))
