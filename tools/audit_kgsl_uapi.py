#!/usr/bin/env python3
"""Compare KGSL/ION userspace UAPI declarations across pinned Beryllium kernels."""
import argparse
import json
import posixpath
import re
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--rom", required=True, help="Linux 4.9 Beryllium ROM reference")
parser.add_argument("--beryllium", required=True, help="Linux 5.4 Beryllium donor")
parser.add_argument("--same-major", required=True, help="Linux 5.10 comparison donor")
parser.add_argument("--target", required=True, help="Pinned Linux 5.10.3 target")
parser.add_argument("--report", required=True)
args = parser.parse_args()

roots = {
    "rom_4_9": Path(args.rom),
    "beryllium_5_4": Path(args.beryllium),
    "same_major_5_10": Path(args.same_major),
    "target_5_10_3": Path(args.target),
}
headers = ("include/uapi/linux/msm_kgsl.h",
           "include/uapi/linux/msm_ion.h",
           "include/uapi/linux/msm_ion_ids.h",
           "include/uapi/linux/ion.h")

def read_git_path(root, rel):
    entry = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "HEAD", "--", rel],
        capture_output=True, text=True, check=False,
    )
    if entry.returncode or not entry.stdout.strip():
        return None
    mode = entry.stdout.split(None, 1)[0]
    blob = subprocess.run(
        ["git", "-C", str(root), "show", f"HEAD:{rel}"],
        capture_output=True, text=True, check=False,
    )
    if blob.returncode:
        return None
    if mode == "120000":
        target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), blob.stdout.strip()))
        if target.startswith("../") or target == "..":
            return None
        return read_git_path(root, target)
    return blob.stdout

def read_header(root, rel):
    # Use the Git object database so sparse-checkout symlinks are followed
    # even when their target lies outside the selected working-tree cone.
    return read_git_path(root, rel)

def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"//[^\n]*", " ", text)

def macros(text):
    if text is None:
        return {}
    lines = text.splitlines()
    found = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not re.match(r"^\s*#\s*define\s+", line):
            i += 1
            continue
        parts = [line.strip()]
        while parts[-1].endswith("\\") and i + 1 < len(lines):
            i += 1
            parts.append(lines[i].strip())
        joined = " ".join(x.rstrip("\\").strip() for x in parts)
        m = re.match(r"^\s*#\s*define\s+([A-Za-z0-9_]+)(\([^)]*\))?\s*(.*)$", joined)
        if m:
            name = m.group(1)
            if name.startswith(("IOCTL_KGSL_", "KGSL_", "ION_", "MSM_ION_")):
                found[name] = (m.group(2) or "") + " " + re.sub(r"\s+", " ", m.group(3)).strip()
        i += 1
    return found

def declarations(text):
    if text is None:
        return {}
    clean = strip_comments(text)
    result = {}
    pat = re.compile(r"\b(struct|enum)\s+([A-Za-z0-9_]+)\s*\{")
    for m in pat.finditer(clean):
        kind, name = m.group(1), m.group(2)
        if not (name.startswith("kgsl_") or name.startswith("msm_ion")):
            continue
        start = m.end() - 1
        depth = 0
        end = None
        for pos in range(start, len(clean)):
            if clean[pos] == "{":
                depth += 1
            elif clean[pos] == "}":
                depth -= 1
                if depth == 0:
                    semi = clean.find(";", pos)
                    end = semi + 1 if semi >= 0 else pos + 1
                    break
        if end is not None:
            body = re.sub(r"\s+", " ", clean[m.start():end]).strip()
            result[kind + " " + name] = body
    return result

inventory = {}
for label, root in roots.items():
    inventory[label] = {}
    for rel in headers:
        text = read_header(root, rel)
        inventory[label][rel] = {
            "present": text is not None,
            "bytes": len(text.encode()) if text is not None else 0,
            "macros": macros(text),
            "declarations": declarations(text),
        }

def compare(left, right, rel):
    a = inventory[left][rel]
    b = inventory[right][rel]
    am, bm = a["macros"], b["macros"]
    ad, bd = a["declarations"], b["declarations"]
    common_macros = sorted(set(am) & set(bm))
    common_decls = sorted(set(ad) & set(bd))
    return {
        "left": left, "right": right, "header": rel,
        "left_present": a["present"], "right_present": b["present"],
        "left_bytes": a["bytes"], "right_bytes": b["bytes"],
        "added_macros": sorted(set(bm) - set(am)),
        "removed_macros": sorted(set(am) - set(bm)),
        "changed_macros": {n: {"left": am[n], "right": bm[n]}
                           for n in common_macros if am[n] != bm[n]},
        "added_declarations": sorted(set(bd) - set(ad)),
        "removed_declarations": sorted(set(ad) - set(bd)),
        "changed_declarations": sorted(n for n in common_decls if ad[n] != bd[n]),
        "common_ioctl_count": sum(n.startswith("IOCTL_KGSL_") for n in common_macros),
        "changed_ioctl_count": sum(n.startswith("IOCTL_KGSL_") and am[n] != bm[n]
                                   for n in common_macros),
    }

pairs = (("rom_4_9", "beryllium_5_4"),
         ("rom_4_9", "same_major_5_10"),
         ("beryllium_5_4", "same_major_5_10"),
         ("rom_4_9", "target_5_10_3"))
comparisons = [compare(left, right, rel)
               for left, right in pairs for rel in headers]
result = {
    "source_roots": {k: str(v) for k, v in roots.items()},
    "header_presence": {
        label: {rel: data["present"] for rel, data in files.items()}
        for label, files in inventory.items()
    },
    "comparisons": comparisons,
    "limitations": [
        "This is a source-level declaration comparison, not a compiled ABI/layout proof.",
        "Struct declaration text changes require manual review; identical text does not prove matching compiler packing or 32-bit compat behavior.",
        "The target's lack of msm_kgsl.h means KGSL UAPI must be added from a reviewed vendor-compatible source before KGSL userspace can work.",
        "ION UAPI differences must be reconciled with Build #26 CONFIG_ION and the ROM's actual allocator userspace; do not replace headers by filename alone.",
    ],
}
out = Path(args.report)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2) + "\n")

lines = ["# KGSL / ION UAPI compatibility audit", "",
         "Compared pinned Linux 4.9.337 ROM, Linux 5.4.302 Beryllium donor, Linux 5.10.251 comparison donor and pinned Linux 5.10.3 target.", "",
         "## Header presence", ""]
for label, files in result["header_presence"].items():
    lines += [f"### {label}", ""]
    lines += [f"- {rel}: {'present' if present else 'MISSING'}"
              for rel, present in files.items()]
for item in comparisons:
    lines += ["", f"## {item['left']} → {item['right']}: {item['header']}", "",
              f"- Present: {item['left_present']} → {item['right_present']}",
              f"- Bytes: {item['left_bytes']} → {item['right_bytes']}",
              f"- Common KGSL ioctls: {item['common_ioctl_count']}",
              f"- Changed common KGSL ioctl definitions: {item['changed_ioctl_count']}",
              f"- Added macros: {len(item['added_macros'])}",
              f"- Removed macros: {len(item['removed_macros'])}",
              f"- Changed macros: {len(item['changed_macros'])}",
              f"- Added struct/enum declarations: {len(item['added_declarations'])}",
              f"- Removed struct/enum declarations: {len(item['removed_declarations'])}",
              f"- Changed common struct/enum declarations: {len(item['changed_declarations'])}", ""]
    lines += ["### Changed ioctl definitions", ""]
    changed_ioctls = [n for n in item["changed_macros"] if n.startswith("IOCTL_KGSL_")]
    lines += ["- " + n for n in changed_ioctls] or ["- None"]
    lines += ["", "### Other changed declarations", ""]
    lines += ["- " + n for n in item["changed_declarations"][:120]] or ["- None"]
    lines += ["", "### Added / removed declarations", ""]
    lines += ["- Added: " + ", ".join(item["added_declarations"][:100]),
              "- Removed: " + ", ".join(item["removed_declarations"][:100])]
lines += ["", "## Limitations", ""] + ["- " + x for x in result["limitations"]]
out.with_suffix(".md").write_text("\n".join(lines) + "\n")
print(json.dumps({"header_presence": result["header_presence"],
                  "comparisons": [{k: v for k, v in x.items()
                                   if k not in ("changed_macros", "changed_declarations")}
                                  for x in comparisons]}, indent=2))
