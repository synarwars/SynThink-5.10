#!/usr/bin/env python3
"""Compile legacy ION UAPI probes for ARM32 and ARM64 against pinned kernel headers."""
import argparse
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--rom", required=True)
p.add_argument("--beryllium", required=True)
p.add_argument("--target", required=True)
p.add_argument("--report", required=True)
a = p.parse_args()
roots = {"rom_4_9": Path(a.rom), "beryllium_5_4": Path(a.beryllium),
         "target_5_10_3": Path(a.target)}
types = ("ion_allocation_data", "ion_fd_data", "ion_handle_data",
         "ion_custom_data", "ion_heap_data", "ion_heap_query",
         "ion_prefetch_data", "msm_ion_client", "msm_ion_prefetch_data")
macro_re = re.compile(r"^\s*#\s*define\s+((?:ION|MSM_ION|ION_IOC)[A-Za-z0-9_]+)")
def probe(root, arch):
    uapi = root / "include/uapi"
    ion = uapi / "linux/ion.h"
    if not ion.is_file():
        return {"available": False, "reason": "include/uapi/linux/ion.h missing"}
    headers = [ion, uapi / "linux/msm_ion.h", uapi / "linux/msm_ion_ids.h"]
    macros = set()
    for h in headers:
        if h.is_file():
            for line in h.read_text(errors="ignore").splitlines():
                m = macro_re.match(line)
                if m:
                    macros.add(m.group(1))
    arch_inc = root / ("arch/arm/include/uapi" if arch == "arm32" else "arch/arm64/include/uapi")
    lines = ["#include <linux/types.h>", "typedef __SIZE_TYPE__ size_t;",
             "#include <linux/ioctl.h>", "#include <linux/ion.h>"]
    if (uapi / "linux/msm_ion.h").is_file():
        lines.append("#include <linux/msm_ion.h>")
    lines += ["struct rec { unsigned long long kind, value; char name[96]; };",
              'const struct rec records[] __attribute__((used,section(".abi"),aligned(8))) = {']
    for name in sorted(macros):
        lines += [f"#ifdef {name}", f'{{1ULL,(unsigned long long)({name}),"{name}"}},', "#endif"]
    for name in types:
        lines += [f"#ifdef __has_include", "#if __has_include(<linux/ion.h>)", "#endif", "#endif",
                  f"#ifdef ION_IOC_ALLOC", f'{{2ULL,(unsigned long long)sizeof(struct {name}),"SIZE {name}"}},',
                  f'{{3ULL,(unsigned long long)__builtin_offsetof(struct {name}, len),"OFF {name}.len"}},',
                  "#endif"]
    lines += ["};"]
    with tempfile.TemporaryDirectory(prefix="ion-abi-") as td:
        src, obj, sec = Path(td)/"p.c", Path(td)/"p.o", Path(td)/"abi.bin"
        src.write_text("\n".join(lines))
        target = "armv7a-linux-gnueabi" if arch == "arm32" else "aarch64-linux-gnu"
        cmd = ["clang", f"--target={target}", "-std=gnu11", "-ffreestanding",
               "-fno-pic", "-fno-pie", "-c"]
        for inc in (arch_inc, uapi, root/"include"):
            if inc.is_dir():
                cmd += ["-I", str(inc)]
        cmd += [str(src), "-o", str(obj)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            return {"available": False, "reason": "cross-compile failed",
                    "stderr": r.stderr[-5000:], "macro_count": len(macros)}
        r = subprocess.run(["llvm-objcopy", "--dump-section", f".abi={sec}", str(obj)],
                           capture_output=True, text=True)
        if r.returncode:
            r = subprocess.run(["objcopy", "--dump-section", f".abi={sec}", str(obj)],
                               capture_output=True, text=True)
        if r.returncode:
            return {"available": False, "reason": "objcopy failed", "stderr": r.stderr[-3000:]}
        data = sec.read_bytes()
    if len(data) % 112:
        return {"available": False, "reason": "unexpected record size", "bytes": len(data)}
    values = {}
    for off in range(0, len(data), 112):
        kind, value, raw = struct.unpack_from("<QQ96s", data, off)
        name = raw.split(b"\0", 1)[0].decode("ascii", "replace")
        values[name] = value
    return {"available": True, "target": target, "values": values,
            "macro_count": len(macros)}

results = {arch: {name: probe(root, arch) for name, root in roots.items()}
           for arch in ("arm32", "arm64")}
comparisons = []
for arch, group in results.items():
    for left, right in (("rom_4_9", "beryllium_5_4"),
                        ("rom_4_9", "target_5_10_3")):
        x, y = group[left], group[right]
        if not x.get("available") or not y.get("available"):
            comparisons.append({"arch": arch, "left": left, "right": right,
                                "available": False,
                                "left_reason": x.get("reason"), "right_reason": y.get("reason")})
            continue
        common = sorted(set(x["values"]) & set(y["values"]))
        comparisons.append({"arch": arch, "left": left, "right": right,
                            "available": True, "common_count": len(common),
                            "changed": {k: [x["values"][k], y["values"][k]]
                                        for k in common if x["values"][k] != y["values"][k]},
                            "left_only": sorted(set(x["values"])-set(y["values"])),
                            "right_only": sorted(set(y["values"])-set(x["values"]))})
report = {"probes": results, "comparisons": comparisons,
          "limitations": ["Cross-compiled ARM32/ARM64 UAPI layout probe; not runtime ioctl validation.",
                          "The probe records legacy ION ioctl constants and selected structure sizes.",
                          "Vendor custom call sites, nested pointer semantics, allocator behavior and cache maintenance still require review.",
                          "Missing target msm_ion.h is reported; no compatibility header or kernel source is modified."]}
out = Path(a.report)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2)+"\n")
md = ["# Legacy ION compiled UAPI layout audit", ""]
for arch, group in results.items():
    md += [f"## {arch}", ""]
    for name, item in group.items():
        md += [f"- {name}: {'PASS' if item.get('available') else 'UNAVAILABLE'} ({item.get('reason','compiled')})"]
for item in comparisons:
    md += ["", f"## {item['arch']}: {item['left']} → {item['right']}", ""]
    if item["available"]:
        md += [f"- Common recorded values: {item['common_count']}",
               f"- Changed values: {len(item['changed'])}",
               f"- ROM-only / other-only: {len(item['left_only'])} / {len(item['right_only'])}"]
    else:
        md += [f"- Probe unavailable: {item.get('left_reason')} / {item.get('right_reason')}"]
md += ["", "## Limitations", ""] + ["- "+x for x in report["limitations"]]
out.with_suffix(".md").write_text("\n".join(md)+"\n")
print(json.dumps({"probe_status": {arch: {n: v.get("available") for n,v in g.items()}
                                  for arch,g in results.items()},
                  "comparisons": comparisons}, indent=2))
