#!/usr/bin/env python3
"""Compile freestanding 64-bit KGSL UAPI probes and compare ioctl/layout values."""
import argparse
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--rom", required=True)
parser.add_argument("--beryllium", required=True)
parser.add_argument("--same-major", required=True)
parser.add_argument("--report", required=True)
args = parser.parse_args()

roots = {
    "rom_4_9": Path(args.rom),
    "beryllium_5_4": Path(args.beryllium),
    "same_major_5_10": Path(args.same_major),
}

def read(path):
    return path.read_text(errors="ignore") if path.is_file() else ""

def ioctl_macros(text):
    lines = text.splitlines()
    result = {}
    i = 0
    while i < len(lines):
        if not re.match(r"^\s*#\s*define\s+IOCTL_KGSL_", lines[i]):
            i += 1
            continue
        parts = [lines[i].strip()]
        while parts[-1].endswith("\\") and i + 1 < len(lines):
            i += 1
            parts.append(lines[i].strip())
        m = re.match(r"^\s*#\s*define\s+(IOCTL_KGSL_[A-Za-z0-9_]+)", parts[0])
        if m:
            body = " ".join(x.rstrip("\\").strip() for x in parts)
            result[m.group(1)] = sorted(set(re.findall(r"struct\s+(kgsl_[A-Za-z0-9_]+)", body)))
        i += 1
    return result

def probe(root):
    header_dir = root / "include/uapi/linux"
    header = header_dir / "msm_kgsl.h"
    if not header.is_file():
        return {"available": False, "reason": "msm_kgsl.h is absent"}
    macros = ioctl_macros(read(header))
    types = sorted(set(t for values in macros.values() for t in values))
    c_lines = [
        "#include <linux/types.h>",
        "typedef __SIZE_TYPE__ size_t;",
        "typedef __u64 uint64_t;",
        "#include <linux/ioctl.h>",
        '#include "msm_kgsl.h"',
        "struct abi_record { unsigned long long kind; unsigned long long value; char name[96]; };",
        'const struct abi_record abi_records[] __attribute__((used, section(".abi"), aligned(8))) = {',
    ]
    for name in sorted(macros):
        c_lines.append(f"#ifdef {name}")
        c_lines.append(f'    {{ 1ULL, (unsigned long long)({name}), "{name}" }},')
        for typ in macros[name]:
            c_lines.append(f'    {{ 2ULL, (unsigned long long)sizeof(struct {typ}), "STRUCT {typ}" }},')
        c_lines.append("#endif")
    c_lines += ["};", ""]
    with tempfile.TemporaryDirectory(prefix="kgsl-uapi-layout-") as td:
        src = Path(td) / "probe.c"
        obj = Path(td) / "probe.o"
        section = Path(td) / "abi.bin"
        src.write_text("\n".join(c_lines))
        includes = [
            root / "arch/arm64/include/uapi",
            root / "include/uapi",
            root / "include",
            header_dir,
        ]
        cmd = ["cc", "-std=gnu11", "-ffreestanding", "-fno-pic", "-fno-pie",
               "-D__user=", "-D__force=", "-D__iomem=", "-c"]
        for inc in includes:
            if inc.is_dir():
                cmd += ["-I", str(inc)]
        cmd += [str(src), "-o", str(obj)]
        build = subprocess.run(cmd, capture_output=True, text=True)
        if build.returncode:
            return {"available": False, "reason": "compile failed",
                    "stderr": build.stderr[-6000:], "ioctl_macro_count": len(macros)}
        dump = subprocess.run(["objcopy", "--dump-section", f".abi={section}", str(obj)],
                              capture_output=True, text=True)
        if dump.returncode:
            return {"available": False, "reason": "objcopy failed", "stderr": dump.stderr[-4000:]}
        data = section.read_bytes()
    record_size = 112
    if len(data) % record_size:
        return {"available": False, "reason": "unexpected ABI record section size",
                "section_bytes": len(data)}
    ioctls, sizes = {}, {}
    for offset in range(0, len(data), record_size):
        kind, value, raw_name = struct.unpack_from("<QQ96s", data, offset)
        name = raw_name.split(b"\0", 1)[0].decode("ascii", "replace")
        if kind == 1:
            ioctls[name] = value
        elif kind == 2:
            sizes[name.removeprefix("STRUCT ")] = value
    return {
        "available": True,
        "compiler": "host 64-bit cc with ARM64 kernel UAPI headers",
        "ioctl_macro_count": len(macros),
        "ioctl_values": ioctls,
        "struct_sizes": sizes,
        "struct_types_probed": types,
    }

probes = {label: probe(root) for label, root in roots.items()}

def compare(left, right):
    a, b = probes[left], probes[right]
    if not a.get("available") or not b.get("available"):
        return {"left": left, "right": right, "available": False,
                "left_reason": a.get("reason"), "right_reason": b.get("reason")}
    ai, bi = a["ioctl_values"], b["ioctl_values"]
    ass, bss = a["struct_sizes"], b["struct_sizes"]
    common_i = sorted(set(ai) & set(bi))
    common_s = sorted(set(ass) & set(bss))
    return {
        "left": left, "right": right, "available": True,
        "common_ioctl_count": len(common_i),
        "changed_ioctl_values": {n: {"left": ai[n], "right": bi[n]}
                                 for n in common_i if ai[n] != bi[n]},
        "ioctls_added": sorted(set(bi) - set(ai)),
        "ioctls_removed": sorted(set(ai) - set(bi)),
        "common_ioctl_values_unchanged": sum(ai[n] == bi[n] for n in common_i),
        "common_struct_count": len(common_s),
        "changed_struct_sizes": {n: {"left": ass[n], "right": bss[n]}
                                 for n in common_s if ass[n] != bss[n]},
        "structs_added": sorted(set(bss) - set(ass)),
        "structs_removed": sorted(set(ass) - set(bss)),
    }

pairs = [compare("rom_4_9", "beryllium_5_4"),
         compare("rom_4_9", "same_major_5_10"),
         compare("beryllium_5_4", "same_major_5_10")]
result = {
    "probes": probes,
    "comparisons": pairs,
    "limitations": [
        "The probe uses host 64-bit C ABI with ARM64 UAPI headers; it is not an ARM32 compat proof.",
        "It measures sizeof for structures referenced by KGSL ioctl macros and actual compiled ioctl numeric values.",
        "Field offsets, nested pointer semantics and runtime ioctl handling still require source review and 32-bit compat testing.",
        "No headers are copied and no kernel source is modified by this audit.",
    ],
}
out = Path(args.report)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2) + "\n")
lines = ["# KGSL UAPI compiled layout audit", "",
         "Freestanding probes compile each pinned KGSL UAPI header with host 64-bit cc and ARM64 UAPI include paths.", ""]
for label, data in probes.items():
    lines += [f"## {label}", "", f"- Probe available: {data.get('available')}",
              f"- Reason: {data.get('reason', 'n/a')}",
              f"- KGSL ioctl macros parsed: {data.get('ioctl_macro_count', 0)}",
              f"- Ioctl values emitted: {len(data.get('ioctl_values', {}))}",
              f"- Referenced struct sizes emitted: {len(data.get('struct_sizes', {}))}", ""]
for item in pairs:
    lines += ["", f"## {item['left']} → {item['right']}", "",
              f"- Comparison available: {item['available']}"]
    if item["available"]:
        lines += [
            f"- Common ioctl values: {item['common_ioctl_count']}",
            f"- Common ioctl values unchanged: {item['common_ioctl_values_unchanged']}",
            f"- Changed ioctl numeric values: {len(item['changed_ioctl_values'])}",
            f"- Added / removed ioctls: {len(item['ioctls_added'])} / {len(item['ioctls_removed'])}",
            f"- Common referenced structs: {item['common_struct_count']}",
            f"- Changed struct sizes: {len(item['changed_struct_sizes'])}",
        ]
        lines += ["", "### Changed ioctl numbers", ""]
        lines += ["- " + n for n in item["changed_ioctl_values"]] or ["- None"]
        lines += ["", "### Changed struct sizes", ""]
        lines += ["- " + n for n in item["changed_struct_sizes"]] or ["- None"]
lines += ["", "## Limitations", ""] + ["- " + x for x in result["limitations"]]
out.with_suffix(".md").write_text("\n".join(lines) + "\n")
print(json.dumps({"probes": {k: {x: v for x, v in d.items()
                               if x not in ("ioctl_values", "struct_sizes", "struct_types_probed")}
                            for k, d in probes.items()},
                  "comparisons": pairs}, indent=2))
