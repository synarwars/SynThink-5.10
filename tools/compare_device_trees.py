#!/usr/bin/env python3
"""Compare the Arrosos13 Beryllium DTB candidates with the Build #26 DTB."""
import argparse, collections, json, struct, zipfile
from pathlib import Path

MAGIC=b"\xd0\x0d\xfe\xed"

def parse_tree(buf):
    if len(buf)<40 or buf[:4]!=MAGIC: return None
    _,total,off_struct,off_strings,off_rsv,version,last,bootcpu,size_strings,size_struct=struct.unpack_from(">10I",buf,0)
    if total>len(buf) or total<40: return None
    start=off_struct; end=start+size_struct; strings=off_strings
    if end>total or strings+size_strings>total: return None
    pos=start; stack=[]; nodes={}; root={}
    while pos+4<=end:
        token=struct.unpack_from(">I",buf,pos)[0]; pos+=4
        if token==1:
            z=buf.find(b"\0",pos,end)
            if z<0: return None
            name=buf[pos:z].decode("utf-8","replace")
            pos=(z+1+3)//4*4
            path="/" if not stack else (stack[-1].rstrip("/")+"/"+name if name else stack[-1])
            stack.append(path); nodes[path]={}
        elif token==2:
            if stack: stack.pop()
        elif token==3:
            if pos+8>end: return None
            length,nameoff=struct.unpack_from(">II",buf,pos); pos+=8
            if pos+length>end or strings+nameoff>=total: return None
            z=buf.find(b"\0",strings+nameoff,strings+size_strings)
            if z<0: return None
            key=buf[strings+nameoff:z].decode("utf-8","replace")
            value=buf[pos:pos+length]; pos=(pos+length+3)//4*4
            if stack: nodes[stack[-1]][key]=value
            if len(stack)==1: root[key]=value
        elif token==4: pass
        elif token==9: break
        else: return None
    def strings_prop(k):
        return [x for x in root.get(k,b"").decode("utf-8","replace").split("\0") if x]
    def cells(k):
        b=root.get(k,b"")
        return [int.from_bytes(b[i:i+4],"big") for i in range(0,len(b)-3,4)]
    comps=collections.Counter()
    for props in nodes.values():
        for x in props.get("compatible",b"").decode("utf-8","replace").split("\0"):
            if x: comps[x]+=1
    return {"total_size":total,"version":version,"nodes":nodes,"node_count":len(nodes),
      "root_model":strings_prop("model"),"root_compatible":strings_prop("compatible"),
      "msm_id":cells("qcom,msm-id"),"board_id":cells("qcom,board-id"),
      "compatible_counts":dict(comps),"root_address_cells":cells("#address-cells"),"root_size_cells":cells("#size-cells")}

def reserved_regions(tree):
    if not tree: return []
    nodes=tree["nodes"]
    parent=nodes.get("/reserved-memory",{})
    def cell_count(props,key,default):
        raw=props.get(key,b"")
        return int.from_bytes(raw[:4],"big") if len(raw)>=4 else default
    ac=cell_count(parent,"#address-cells",tree["root_address_cells"][0] if tree["root_address_cells"] else 2)
    sc=cell_count(parent,"#size-cells",tree["root_size_cells"][0] if tree["root_size_cells"] else 2)
    stride=ac+sc
    out=[]
    for path,props in nodes.items():
        if not path.startswith("/reserved-memory/") or "reg" not in props or stride<=0: continue
        raw=props["reg"]
        cells=[int.from_bytes(raw[i:i+4],"big") for i in range(0,len(raw)-3,4)]
        if len(cells)%stride: 
            out.append({"path":path,"malformed_reg_cells":len(cells),"expected_stride":stride})
            continue
        compat=[x for x in props.get("compatible",b"").decode("utf-8","replace").split("\0") if x]
        for n in range(0,len(cells),stride):
            addr=sum(cells[n+i] << (32*(ac-i-1)) for i in range(ac))
            size=sum(cells[n+ac+i] << (32*(sc-i-1)) for i in range(sc))
            out.append({"path":path,"name":path.rsplit("/",1)[-1],"start":addr,"size":size,
                        "end_exclusive":addr+size,"no_map":"no-map" in props,
                        "reusable":"reusable" in props,"compatible":compat})
    return out

def compare_reserved_memory(rom,build):
    rr=reserved_regions(rom); br=reserved_regions(build)
    exact=[]; overlaps=[]
    for r in rr:
        for b in br:
            if r.get("start") is None or b.get("start") is None: continue
            if r["start"]==b["start"] and r["size"]==b["size"]:
                exact.append({"rom":r["path"],"build":b["path"],"start":r["start"],"size":r["size"]})
            elif max(r["start"],b["start"]) < min(r["end_exclusive"],b["end_exclusive"]):
                overlaps.append({"rom":r["path"],"build":b["path"],
                    "rom_range":[r["start"],r["end_exclusive"]],
                    "build_range":[b["start"],b["end_exclusive"]]})
    exact_rom={x["rom"] for x in exact}; exact_build={x["build"] for x in exact}
    return {"rom_regions":rr,"build_regions":br,"exact_matches":exact,"overlaps":overlaps,
            "rom_without_exact_match":[x for x in rr if x.get("path") not in exact_rom],
            "build_without_exact_match":[x for x in br if x.get("path") not in exact_build],
            "note":"Address overlap is a review blocker, not proof of corruption; regions must be reconciled against the actual board firmware map."}

def find_trees(data):
    out=[]; pos=0
    while True:
        off=data.find(MAGIC,pos)
        if off<0: break
        if off+40<=len(data):
            size=struct.unpack_from(">I",data,off+4)[0]
            if 40<=size<=8*1024*1024 and off+size<=len(data):
                t=parse_tree(data[off:off+size])
                if t: out.append({"offset":off,"tree":t})
        pos=off+4
    return out

p=argparse.ArgumentParser()
p.add_argument("--rom-kernel",required=True)
p.add_argument("--build-artifact",required=True)
p.add_argument("--out",required=True)
a=p.parse_args()
rom_data=Path(a.rom_kernel).read_bytes()
trees=find_trees(rom_data)
with zipfile.ZipFile(a.build_artifact) as z:
    build_tree=parse_tree(z.read("sdm845-xiaomi-beryllium.dtb"))
    config=z.read("kernel.config").decode("utf-8","replace")
if not build_tree: raise SystemExit("Build DTB invalid")
build_ids=(build_tree["msm_id"],build_tree["board_id"])
for x in trees:
    t=x["tree"]
    x["matches_build_msm_id"]=t["msm_id"]==build_ids[0]
    x["matches_build_board_id"]=t["board_id"]==build_ids[1]
    x["matches_build_both_ids"]=x["matches_build_msm_id"] and x["matches_build_board_id"]
matches=[x for x in trees if x["matches_build_both_ids"]]
selected=matches[0] if len(matches)==1 else None
rom_tree=selected["tree"] if selected else None
romc=collections.Counter(rom_tree["compatible_counts"]) if rom_tree else collections.Counter()
buildc=collections.Counter(build_tree["compatible_counts"])
rom_only=sorted((romc-buildc).items(),key=lambda x:(-x[1],x[0]))
build_only=sorted((buildc-romc).items(),key=lambda x:(-x[1],x[0]))
config_flags={k:next((line.split("=",1)[1] for line in config.splitlines() if line.startswith(k+"=")),None)
 for k in ("CONFIG_DRM_MSM","CONFIG_QCOM_KGSL")}
critical={}
for label,terms in {
 "Android GPU ABI":["qcom,kgsl-3d0","qcom,kgsl-busmon","qcom,gpu-gmu"],
 "Android display ABI":["qcom,sde-kms","qcom,dsi-ctrl-hw-v2.2","qcom,dsi-phy-v3.0"],
 "Mainline GPU/display":["qcom,adreno","qcom,adreno-630.2","qcom,sdm845-dpu"],
 "UFS storage":["qcom,ufshc","qcom,sdm845-ufshc"],
 "Thermal sensors":["qcom,sdm845-tsens","qcom,tsens-v2"],
 "IPA networking":["qcom,ipa","qcom,sdm845-ipa"],
 "Camera stack":["qcom,cam-sensor","qcom,csiphy","qcom,cci"],
 "Video codec":["qcom,msm-vidc","qcom,sdm845-venus-v2"],
}.items():
    critical[label]={"rom":{x:romc.get(x,0) for x in terms},"build":{x:buildc.get(x,0) for x in terms}}
result={"rom_fdt_candidates":[{"offset":x["offset"],"model":x["tree"]["root_model"],
 "compatible":x["tree"]["root_compatible"],"msm_id":x["tree"]["msm_id"],
 "board_id":x["tree"]["board_id"],"node_count":x["tree"]["node_count"],
 "matches_build_both_ids":x["matches_build_both_ids"]} for x in trees],
 "build_dtb":{"model":build_tree["root_model"],"compatible":build_tree["root_compatible"],
 "msm_id":build_tree["msm_id"],"board_id":build_tree["board_id"],"node_count":build_tree["node_count"]},
 "selected_rom_dtb":{"offset":selected["offset"],"model":rom_tree["root_model"],
 "compatible":rom_tree["root_compatible"],"msm_id":rom_tree["msm_id"],
 "board_id":rom_tree["board_id"],"node_count":rom_tree["node_count"]} if selected else None,
 "build_config":config_flags,"critical_compatible_audit":critical,"reserved_memory_comparison":compare_reserved_memory(rom_tree,build_tree),
 "rom_only_compatible":rom_only[:120],"build_only_compatible":build_only[:120],
 "notes":[
  "DTB matching here uses qcom,msm-id and qcom,board-id values only; the user's physical board ID still must be read from the device or bootloader.",
  "Different device-tree source families use different node names and compatibles; node-count differences are not a direct percentage of missing hardware support.",
  "The Arrosos13 vendor tree declares KGSL/SDE Android compatibles, while the Build #26 tree advertises Adreno/DRM DPU compatibles. These are different driver/userspace interfaces and require explicit Android HAL compatibility work.",
  "The static DTB comparison does not prove probe success, firmware loading, Android display initialization or boot."
 ]}
out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
(out/"device-tree-compatibility.json").write_text(json.dumps(result,indent=2)+"\n")
lines=["# Arrosos13 Beryllium DTB comparison","",
 f"- Build DTB model: {', '.join(build_tree['root_model'])}",
 f"- Build compatible: {', '.join(build_tree['root_compatible'])}",
 f"- Build qcom,msm-id cells: {build_tree['msm_id']}",
 f"- Build qcom,board-id cells: {build_tree['board_id']}",
 f"- Build DTB nodes: {build_tree['node_count']}",
 f"- Build config DRM_MSM: {config_flags['CONFIG_DRM_MSM']}",
 f"- Build config QCOM_KGSL: {config_flags['CONFIG_QCOM_KGSL'] or 'not present'}",
 "", "## ROM appended DTB candidates","",
 "| Offset | Model | MSM ID | Board ID | Nodes | Matches Build IDs |",
 "|---:|---|---|---|---:|---|"]
for x in result["rom_fdt_candidates"]:
 lines.append(f"| {x['offset']} | {', '.join(x['model'])} | {x['msm_id']} | {x['board_id']} | {x['node_count']} | {x['matches_build_both_ids']} |")
lines += ["","## Critical Android / platform driver interfaces","","| Interface | ROM compatibles | Build compatibles |"]
for k,v in critical.items():
 lines.append(f"| {k} | "+", ".join(f"{a} ({n})" for a,n in v["rom"].items() if n)+" | "+", ".join(f"{a} ({n})" for a,n in v["build"].items() if n)+" |")
lines += ["","## ROM-only compatible strings","","| Compatible | Count |","|---|---:|"]
lines += [f"| {k} | {v} |" for k,v in rom_only[:80]]
lines += ["","## Build-only compatible strings","","| Compatible | Count |","|---|---:|"]
lines += [f"| {k} | {v} |" for k,v in build_only[:80]]
lines += ["","## Reserved-memory range comparison","",
 "| Side | Region | Start | Size | no-map | Compatible |",
 "|---|---|---:|---:|---|---|"]
rm=result["reserved_memory_comparison"]
for side,key in (("ROM","rom_regions"),("Build #26","build_regions")):
 for x in rm[key]:
  if "start" not in x:
   lines.append(f"| {side} | {x['path']} | malformed | - | - | - |")
  else:
   lines.append(f"| {side} | {x['path']} | 0x{x['start']:x} | 0x{x['size']:x} | {x['no_map']} | {', '.join(x['compatible'])} |")
lines += ["","- Exact address+size matches: "+str(len(rm["exact_matches"])),
          "- Overlapping but non-identical ranges: "+str(len(rm["overlaps"])),
          "- ROM regions without exact Build #26 match: "+str(len(rm["rom_without_exact_match"])),
          "- Build #26 regions without exact ROM match: "+str(len(rm["build_without_exact_match"])),
          "- "+rm["note"]]
lines += ["","## Notes",""]+["- "+x for x in result["notes"]]
(out/"DEVICE_TREE_COMPATIBILITY.md").write_text("\n".join(lines)+"\n")
print(json.dumps({"build_dtb":result["build_dtb"],"rom_candidates":result["rom_fdt_candidates"],
 "selected":result["selected_rom_dtb"],"build_config":config_flags,"critical":critical},indent=2))
