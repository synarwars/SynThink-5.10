#!/usr/bin/env python3
import argparse, hashlib, json, zipfile
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--zip",required=True)
p.add_argument("--release-json",required=True)
p.add_argument("--report",required=True)
a=p.parse_args()
zpath=Path(a.zip)
meta=json.loads(Path(a.release_json).read_text())
h=hashlib.sha256()
with zpath.open("rb") as f:
    for chunk in iter(lambda:f.read(8*1024*1024),b""):
        h.update(chunk)
sha=h.hexdigest()
size=zpath.stat().st_size
asset=next((x for x in meta.get("assets",[]) if x.get("name")==zpath.name),None)
if asset is None:
    raise SystemExit("Asset not found in release metadata")
if asset.get("size") is not None and size!=asset["size"]:
    raise SystemExit("Downloaded asset size mismatch")
expected=(asset.get("digest") or "").removeprefix("sha256:")
if expected and sha.lower()!=expected.lower():
    raise SystemExit("Downloaded asset SHA-256 mismatch")
entries=[]
boots=[]
with zipfile.ZipFile(zpath) as z:
    bad=z.testzip()
    if bad:
        raise SystemExit("ZIP CRC failure: "+bad)
    for i in z.infolist():
        entries.append({"path":i.filename,"size":i.file_size,"compressed_size":i.compress_size,"crc32":format(i.CRC,"08x"),"compression":i.compress_type})
        base=Path(i.filename).name.lower()
        if not i.is_dir() and (base in ("boot.img","vendor_boot.img","dtbo.img","vbmeta.img") or base.startswith("boot-")):
            with z.open(i) as stream:
                head=stream.read(4096)
            b={"name":i.filename,"size":i.file_size,"android_boot_header":head[:8]==b"ANDROID!"}
            if b["android_boot_header"] and len(head)>=44:
                b["kernel_size"]=int.from_bytes(head[8:12],"little")
                b["ramdisk_size"]=int.from_bytes(head[16:20],"little")
                b["page_size"]=int.from_bytes(head[36:40],"little")
                b["word_at_offset_40"]=int.from_bytes(head[40:44],"little")
            boots.append(b)
names=[Path(x["path"]).name.lower() for x in entries]
report={"release":{"tag":meta.get("tag_name"),"name":meta.get("name"),"url":meta.get("html_url"),"asset":asset.get("name"),"asset_id":asset.get("id"),"digest":asset.get("digest")},
"download":{"size":size,"sha256":sha},"zip":{"integrity":"PASS","entry_count":len(entries),"entries":entries},"boot_images":boots,
"presence":{"boot_img":"boot.img" in names,"dtbo_img":"dtbo.img" in names,"vbmeta_img":"vbmeta.img" in names,
"system_image":any(n.startswith("system") and n.endswith((".img",".bin")) for n in names),
"vendor_image":any(n.startswith("vendor") and n.endswith((".img",".bin")) for n in names),
"fstab":any("fstab" in n for n in names),"transfer_lists":any(n.endswith(".transfer.list") for n in names)},
"limitations":["ZIP CRC verification is not proof of boot compatibility.","Transfer-list files are metadata, not partition image payloads.","System filesystem and partition mapping need image or device evidence.","Vendor module ABI and physical POCO F1 boot require separate validation."]}
Path(a.report).write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps({"tag":meta.get("tag_name"),"asset":zpath.name,"size":size,"sha256":sha,"zip_integrity":"PASS","entry_count":len(entries),"boot_images":boots,"presence":report["presence"]},indent=2))
