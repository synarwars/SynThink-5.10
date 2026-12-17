#!/usr/bin/env python3
"""Validate the SDM845/Adreno 630 KGSL DTB binding and static resource contract."""
from __future__ import annotations
import argparse, shutil, subprocess
from pathlib import Path

def get(dtb, node, prop, kind="s"):
    p=subprocess.run(["fdtget","-t",kind,str(dtb),node,prop],text=True,capture_output=True,check=False)
    return p.stdout.strip() if p.returncode == 0 else None

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("dtb",type=Path); ap.add_argument("--output",type=Path)
    a=ap.parse_args(); dtb=a.dtb
    if not dtb.is_file() or not dtb.stat().st_size: raise SystemExit(f"missing/empty KGSL DTB: {dtb}")
    if not shutil.which("fdtget"): raise SystemExit("fdtget is required (device-tree-compiler package)")
    gpu="/soc@0/gpu@5000000"; gmu="/soc@0/gmu@506a000"
    iommu="/soc@0/qcom,kgsl-iommu"; hyp="/soc@0/kgsl-hyp"; smmu="/soc@0/iommu@5040000"
    checks=[]; errors=[]
    def expect(n,p,w,t="s"):
        v=get(dtb,n,p,t); checks.append((n,p,w,v if v is not None else "<absent>"))
        if v != w: errors.append(f"{n}:{p}: expected {w!r}, got {v!r}")
    def has_prop(n,p):
        r=subprocess.run(["fdtget","-p",str(dtb),n],text=True,capture_output=True,check=False)
        return r.returncode == 0 and p in r.stdout.split()
    def present(n,p):
        exists=has_prop(n,p); checks.append((n,p,"present",str(exists)))
        if not exists: errors.append(f"{n}:{p}: required property absent")
    def absent(n,p):
        exists=has_prop(n,p); checks.append((n,p,"absent",str(not exists)))
        if exists: errors.append(f"{n}:{p}: must be absent")
    expect(gpu,"compatible","qcom,kgsl-3d0"); expect(gpu,"status","okay")
    expect(gmu,"compatible","qcom,gpu-gmu"); expect(gmu,"status","okay")
    expect(iommu,"compatible","qcom,kgsl-smmu-v2"); expect(hyp,"compatible","qcom,pil-tz-generic")
    sc=get(dtb,smmu,"compatible") or ""; checks.append((smmu,"compatible","contains qcom,sdm845-smmu-v2",sc))
    if "qcom,sdm845-smmu-v2" not in sc: errors.append("SDM845 Adreno SMMU provider missing")
    expect(gpu,"reg-names","kgsl_3d0_reg_memory cx_dbgc cx_misc")
    expect(gpu,"interrupt-names","kgsl_3d0_irq")
    expect(gmu,"reg-names","kgsl_gmu_reg kgsl_gmu_pdc_reg")
    expect(gmu,"interrupt-names","kgsl_hfi_irq kgsl_gmu_irq")
    expect(gmu,"clock-names","gmu_clk cxo_clk axi_clk memnoc_clk")
    expect(iommu,"reg","0 5040000 0 10000","x")
    expect(iommu,"clock-names","gcc_gpu_memnoc_gfx gcc_gpu_snoc_dvm_gfx gpu_cc_cx_gmu gcc_bimc_gpu_axi gcc_gpu_ahb")
    expect(gpu,"power-domain-names","cx gx"); expect(gpu,"interconnect-names","gpu_icc_path l3_path")
    present(gpu,"power-domains"); present(gpu,"interconnects")
    absent(gmu,"power-domains"); absent(gmu,"iommus"); absent(gmu,"operating-points-v2"); absent(gpu,"iommus"); absent(gpu,"operating-points-v2"); absent(gpu,"qcom,gmu")
    expect(gpu,"qcom,chipid","6030001","x"); expect(gpu,"qcom,initial-pwrlevel","4","u"); present(gpu,"qcom,no-nap")
    expect(gpu,"qcom,bus-table-ddr","0 1648000 2724000 4068000 6220000","u")
    freqs=(596000000,520000000,414000000,342000000,257000000); levels=(320,256,192,128,64); buses=(4,4,3,2,1)
    for i,(f,l,b) in enumerate(zip(freqs,levels,buses)):
        n=f"{gpu}/qcom,gpu-pwrlevels/qcom,gpu-pwrlevel@{i}"
        expect(n,"qcom,gpu-freq",str(f),"u"); expect(n,"qcom,level",str(l),"u")
        expect(n,"qcom,bus-freq",str(b),"u"); expect(n,"qcom,bus-min",str(b),"u"); expect(n,"qcom,bus-max",str(b),"u")
    for i,f in enumerate((0,806400000,1305600000)):
        expect(f"{gpu}/qcom,l3-pwrlevels/qcom,l3-pwrlevel@{i}","qcom,l3-freq",str(f),"u")
    for i,(page,res) in enumerate(zip((4096,8192,65536,1048576),(2048,1024,256,32))):
        n=f"{gpu}/qcom,gpu-mempools/qcom,gpu-mempool@{i}"
        expect(n,"qcom,mempool-page-size",str(page),"u"); expect(n,"qcom,mempool-reserved",str(res),"u")
    present(f"{iommu}/gfx3d_user","iommus"); expect(f"{iommu}/gfx3d_user","qcom,gpu-offset","48000","x")
    present(f"{gmu}/gmu_user","iommus"); present(f"{gmu}/gmu_kernel","iommus")
    expect(hyp,"qcom,firmware-name","a630_zap"); present(hyp,"memory-region")
    expect(gpu,"qcom,tsens-name","tsens_tz_sensor12"); expect(gpu,"tzone-names","gpu0-usr gpu1-usr")
    expect(gpu,"#cooling-cells","2","u"); expect(gpu,"qcom,pm-qos-active-latency","460","u")
    expect(gpu,"qcom,idle-timeout","80","u"); expect(gpu,"qcom,highest-bank-bit","15","u")
    expect(gpu,"qcom,min-access-length","32","u"); expect(gpu,"qcom,ubwc-mode","2","u")
    expect(gpu,"qcom,snapshot-size","1048576","u")
    present(gpu,"qcom,gpu-quirk-hfi-use-reg"); present(gpu,"qcom,gpu-quirk-secvid-set-once")
    lines=["# SDM845 KGSL DTB contract audit","",f"- DTB: {dtb}",f"- Checks: {len(checks)}",f"- Result: {'FAIL' if errors else 'PASS'}","","## Checked properties",""]
    lines += [f"- {n}:{p} expected {w}; actual {v}" for n,p,w,v in checks]
    if errors: lines += ["","## Errors",""]+[f"- {e}" for e in errors]
    lines += ["","Static DTB contract only; firmware availability, GPU bring-up, rendering, suspend/resume and physical boot are not proven."]
    report="\n".join(lines)+"\n"
    if a.output: a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(report)
    print(report,end=""); return 1 if errors else 0
if __name__=="__main__": raise SystemExit(main())
