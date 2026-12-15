#!/usr/bin/env python3
"""Static comparison of Arrosos13 Android boot images and a SynThink build artifact."""
import argparse, gzip, hashlib, json, struct, zipfile
from pathlib import Path

PAGE_LIMIT=65536
FDT_MAGIC=b"\xd0\x0d\xfe\xed"

def align(n,p): return (n+p-1)//p*p

def cstr(buf):
    return buf.split(b"\0",1)[0].decode("utf-8","replace")

def parse_fdt(buf, offset=0):
    if offset+40>len(buf) or buf[offset:offset+4]!=FDT_MAGIC: return None
    vals=struct.unpack_from(">10I",buf,offset)
    _,total,off_struct,off_strings,off_rsv,version,last,bootcpu,size_strings,size_struct=vals
    if total<40 or total>8*1024*1024 or offset+total>len(buf): return None
    base=offset
    st=base+off_struct; se=st+size_struct
    ss=base+off_strings; ee=ss+size_strings
    if st<base or se>base+total or ss<base or ee>base+total: return None
    pos=st; depth=-1; root_props={}; root_name=""
    while pos+4<=se:
        token=struct.unpack_from(">I",buf,pos)[0]; pos+=4
        if token==1:
            end=buf.find(b"\0",pos,se)
            if end<0: return None
            name=buf[pos:end].decode("utf-8","replace")
            pos=align(end+1-base,4)+base
            depth+=1
            if depth==0: root_name=name
        elif token==2:
            depth-=1
            if depth<0: break
        elif token==3:
            if pos+8>se: return None
            length,nameoff=struct.unpack_from(">II",buf,pos); pos+=8
            if pos+length>se or ss+nameoff>=ee: return None
            end=buf.find(b"\0",ss+nameoff,ee)
            if end<0: return None
            pname=buf[ss+nameoff:end].decode("utf-8","replace")
            value=buf[pos:pos+length]
            if depth==0: root_props[pname]=value
            pos=align(pos+length-base,4)+base
        elif token==4: continue
        elif token==9: break
        else: return None
    compat=root_props.get("compatible",b"")
    model=root_props.get("model",b"")
    return {"total_size":total,"version":version,"root_name":root_name,
            "compatible":[x for x in compat.decode("utf-8","replace").split("\0") if x],
            "model":cstr(model)}

def find_fdts(data, region):
    found=[]; start=0
    while True:
        off=data.find(FDT_MAGIC,start)
        if off<0: break
        f=parse_fdt(data,off)
        if f: found.append({"region":region,"offset":off,"fdt":f})
        start=off+4
    return found

def boot_info(name, raw, outdir):
    if raw[:8]!=b"ANDROID!": return {"name":name,"valid":False,"reason":"missing ANDROID! magic"}
    fields=struct.unpack_from("<10I",raw,8)
    ksize,kaddr,rsize,raddr,ssize,saddr,tags,page,version,osver=fields
    if page<512 or page>PAGE_LIMIT or not ksize or not rsize:
        return {"name":name,"valid":False,"reason":"invalid boot header geometry"}
    if version not in (0,1,2):
        return {"name":name,"valid":False,"reason":f"unsupported boot header version {version}"}
    kernel_off=page
    ramdisk_off=kernel_off+align(ksize,page)
    second_off=ramdisk_off+align(rsize,page)
    tail_off=second_off+align(ssize,page)
    if tail_off>len(raw) or kernel_off+ksize>len(raw) or ramdisk_off+rsize>len(raw):
        return {"name":name,"valid":False,"reason":"declared region exceeds image"}
    kernel=raw[kernel_off:kernel_off+ksize]
    ramdisk=raw[ramdisk_off:ramdisk_off+rsize]
    second=raw[second_off:second_off+ssize] if ssize else b""
    tail=raw[tail_off:]
    outdir.mkdir(parents=True,exist_ok=True)
    kp=outdir/(name+".kernel.bin"); rp=outdir/(name+".ramdisk.bin")
    kp.write_bytes(kernel); rp.write_bytes(ramdisk)
    regions=[("kernel",kernel),("second",second),("tail",tail)]
    fdts=[]
    for label,data in regions:
        if data: fdts.extend(find_fdts(data,label))
    decompressed_kernel=None
    if kernel[:2]==b"\x1f\x8b":
        try:
            decompressed_kernel=gzip.decompress(kernel)
            fdts.extend(find_fdts(decompressed_kernel,"kernel-gzip-decompressed"))
        except Exception: pass
    image_name=raw[48:64].split(b"\0",1)[0]
    cmdline=raw[64:576].split(b"\0",1)[0]
    extra=raw[608:1632].split(b"\0",1)[0] if version>=1 else b""
    return {"name":name,"valid":True,"header_version":version,"page_size":page,
      "kernel_size":ksize,"kernel_sha256":hashlib.sha256(kernel).hexdigest(),
      "kernel_prefix":kernel[:16].hex(),"kernel_gzip":kernel[:2]==b"\x1f\x8b",
      "kernel_decompressed_bytes":len(decompressed_kernel) if decompressed_kernel is not None else None,
      "ramdisk_size":rsize,"ramdisk_sha256":hashlib.sha256(ramdisk).hexdigest(),
      "second_size":ssize,"kernel_offset":kernel_off,"ramdisk_offset":ramdisk_off,
      "second_offset":second_off,"tail_offset":tail_off,"image_bytes":len(raw),
      "image_name":image_name.decode("utf-8","replace"),"cmdline":(cmdline+ b" "+extra).decode("utf-8","replace").strip(),
      "fdts":fdts,"kernel_extract":str(kp),"ramdisk_extract":str(rp)}

p=argparse.ArgumentParser()
p.add_argument("--rom-zip",required=True)
p.add_argument("--build-artifact",required=True)
p.add_argument("--out",required=True)
a=p.parse_args()
out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(a.build_artifact) as bz:
    names=set(bz.namelist())
    for required in ("Image.gz","sdm845-xiaomi-beryllium.dtb","kernel.config","SHA256SUMS"):
        if required not in names: raise SystemExit("Build artifact missing "+required)
    image=bz.read("Image.gz"); dtb=bz.read("sdm845-xiaomi-beryllium.dtb")
    build_fdt=parse_fdt(dtb,0)
    if not build_fdt: raise SystemExit("Build DTB is not a valid flattened device tree")
    build={"image_gz_bytes":len(image),"image_gz_sha256":hashlib.sha256(image).hexdigest(),
           "image_gz_magic":image[:8].hex(),"dtb_bytes":len(dtb),
           "dtb_sha256":hashlib.sha256(dtb).hexdigest(),"dtb":build_fdt}
    with zipfile.ZipFile(a.rom_zip) as rz:
        candidates=[]
        for info in rz.infolist():
            base=Path(info.filename).name.lower()
            if base=="boot.img" or base.startswith("boot-"):
                candidates.append(boot_info(Path(info.filename).name,rz.read(info),out/"rom-boot"))
result={"build":build,"rom_boot_candidates":candidates,"comparisons":[],"notes":[]}
for b in candidates:
    if not b.get("valid"): continue
    fits=b["kernel_size"]>=len(image)
    combined=len(image)+len(dtb)<=b["kernel_size"]
    matched=[]
    for item in b["fdts"]:
        comp=item["fdt"].get("compatible",[])
        if any("beryllium" in x.lower() or "sdm845" in x.lower() for x in comp):
            matched.append(item)
    result["comparisons"].append({"boot":b["name"],"image_gz_fits_original_kernel_region":fits,
       "image_gz_plus_standalone_dtb_fits_original_kernel_region":combined,
       "rom_fdt_count":len(b["fdts"]),"beryllium_or_sdm845_fdt_candidates":matched,
       "build_dtb_compatible":build_fdt.get("compatible",[]),
       "build_dtb_model":build_fdt.get("model")})
result["notes"]=[
 "This is static header/DTB inspection. A size fit against the old kernel region is not a boot partition size check.",
 "Android boot header v1 may rely on appended DTB or bootloader-provided DTB; no repacking decision is made automatically.",
 "DTB compatibility strings are clues; board revision, overlays, reserved memory, bootloader handoff and runtime drivers still require review.",
 "No boot image is modified, packed, flashed or executed."
]
(out/"boot-compatibility.json").write_text(json.dumps(result,indent=2)+"\n")
lines=["# Arrosos13 boot image and Build #26 comparison","",
 f"- Build Image.gz: {build['image_gz_bytes']} bytes; SHA-256 {build['image_gz_sha256']}",
 f"- Build DTB: {build['dtb_bytes']} bytes; SHA-256 {build['dtb_sha256']}",
 f"- Build DTB model: {build_fdt.get('model')}",
 f"- Build DTB compatible: {', '.join(build_fdt.get('compatible',[]))}",""]
for b in candidates:
 lines += [f"## {b['name']}",""]
 if not b.get("valid"): lines += [f"- Invalid: {b.get('reason')}",""]; continue
 lines += [f"- Header version: {b['header_version']}",f"- Page size: {b['page_size']}",
 f"- Kernel bytes: {b['kernel_size']}",f"- Ramdisk bytes: {b['ramdisk_size']}",
 f"- Second bytes: {b['second_size']}",f"- Kernel gzip: {b['kernel_gzip']}",
 f"- Kernel SHA-256: {b['kernel_sha256']}",f"- Ramdisk SHA-256: {b['ramdisk_sha256']}",
 f"- Original cmdline: {b['cmdline'] or '(empty)'}",
 f"- Image.gz fits old kernel region: {b['kernel_size']>=len(image)}",
 f"- Image.gz + standalone DTB fits old kernel region: {b['kernel_size']>=len(image)+len(dtb)}",
 f"- FDT candidates: {len(b['fdts'])}"]
 for x in b["fdts"]:
  lines += [f"  - {x['region']} offset {x['offset']}: model={x['fdt'].get('model')}; compatible={x['fdt'].get('compatible')}"]
 lines += [""]
lines += ["## Notes",""]+["- "+x for x in result["notes"]]
(out/"BOOT_COMPATIBILITY_AUDIT.md").write_text("\n".join(lines)+"\n")
print(json.dumps({"build":build,"comparisons":result["comparisons"],"boot_candidates":[{k:v for k,v in b.items() if k not in ("fdts",)} for b in candidates],"notes":result["notes"]},indent=2))
