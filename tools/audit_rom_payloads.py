#!/usr/bin/env python3
"""Inspect boot-image ramdisks and Android block-OTA metadata without modifying source ZIP."""
import argparse, collections, gzip, json, struct, zipfile
from pathlib import Path

def align(n, page):
    return (n + page - 1) // page * page

def cpio_newc_names(data):
    names=[]
    pos=0
    while pos+110 <= len(data) and data[pos:pos+6] in (b"070701",b"070702"):
        try:
            fields=[int(data[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
            filesize=fields[6]; namesize=fields[11]
            pos += 110
            name=data[pos:pos+namesize-1].decode("utf-8","replace")
            pos=align(pos+namesize,4)
            if name=="TRAILER!!!": break
            names.append(name)
            pos=align(pos+filesize,4)
        except (ValueError,IndexError):
            break
    return names

def boot_audit(z, info, out):
    raw=z.read(info)
    if raw[:8] != b"ANDROID!":
        return {"name":info.filename,"valid_android_magic":False}
    ksize=struct.unpack_from("<I",raw,8)[0]
    rsize=struct.unpack_from("<I",raw,16)[0]
    page=struct.unpack_from("<I",raw,36)[0]
    version=struct.unpack_from("<I",raw,40)[0]
    hsize=1648 if version==1 else 1632
    if page < 512 or page > 65536 or ksize<=0 or rsize<=0:
        return {"name":info.filename,"valid_android_magic":True,"header_sane":False,"kernel_size":ksize,"ramdisk_size":rsize,"page_size":page,"header_version":version}
    off=align(hsize,page)+align(ksize,page)
    ram=raw[off:off+rsize]
    if len(ram)!=rsize:
        return {"name":info.filename,"valid_android_magic":True,"header_sane":False,"reason":"ramdisk truncated"}
    out.mkdir(parents=True,exist_ok=True)
    rp=out/(Path(info.filename).name+".ramdisk")
    rp.write_bytes(ram)
    cpio=ram
    compression="unknown"
    if ram[:2]==b"\x1f\x8b":
        compression="gzip"
        try: cpio=gzip.decompress(ram)
        except Exception: cpio=b""
    elif ram[:4]==b"\x04\x22\x4d\x18":
        compression="lz4"
    elif ram[:4]==b"\x28\xb5\x2f\xfd":
        compression="zstd"
    names=cpio_newc_names(cpio) if cpio else []
    fstab=[n for n in names if "fstab" in n.lower()]
    init=[n for n in names if n.endswith(".rc") and ("init" in n.lower() or "uevent" in n.lower())]
    return {"name":info.filename,"valid_android_magic":True,"header_sane":True,"kernel_size":ksize,"ramdisk_size":rsize,"page_size":page,"header_version":version,"ramdisk_compression":compression,"ramdisk_path":str(rp),"cpio_entries":len(names),"fstab_candidates":fstab,"init_rc_candidates":init}

p=argparse.ArgumentParser()
p.add_argument("--zip",required=True)
p.add_argument("--out",required=True)
a=p.parse_args()
out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
result={"boot_images":[],"transfer_lists":[],"payloads":[],"notes":[]}
with zipfile.ZipFile(a.zip) as z:
    for info in z.infolist():
        base=Path(info.filename).name.lower()
        if base=="boot.img" or base.startswith("boot-") or base=="vendor_boot.img":
            result["boot_images"].append(boot_audit(z,info,out/"boot"))
        if base.endswith(".transfer.list"):
            lines=z.read(info).decode("ascii","replace").splitlines()
            counts=collections.Counter()
            for line in lines[4:]:
                cmd=line.split(" ",1)[0] if line else ""
                counts[cmd]+=1
            result["transfer_lists"].append({"name":info.filename,"header_lines":lines[:4],"command_counts":dict(counts),"line_count":len(lines)})
        if base.endswith(".new.dat.br"):
            result["payloads"].append({"name":info.filename,"compressed_size":info.file_size,"requires_brotli_decode":True})
result["notes"] += [
 "Boot ramdisk offsets are parsed from the Android boot header; compression is identified but non-gzip ramdisks need an external decoder.",
 "Transfer-list commands are inventoried only; no partition image is reconstructed by this script.",
 "A valid boot header or presence of a ramdisk does not prove device boot compatibility."
]
(out/"payload-audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
