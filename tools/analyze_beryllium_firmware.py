#!/usr/bin/env python3
"""Read-only semantic audit of POCO F1 firmware installer targets and payload hashes."""
import argparse, hashlib, io, json, re, zipfile
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--zip",required=True)
p.add_argument("--report",required=True)
a=p.parse_args()
package=Path(a.zip)
result={"package":package.name,"sha256":hashlib.sha256(package.read_bytes()).hexdigest(),
        "metadata":{},"device_guard":None,"target_build":None,"partition_writes":[],
        "payloads":{},"warnings":[]}
with zipfile.ZipFile(package) as z:
    bad=z.testzip()
    if bad: raise SystemExit("ZIP CRC failure: "+bad)
    names=set(z.namelist())
    meta_name="META-INF/com/android/metadata"
    script_name="META-INF/com/google/android/updater-script"
    if meta_name in names:
        for line in z.read(meta_name).decode("utf-8","replace").splitlines():
            if "=" in line:
                k,v=line.split("=",1); result["metadata"][k.strip()]=v.strip()
    if script_name not in names:
        raise SystemExit("Missing recovery updater-script")
    text=z.read(script_name).decode("utf-8","replace")
    m=re.search(r'getprop\("ro\.product\.device"\)\s*==\s*"([^"]+)"',text)
    result["device_guard"]=m.group(1) if m else None
    m=re.search(r'Target:\s*([^"\n]+)',text)
    if m: result["target_build"]=m.group(1).strip()
    writes=re.findall(r'package_extract_file\("([^"]+)",\s*"([^"]+)"\)',text)
    for src,dst in writes:
        if src not in names:
            raise SystemExit("Installer references missing payload: "+src)
        if not dst.startswith("/dev/block/bootdevice/by-name/"):
            result["warnings"].append("Unexpected write target: "+dst)
        payload=z.read(src)
        result["partition_writes"].append({"source":src,"target":dst,"size":len(payload),
            "sha256":hashlib.sha256(payload).hexdigest()})
        result["payloads"][src]={"size":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}
    if result["device_guard"]!="beryllium":
        result["warnings"].append("Installer device guard is not exactly beryllium")
    if not result["metadata"].get("pre-device") and not result["device_guard"]:
        result["warnings"].append("No device guard found")
    result["notes"]=[
      "Installer script was read as text only; update-binary and installer commands were not executed.",
      "Partition targets are static script declarations and do not prove the running device's by-name map.",
      "A/B suffixes are preserved exactly as written; no inactive-slot or active-slot state was inferred.",
      "Payload hashes identify this package's bytes, not firmware version compatibility or flash safety."
    ]
Path(a.report).parent.mkdir(parents=True,exist_ok=True)
Path(a.report).write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"package":result["package"],"device_guard":result["device_guard"],
 "target_build":result["target_build"] or result["metadata"].get("post-build"),
 "pre_device":result["metadata"].get("pre-device"),
 "post_build":result["metadata"].get("post-build"),
 "write_count":len(result["partition_writes"]),
 "targets":[x["target"] for x in result["partition_writes"]],
 "warnings":result["warnings"]},indent=2))
