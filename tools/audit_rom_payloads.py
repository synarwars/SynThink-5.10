#!/usr/bin/env python3
"""Reconstruct Android block-OTA payloads and inspect ext4 metadata and boot ramdisk fstab."""
import argparse, collections, gzip, hashlib, json, re, shutil, struct, subprocess, tempfile, zipfile
from pathlib import Path

BLOCK=4096

def align(n, page):
    return (n+page-1)//page*page

def parse_cpio(data):
    out={}
    pos=0
    while pos+110<=len(data) and data[pos:pos+6] in (b"070701",b"070702"):
        try:
            f=[int(data[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
            size,nsize=f[6],f[11]
            pos+=110
            name=data[pos:pos+nsize-1].decode("utf-8","replace")
            pos=align(pos+nsize,4)
            body=data[pos:pos+size]
            pos=align(pos+size,4)
            if name=="TRAILER!!!": break
            out[name]=body
        except (ValueError,IndexError):
            break
    return out

def boot_audit(z, info, out):
    raw=z.read(info)
    if raw[:8]!=b"ANDROID!": return {"name":info.filename,"valid_android_magic":False}
    ksize=struct.unpack_from("<I",raw,8)[0]
    rsize=struct.unpack_from("<I",raw,16)[0]
    page=struct.unpack_from("<I",raw,36)[0]
    version=struct.unpack_from("<I",raw,40)[0]
    hsize=1648 if version==1 else 1632
    if page<512 or page>65536 or ksize<=0 or rsize<=0:
        return {"name":info.filename,"header_sane":False,"kernel_size":ksize,"ramdisk_size":rsize,"page_size":page,"header_version":version}
    off=align(hsize,page)+align(ksize,page)
    ram=raw[off:off+rsize]
    if len(ram)!=rsize: return {"name":info.filename,"header_sane":False,"reason":"ramdisk truncated"}
    out.mkdir(parents=True,exist_ok=True)
    rp=out/(Path(info.filename).name+".ramdisk"); rp.write_bytes(ram)
    compression="unknown"; cpio=ram
    if ram[:2]==b"\x1f\x8b":
        compression="gzip"
        try: cpio=gzip.decompress(ram)
        except Exception: cpio=b""
    elif ram[:4]==b"\x04\x22\x4d\x18": compression="lz4"
    elif ram[:4]==b"\x28\xb5\x2f\xfd": compression="zstd"
    files=parse_cpio(cpio) if cpio else {}
    fstab={}
    for name,body in files.items():
        if "fstab" in name.lower():
            fstab[name]=body.decode("utf-8","replace")
    init=[n for n in files if n.endswith(".rc") and ("init" in n.lower() or "uevent" in n.lower())]
    return {"name":info.filename,"header_sane":True,"kernel_size":ksize,"ramdisk_size":rsize,"page_size":page,"header_version":version,"ramdisk_compression":compression,"ramdisk_path":str(rp),"cpio_entries":len(files),"fstab":fstab,"init_rc_candidates":init}

def ranges(encoded):
    nums=[int(x) for x in encoded.split(",") if x]
    if not nums: return []
    n=nums[0]
    if n!=len(nums)-1 or n%2: raise ValueError("invalid transfer-list range encoding")
    return [(nums[i],nums[i+1]) for i in range(1,len(nums),2)]

def reconstruct(data_path, transfer_text, output_path):
    lines=transfer_text.splitlines()
    if len(lines)<4 or lines[0].strip() not in ("3","4"): raise ValueError("Only transfer-list version 3 or 4 is accepted")
    total_blocks=int(lines[1])
    if total_blocks<=0: raise ValueError("transfer-list total block count must be positive")
    counts=collections.Counter()
    commands=[]
    intervals=[]
    new_blocks=0
    written_blocks=0
    erase_ranges_ignored=0
    for line in lines[4:]:
        if not line.strip(): continue
        cmd,_,arg=line.partition(" ")
        counts[cmd]+=1
        if cmd=="erase":
            # Erase ranges describe old-layout/don't-care blocks, not bytes in new.dat.
            if arg.strip(): erase_ranges_ignored += len(ranges(arg))
            continue
        if cmd not in ("new","zero"):
            raise ValueError("unsupported transfer-list command: "+cmd)
        for start,end in ranges(arg):
            if start<0 or end<=start: raise ValueError(f"invalid target range: {line!r}")
            if end>total_blocks: raise ValueError(f"new/zero range exceeds target image: end={end}, total_blocks={total_blocks}, command={line!r}")
            intervals.append((start,end,cmd,line))
            written_blocks += end-start
            if cmd=="new": new_blocks += end-start
            commands.append((cmd,start,end,line))
    ordered=sorted(intervals,key=lambda x:(x[0],x[1]))
    for previous,current in zip(ordered,ordered[1:]):
        if current[0]<previous[1]:
            raise ValueError(f"overlapping new/zero target ranges: {previous[3]!r} and {current[3]!r}")
    max_end=max((x[1] for x in intervals),default=0)
    if written_blocks!=total_blocks:
        raise ValueError(f"transfer-list coverage mismatch: header_total={total_blocks}, new+zero ranges={written_blocks}")
    if max_end!=total_blocks:
        raise ValueError(f"transfer-list image end mismatch: header_total={total_blocks}, max_range_end={max_end}")
    expected_new_bytes=new_blocks*BLOCK
    actual_new_bytes=Path(data_path).stat().st_size
    if actual_new_bytes!=expected_new_bytes:
        raise ValueError(f"new.dat byte count mismatch: expected={expected_new_bytes}, actual={actual_new_bytes}")
    output_path.parent.mkdir(parents=True,exist_ok=True)
    image_bytes=total_blocks*BLOCK
    new_written=0
    with open(data_path,"rb") as src, open(output_path,"wb") as dst:
        dst.truncate(image_bytes)
        for cmd,start,end,line in commands:
            if cmd=="new":
                dst.seek(start*BLOCK)
                left=(end-start)*BLOCK
                while left:
                    chunk=src.read(min(left,8*1024*1024))
                    if not chunk: raise ValueError("new.dat ended before transfer-list ranges")
                    dst.write(chunk); left-=len(chunk); new_written+=len(chunk)
        if src.read(1): raise ValueError("new.dat contains unconsumed bytes after transfer-list commands")
    if new_written!=expected_new_bytes:
        raise ValueError(f"new.dat written byte count mismatch: expected={expected_new_bytes}, actual={new_written}")
    return {"total_blocks":total_blocks,"new_blocks":new_blocks,"zero_blocks":written_blocks-new_blocks,
            "erase_ranges_ignored":erase_ranges_ignored,"image_blocks":total_blocks,"image_bytes":image_bytes,
            "new_data_bytes_written":new_written,"command_counts":dict(counts),"output":str(output_path)}

def debugfs(image, command):
    p=subprocess.run(["debugfs","-R",command,str(image)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    return p.stdout.strip()

def inspect_vendor_binary(image, internal_path, temp_dir):
    name=Path(internal_path).name
    output=Path(temp_dir)/(name+".bin")
    result={"path":internal_path}
    proc=subprocess.run(["debugfs","-R",f"dump {internal_path} {output}",str(image)],
                        text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if not output.is_file():
        result["dump_status"]="not found or not a regular file"
        result["debugfs_output"]=proc.stdout.strip()[:1000]
        return result
    data=output.read_bytes()
    result["size"]=len(data)
    result["sha256"]=hashlib.sha256(data).hexdigest()
    header=subprocess.run(["readelf","-h",str(output)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    result["elf_header"]=header.stdout.strip()[:3000]
    class_match=re.search(r"Class:\s+(\S+)",header.stdout)
    machine_match=re.search(r"Machine:\s+(.+)",header.stdout)
    result["elf_class"]=class_match.group(1) if class_match else None
    result["elf_machine"]=machine_match.group(1).strip() if machine_match else None
    dynamic=subprocess.run(["readelf","-d",str(output)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    result["needed_libraries"]=re.findall(r"Shared library: \[(.*?)\]",dynamic.stdout)
    soname_match=re.search(r"Library soname: \[(.*?)\]",dynamic.stdout)
    result["soname"]=soname_match.group(1) if soname_match else None
    symbols=subprocess.run(["readelf","-Ws",str(output)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    result["kgsl_related_symbols"]=[line.strip() for line in symbols.stdout.splitlines() if re.search(r"kgsl|adreno|ion_|dma_buf|drm_",line,re.I)][:120]
    strings=subprocess.run(["strings","-a",str(output)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    string_lines=list(dict.fromkeys(x.strip() for x in strings.stdout.splitlines() if x.strip()))
    device_patterns=re.compile(r"/dev/|kgsl|mdss|sde|/dri|drm|fb0|msm_fb|adreno|gmu|ion|dma_buf|dpu|mdp|mixer|overlay|rotator",re.I)
    display_patterns=re.compile(r"sdm|composer|gralloc|panel|dsi|qservice|qcom",re.I)
    ioctl_patterns=re.compile(r"IOCTL_KGSL|KGSL_IOCTL|kgsl.*ioctl|ioctl.*kgsl",re.I)
    result["kgsl_ioctl_strings"]=[x for x in string_lines if ioctl_patterns.search(x)][:100]
    result["device_interface_strings"]=[x for x in string_lines if device_patterns.search(x)][:120]
    result["display_interface_strings"]=[x for x in string_lines if display_patterns.search(x)][:100]
    result["interface_strings"]=result["device_interface_strings"]+result["display_interface_strings"]
    result["dump_status"]="PASS"
    return result

def inspect_vendor_firmware(image, internal_path, temp_dir):
    output=Path(temp_dir)/(Path(internal_path).name+".fw")
    proc=subprocess.run(["debugfs","-R",f"dump {internal_path} {output}",str(image)],
                        text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    result={"path":internal_path}
    if not output.is_file():
        result["dump_status"]="not found or not a regular file"
        result["debugfs_output"]=proc.stdout.strip()[:1000]
        return result
    data=output.read_bytes()
    result["size"]=len(data)
    result["sha256"]=hashlib.sha256(data).hexdigest()
    if internal_path.endswith((".mdt",".elf")):
        header=subprocess.run(["readelf","-h",str(output)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        program=subprocess.run(["readelf","-lW",str(output)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        loads=[]
        for line in program.stdout.splitlines():
            fields=line.split()
            if len(fields)>=8 and fields[0]=="LOAD":
                try:
                    loads.append({"offset":int(fields[1],16),"vaddr":int(fields[2],16),
                                  "paddr":int(fields[3],16),"filesz":int(fields[4],16),
                                  "memsz":int(fields[5],16),"align":int(fields[-1],16)})
                except ValueError:
                    continue
        # Parse raw ELF32 program headers because readelf's human-readable
        # flags omit Qualcomm's QCOM_MDT_RELOCATABLE bit (BIT(27)).
        if data[:4] == b"\x7fELF" and len(data) >= 52 and data[4] == 1:
            endian = "<" if data[5] == 1 else ">" if data[5] == 2 else None
            if endian:
                phoff = struct.unpack_from(endian + "I", data, 28)[0]
                phentsize = struct.unpack_from(endian + "H", data, 42)[0]
                phnum = struct.unpack_from(endian + "H", data, 44)[0]
                raw_loads = []
                for index in range(phnum):
                    off = phoff + index * phentsize
                    if off + 32 > len(data) or phentsize < 32:
                        break
                    p_type, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_flags, p_align = struct.unpack_from(endian + "IIIIIIII", data, off)
                    if p_type != 1 or not p_memsz or (p_flags & (7 << 24)) == (2 << 24):
                        continue
                    raw_loads.append({"index":index,"offset":p_offset,"vaddr":p_vaddr,
                                      "paddr":p_paddr,"filesz":p_filesz,"memsz":p_memsz,
                                      "flags":p_flags,"flags_hex":hex(p_flags),
                                      "relocatable":bool(p_flags & (1 << 27)),"align":p_align})
                if raw_loads:
                    low=min(x["paddr"] for x in raw_loads)
                    high=max(x["paddr"]+x["memsz"] for x in raw_loads)
                    aligned_high=(high+4095)//4096*4096
                    result["raw_load_segments"]=raw_loads
                    result["qcom_mdt_min_address"]=low
                    result["qcom_mdt_max_address_aligned"]=aligned_high
                    result["qcom_mdt_get_size_bytes"]=aligned_high-low
                    result["qcom_mdt_relocatable"]=any(x["relocatable"] for x in raw_loads)
        if loads:
            low=min(x["paddr"] for x in loads)
            high=max(x["paddr"]+x["memsz"] for x in loads)
            result["load_segments"]=loads
            result["total_memsz"]=sum(x["memsz"] for x in loads)
            result["physical_address_span"]=high-low
        result["elf_header"]=header.stdout.strip()[:2000]
        result["program_headers"]=program.stdout.strip()[:5000]
    result["dump_status"]="PASS"
    return result

p=argparse.ArgumentParser()
p.add_argument("--zip",required=True)
p.add_argument("--out",required=True)
a=p.parse_args()
out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
result={"boot_images":[],"partitions":[],"notes":[]}
with zipfile.ZipFile(a.zip) as z:
    byname={Path(i.filename).name:i for i in z.infolist()}
    for name,info in byname.items():
        low=name.lower()
        if low=="boot.img" or low.startswith("boot-") or low=="vendor_boot.img":
            result["boot_images"].append(boot_audit(z,info,out/"boot"))
    for part in ("system","system_ext","vendor"):
        dat_name=part+".new.dat.br"; tl_name=part+".transfer.list"
        if dat_name not in byname or tl_name not in byname: continue
        compressed=out/(part+".new.dat.br"); data=out/(part+".new.dat"); image=out/(part+".img")
        with z.open(byname[dat_name]) as src, open(compressed,"wb") as dst: shutil.copyfileobj(src,dst,8*1024*1024)
        with open(data,"wb") as dst:
            subprocess.run(["brotli","-d","-c",str(compressed)],check=True,stdout=dst)
        transfer=z.read(byname[tl_name]).decode("ascii","replace")
        rec=reconstruct(data,transfer,image)
        blkid=subprocess.run(["blkid","-p","-o","export",str(image)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        fs=blkid.stdout.strip()
        fs_match=re.search(r"(?m)^TYPE=(\\S+)$",fs)
        filesystem_type=fs_match.group(1) if fs_match else None
        header=debugfs(image,"stats")
        root=debugfs(image,"ls -p /")
        etc=debugfs(image,"ls -p /etc")
        fstab=debugfs(image,"cat /etc/fstab.qcom")
        module_paths=(
            ["/lib","/lib/modules","/system_dlkm","/system_dlkm/lib/modules","/vendor_dlkm","/vendor_dlkm/lib/modules","/odm_dlkm","/odm_dlkm/lib/modules"]
            if part=="system" else
            ["/lib","/lib/modules","/vendor_dlkm","/vendor_dlkm/lib/modules","/odm_dlkm","/odm_dlkm/lib/modules","/modules"]
            if part=="vendor" else
            ["/lib","/lib/modules","/vendor_dlkm","/vendor_dlkm/lib/modules","/odm_dlkm","/odm_dlkm/lib/modules"]
        )
        module_inventory={path:debugfs(image,"ls -p "+path)[:12000] for path in module_paths}
        vendor_files={}
        if part=="vendor":
            for path in ("/build.prop","/etc/vintf/manifest.xml","/etc/init","/etc/init/hw","/lib","/vendor_dlkm","/odm_dlkm","/etc/modules.load",
                         "/etc/modules.dep","/lib/modules/modules.load","/lib/modules/modules.dep",
                         "/vendor_dlkm/lib/modules/modules.load","/vendor_dlkm/lib/modules/modules.dep",
                         "/odm_dlkm/lib/modules/modules.load","/odm_dlkm/lib/modules/modules.dep",
                         "/lib64/egl","/lib64/hw","/firmware","/firmware_mnt","/bt_firmware","/dsp"):
                command="ls -p "+path if path in ("/etc/init","/etc/init/hw","/lib","/vendor_dlkm","/odm_dlkm","/lib64/egl","/lib64/hw","/firmware","/firmware_mnt","/bt_firmware","/dsp") else "cat "+path
                vendor_files[path]=debugfs(image,command)[:16000]
        vendor_binary_abi=[]
        vendor_firmware_abi=[]
        if part=="vendor":
            binary_paths=(
                "/lib/hw/hwcomposer.sdm845.so",
                "/lib/hw/gralloc.sdm845.so",
                "/lib/hw/vulkan.adreno.so",
                "/lib/libgsl.so",
                "/lib/libadreno_utils.so",
                "/lib/egl/libEGL_adreno.so",
                "/lib/egl/libGLESv1_CM_adreno.so",
                "/lib/egl/libGLESv2_adreno.so",
                "/lib64/hw/hwcomposer.sdm845.so",
                "/lib64/hw/gralloc.sdm845.so",
                "/lib64/hw/vulkan.adreno.so",
                "/lib64/libsdmcore.so",
                "/lib64/libsdmutils.so",
                "/lib64/libqservice.so",
                "/lib64/libqdutils.so",
                "/lib64/libdisplayconfig.qti.so",
                "/lib64/libgsl.so",
                "/lib64/libadreno_utils.so",
                "/lib64/egl/libEGL_adreno.so",
                "/lib64/egl/libGLESv1_CM_adreno.so",
                "/lib64/egl/libGLESv2_adreno.so",
            )
            firmware_paths=(
                "/firmware/a630_zap.mdt",
                "/firmware/a630_zap.elf",
                "/firmware/a630_zap.b00",
                "/firmware/a630_zap.b01",
                "/firmware/a630_zap.b02",
                "/firmware/a630_gmu.bin",
                "/firmware/a630_sqe.fw",
            )
            with tempfile.TemporaryDirectory(prefix="vendor-abi-") as temp_dir:
                for binary_path in binary_paths:
                    vendor_binary_abi.append(inspect_vendor_binary(image,binary_path,temp_dir))
                for firmware_path in firmware_paths:
                    vendor_firmware_abi.append(inspect_vendor_firmware(image,firmware_path,temp_dir))
        result["partitions"].append({"name":part,"reconstruction":rec,"filesystem_type":filesystem_type,"blkid":fs,
            "debugfs_superblock":header[:6000],"root_listing":root[:12000],
            "etc_listing":etc[:12000],"etc_fstab_qcom":fstab[:20000],
            "module_inventory":module_inventory,"vendor_abi_files":vendor_files,"vendor_binary_abi":vendor_binary_abi,"vendor_firmware_abi":vendor_firmware_abi})
        data.unlink(missing_ok=True); compressed.unlink(missing_ok=True); image.unlink(missing_ok=True)
result["notes"]=[
 "Partition payloads are reconstructed from Brotli-decoded new.dat streams and Android transfer-list v4 commands. Any unsupported command or byte-count mismatch fails the audit.",
 "New/zero ranges are bounds-checked, checked for overlap and required to cover the exact transfer-list image size; erase ranges are counted but ignored as old-layout metadata.",
 "Filesystem type is recorded from blkid; fstab declarations and image superblocks do not prove runtime mount success.",
 "Boot ramdisk fstab text is extracted only when the ramdisk is gzip-compressed newc CPIO.",
 "Module directories and vendor ABI files are inspected read-only with debugfs; missing paths are reported as missing and do not prove a module is absent from another partition.",
 "Vendor ELF libraries are parsed with readelf and strings only; they are never executed.",
 "Adreno firmware files are hashed and MDT program headers are inspected only; no firmware is executed or flashed."
]
(out/"partition-audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"boot_images":result["boot_images"],"partitions":[{"name":x["name"],"reconstruction":x["reconstruction"],"filesystem_type":x["filesystem_type"],"blkid":x["blkid"]} for x in result["partitions"]],"notes":result["notes"]},indent=2))
