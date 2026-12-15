#!/usr/bin/env python3
"""Compare ARM64 kernel KGSL 32-bit compat ioctl dispatch between ROM 4.9 and donor 5.4."""
import argparse
import json
import re
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--rom", required=True)
parser.add_argument("--donor", required=True)
parser.add_argument("--target-defconfig", required=True)
parser.add_argument("--report", required=True)
args = parser.parse_args()

def read(path):
    p = Path(path)
    return p.read_text(errors="ignore") if p.is_file() else ""

def table(path, name):
    source = read(path)
    match = re.search(
        r"static\\s+(?:const\\s+)?struct\\s+kgsl_ioctl\\s+" + re.escape(name)
        + r"\\s*\\[\\s*\\]\\s*=\\s*\\{(.*?)\\n\\};",
        source, re.S)
    if not match:
        return {}
    body = match.group(1)
    return {
        ioctl: handler
        for ioctl, handler in re.findall(
            r"KGSL_IOCTL_FUNC\\(\\s*(IOCTL_[A-Za-z0-9_]+)\\s*,\\s*([A-Za-z_][A-Za-z0-9_]*|NULL)\\s*\\)",
            body, re.S)
    }

def adreno_table(path):
    source = read(path)
    match = re.search(
        r"static\\s+(?:const\\s+)?struct\\s+kgsl_ioctl\\s+adreno_compat_ioctl_funcs\\s*\\[\\s*\\]\\s*=\\s*\\{(.*?)\\n\\};",
        source, re.S)
    if not match:
        return {}
    return dict(re.findall(
        r"\\{\\s*(IOCTL_[A-Za-z0-9_]+)\\s*,\\s*([A-Za-z_][A-Za-z0-9_]*)\\s*\\}",
        match.group(1), re.S))

rom = Path(args.rom)
donor = Path(args.donor)
rom_kgsl = table(rom / "drivers/gpu/msm/kgsl_compat.c", "kgsl_compat_ioctl_funcs")
donor_kgsl = table(donor / "drivers/gpu/msm/kgsl_compat.c", "kgsl_compat_ioctl_funcs")
rom_adreno = adreno_table(rom / "drivers/gpu/msm/adreno_compat.c")
donor_adreno = adreno_table(donor / "drivers/gpu/msm/adreno_compat.c")

def differences(a, b):
    common = sorted(set(a) & set(b))
    return {
        "rom_count": len(a),
        "donor_count": len(b),
        "common_count": len(common),
        "same_handler": sorted(k for k in common if a[k] == b[k]),
        "handler_changed": {k: {"rom": a[k], "donor": b[k]} for k in common if a[k] != b[k]},
        "rom_only": sorted(set(a) - set(b)),
        "donor_only": sorted(set(b) - set(a)),
        "donor_null_handlers": sorted(k for k, v in b.items() if v == "NULL"),
        "rom_handlers_missing_or_null_in_donor": sorted(
            k for k, v in a.items() if v != "NULL" and (k not in b or b[k] == "NULL")),
    }

defconfig = read(args.target_defconfig)
result = {
    "target_config_compat": bool(re.search(r"^CONFIG_COMPAT=y$", defconfig, re.M)),
    "kgsl_compat": differences(rom_kgsl, donor_kgsl),
    "adreno_compat": differences(rom_adreno, donor_adreno),
    "notes": [
        "A 64-bit KGSL UAPI size match does not validate 32-bit compat pointer translation.",
        "ROM handlers missing or NULL in donor require individual ABI/handler review; do not silently map to native handlers.",
        "The report compares dispatch tables only; it does not execute ioctl calls or prove vendor-app behavior.",
    ],
}
out = Path(args.report)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2) + "\\n")
lines = [
    "# KGSL 32-bit compat ioctl dispatch comparison", "",
    f"- Target CONFIG_COMPAT: {result['target_config_compat']}", "",
]
for name in ("kgsl_compat", "adreno_compat"):
    item = result[name]
    lines += [f"## {name}", "",
              f"- ROM handlers: {item['rom_count']}",
              f"- Donor handlers: {item['donor_count']}",
              f"- Common ioctl IDs: {item['common_count']}",
              f"- Same handler names: {len(item['same_handler'])}",
              f"- Handler changes: {item['handler_changed']}",
              f"- ROM handlers missing or NULL in donor: {item['rom_handlers_missing_or_null_in_donor']}",
              f"- Donor NULL handlers: {item['donor_null_handlers']}", ""]
lines += ["## Notes", ""] + ["- " + x for x in result["notes"]]
out.with_suffix(".md").write_text("\\n".join(lines) + "\\n")
print(json.dumps(result, indent=2))
