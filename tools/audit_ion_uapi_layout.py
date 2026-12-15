#!/usr/bin/env python3
"""Cross-compile legacy ION UAPI probes for ARM32 and ARM64."""
import argparse, json, re, struct, subprocess, tempfile
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--rom",required=True); p.add_argument("--beryllium",required=True)
p.add_argument("--target",required=True); p.add_argument("--report",required=True)
a=p.parse_args()
roots={"rom_4_9":Path(a.rom),"beryllium_5_4":Path(a.beryllium),"target_5_10_3":Path(a.target)}
known=("ion_allocation_data","ion_fd_data","ion_handle_data","ion_custom_data",
       "ion_heap_data","ion_heap_query","ion_prefetch_data","msm_ion_prefetch_data")
def elf_section(path, wanted):
    data=Path(path).read_bytes()
    if data[:4] != b"\x7fELF" or data[5] != 1:
        raise ValueError("Expected little-endian ELF object")
    cls=data[4]
    if cls==2:
        shoff=struct.unpack_from("<Q",data,40)[0]
        shentsize,shnum,shstr=struct.unpack_from("<HHH",data,58)
        def section(i):
            off=shoff+i*shentsize
            name=struct.unpack_from("<I",data,off)[0]
            offset,size=struct.unpack_from("<QQ",data,off+24)
            return name,offset,size
    elif cls==1:
        shoff=struct.unpack_from("<I",data,32)[0]
        shentsize,shnum,shstr=struct.unpack_from("<HHH",data,46)
        def section(i):
            off=shoff+i*shentsize
            name=struct.unpack_from("<I",data,off)[0]
            offset,size=struct.unpack_from("<II",data,off+16)
            return name,offset,size
    else:
        raise ValueError("Unsupported ELF class")
    _,names_off,names_size=section(shstr)
    names=data[names_off:names_off+names_size]
    for i in range(shnum):
        name,offset,size=section(i)
        end=names.find(b"\0",name)
        section_name=names[name:end].decode("ascii","replace")
        if section_name==wanted:
            return data[offset:offset+size]
    raise ValueError(f"ELF section {wanted} not found")

def probe(root,arch):
    uapi=root/"include/uapi"; archname="arm" if arch=="arm32" else "arm64"
    archroot=root/"arch"/archname
    archinc=archroot/"include/uapi"
    archgeneric=archroot/"include"
    paths=[uapi/"linux/ion.h",uapi/"linux/msm_ion.h",uapi/"linux/msm_ion_ids.h"]
    if not paths[0].is_file(): return {"available":False,"reason":"generic ion.h missing"}
    texts=[x.read_text(errors="ignore") for x in paths if x.is_file()]
    alltext="\n".join(texts)
    macro_defs=re.findall(r"^\s*#\s*define\s+((?:ION|MSM_ION)[A-Za-z0-9_]+)(?=\s|$)\s+([^\n]+)",alltext,re.M)
    macros={name for name,value in macro_defs if value.split("/*",1)[0].strip() and value.split("/*",1)[0].strip()!=name and '"' not in value.split("/*",1)[0] and not name.endswith("_NAME")}
    structs=[]
    for name in known:
        m=re.search(r"\bstruct\s+"+re.escape(name)+r"\s*\{([^}]+)\}",alltext,re.S)
        if m: structs.append((name,m.group(1)))
    lines=["#include <linux/types.h>","typedef __SIZE_TYPE__ size_t;",
           "#include <linux/ioctl.h>","#include <linux/ion.h>"]
    if (uapi/"linux/msm_ion.h").is_file(): lines.append("#include <linux/msm_ion.h>")
    lines += ["struct rec { unsigned long long kind,value; char name[96]; };",
              'const struct rec records[] __attribute__((used,section(".abi"),aligned(8))) = {']
    for name in sorted(macros):
        lines += [f"#ifdef {name}",f'{{1ULL,(unsigned long long)({name}),"{name}"}},',"#endif"]
    for name,body in structs:
        lines.append(f'{{2ULL,(unsigned long long)sizeof(struct {name}),"SIZE {name}"}},')
        for field in re.findall(r"\b([A-Za-z_]\w*)\s*(?:\[[^]]*\])?\s*;",body):
            lines.append(f'{{3ULL,(unsigned long long)__builtin_offsetof(struct {name},{field}),"OFF {name}.{field}"}},')
    lines += ["};"]
    with tempfile.TemporaryDirectory(prefix="ion-uapi-") as td:
        src,obj,sec=Path(td)/"p.c",Path(td)/"p.o",Path(td)/"abi.bin"
        overlay=Path(td)/"overlay"; asm_overlay=overlay/"asm"; asm_overlay.mkdir(parents=True)
        for header in ("types.h","bitsperlong.h","ioctl.h","posix_types.h","byteorder.h"):
            if not (archinc/"asm"/header).is_file() and (uapi/"asm-generic"/header).is_file():
                (asm_overlay/header).write_text(f"#include <asm-generic/{header}>\n")
        src.write_text("\n".join(lines))
        target="armv7a-linux-gnueabi" if arch=="arm32" else "aarch64-linux-gnu"
        cmd=["clang",f"--target={target}","-std=gnu11","-ffreestanding","-fno-pic","-fno-pie","-c"]
        for inc in (overlay,archinc,archgeneric,root/"include/generated/uapi",root/"include/uapi",root/"include/generated",root/"include"):
            if inc.is_dir(): cmd += ["-I",str(inc)]
        cmd += [str(src),"-o",str(obj)]
        r=subprocess.run(cmd,capture_output=True,text=True)
        if r.returncode: return {"available":False,"reason":"cross-compile failed","stderr":r.stderr[-5000:]}
        try:
            data=elf_section(obj,".abi")
        except Exception as exc:
            return {"available":False,"reason":"ELF section extraction failed","stderr":str(exc)}
    if len(data)%112: return {"available":False,"reason":"bad record section size"}
    values={}
    for off in range(0,len(data),112):
        kind,value,raw=struct.unpack_from("<QQ96s",data,off)
        values[raw.split(b"\0",1)[0].decode("ascii","replace")]=value
    return {"available":True,"target":target,"values":values,"macro_count":len(macros),"structs_probed":[n for n,_ in structs]}
results={arch:{name:probe(root,arch) for name,root in roots.items()} for arch in ("arm32","arm64")}
comparisons=[]
for arch,group in results.items():
    for left,right in (("rom_4_9","beryllium_5_4"),("rom_4_9","target_5_10_3")):
        x,y=group[left],group[right]
        if not x.get("available") or not y.get("available"):
            comparisons.append({"arch":arch,"left":left,"right":right,"available":False,
                                "left_reason":x.get("reason"),"right_reason":y.get("reason")}); continue
        common=sorted(set(x["values"])&set(y["values"]))
        comparisons.append({"arch":arch,"left":left,"right":right,"available":True,
          "common_count":len(common),"changed":{k:[x["values"][k],y["values"][k]] for k in common if x["values"][k]!=y["values"][k]},
          "left_only":sorted(set(x["values"])-set(y["values"])),"right_only":sorted(set(y["values"])-set(x["values"]))})
report={"probes":results,"comparisons":comparisons,"limitations":[
 "Cross-compiled ARM32/ARM64 UAPI layout probe; not runtime ioctl validation.",
 "The probe records available legacy ION ioctl constants, selected structure sizes and member offsets.",
 "Vendor custom call sites, nested pointer semantics, allocator behavior and cache maintenance still require review.",
 "Missing target msm_ion.h is reported; no compatibility header or kernel source is modified."]}
out=Path(a.report); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(report,indent=2)+"\n")
md=["# Legacy ION compiled UAPI layout audit",""]
for arch,group in results.items():
 md += [f"## {arch}",""]+[f"- {n}: {'PASS' if v.get('available') else 'UNAVAILABLE'} ({v.get('reason','compiled')})" for n,v in group.items()]
for x in comparisons:
 md += ["",f"## {x['arch']}: {x['left']} → {x['right']}",""]
 md += ([f"- Common recorded values: {x['common_count']}",f"- Changed values: {len(x['changed'])}",
         f"- ROM-only / other-only: {len(x['left_only'])} / {len(x['right_only'])}"] if x["available"] else
        [f"- Probe unavailable: {x.get('left_reason')} / {x.get('right_reason')}"])
md += ["","## Limitations",""]+["- "+x for x in report["limitations"]]
out.with_suffix(".md").write_text("\n".join(md)+"\n")
print(json.dumps({"probe_status":{arch:{n:v.get("available") for n,v in g.items()} for arch,g in results.items()},"comparisons":comparisons,"compile_errors":{arch:{name:v.get("stderr","") for name,v in group.items() if not v.get("available")} for arch,group in results.items()}},indent=2))
