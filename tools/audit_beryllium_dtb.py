#!/usr/bin/env python3
"""Read-only flattened device tree audit for SynThink Beryllium build outputs."""
import argparse
import json
import struct
import sys
from pathlib import Path

FDT_MAGIC = 0xD00DFEED
FDT_BEGIN_NODE, FDT_END_NODE, FDT_PROP, FDT_NOP, FDT_END = 1, 2, 3, 4, 9


def parse_fdt(blob: bytes):
    if len(blob) < 40:
        raise ValueError("file is too short for an FDT header")
    fields = struct.unpack_from(">10I", blob, 0)
    magic, total, off_struct, off_strings, _, version, _, _, strings_size, struct_size = fields
    if magic != FDT_MAGIC:
        raise ValueError(f"bad FDT magic: 0x{magic:08x}")
    if total > len(blob) or total < 40:
        raise ValueError("invalid FDT totalsize")
    if off_struct + struct_size > total or off_strings + strings_size > total:
        raise ValueError("FDT structure/string block exceeds totalsize")
    struct_block = blob[off_struct:off_struct + struct_size]
    strings = blob[off_strings:off_strings + strings_size]
    nodes, stack, pos = {}, [], 0
    while pos + 4 <= len(struct_block):
        token = struct.unpack_from(">I", struct_block, pos)[0]
        pos += 4
        if token == FDT_BEGIN_NODE:
            end = struct_block.find(b"\\0", pos)
            if end < 0:
                raise ValueError("unterminated node name")
            name = struct_block[pos:end].decode("utf-8", "replace")
            pos = (end + 4) & ~3
            stack.append(name)
            path = "/" + "/".join(part for part in stack if part)
            nodes.setdefault(path, {})
        elif token == FDT_END_NODE:
            if not stack:
                raise ValueError("unbalanced FDT_END_NODE")
            stack.pop()
        elif token == FDT_PROP:
            if pos + 8 > len(struct_block):
                raise ValueError("truncated FDT_PROP")
            length, nameoff = struct.unpack_from(">II", struct_block, pos)
            pos += 8
            if pos + length > len(struct_block) or nameoff >= len(strings):
                raise ValueError("property exceeds FDT block")
            end = strings.find(b"\\0", nameoff)
            if end < 0:
                raise ValueError("unterminated property name")
            key = strings[nameoff:end].decode("utf-8", "replace")
            raw = struct_block[pos:pos + length]
            pos = (pos + length + 3) & ~3
            path = "/" + "/".join(part for part in stack if part)
            nodes.setdefault(path, {})[key] = raw
        elif token == FDT_NOP:
            continue
        elif token == FDT_END:
            break
        else:
            raise ValueError(f"unknown FDT token {token} at offset {pos - 4}")
    return {"totalsize": total, "version": version, "nodes": nodes}


def strings(raw):
    if raw is None:
        return []
    return [item.decode("utf-8", "replace") for item in raw.split(b"\\0") if item]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dtb", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        parsed = parse_fdt(args.dtb.read_bytes())
    except (OSError, ValueError) as exc:
        print(f"FATAL: {exc}", file=sys.stderr)
        return 2

    nodes = parsed["nodes"]
    root = strings(nodes.get("/", {}).get("compatible"))
    gpu_nodes = {path: strings(value.get("compatible")) for path, value in nodes.items()
                 if path.rsplit("/", 1)[-1].startswith("gpu@")}
    nvt_nodes = {path: strings(value.get("compatible")) for path, value in nodes.items()
                 if "novatek@" in path.lower() or
                 ("touchscreen" in path.lower() and "novatek" in strings(value.get("compatible")))}
    fts_nodes = {path: strings(value.get("compatible")) for path, value in nodes.items()
                 if any("focaltech" in item or "edt,edt-ft" in item for item in strings(value.get("compatible")))}
    panel_nodes = {path: strings(value.get("compatible")) for path, value in nodes.items()
                   if path.rsplit("/", 1)[-1].startswith("panel@")}
    reserved_nodes = [path for path in nodes if path.startswith("/reserved-memory/")]
    report = {
        "dtb": str(args.dtb), "totalsize": parsed["totalsize"], "fdt_version": parsed["version"],
        "root_compatible": root, "gpu_nodes": gpu_nodes, "nvt_nodes": nvt_nodes,
        "fts_nodes": fts_nodes, "panel_nodes": panel_nodes,
        "reserved_memory_node_count": len(reserved_nodes), "checks": {}, "warnings": []
    }
    checks = report["checks"]
    checks["beryllium_root"] = "xiaomi,beryllium" in root
    checks["sdm845_root"] = "qcom,sdm845" in root
    checks["adreno_630_gpu_node"] = any(
        any("adreno-630" in item for item in compatible) for compatible in gpu_nodes.values())
    checks["reserved_memory_present"] = bool(reserved_nodes)
    checks["novatek_node_present"] = bool(nvt_nodes)
    checks["dsi_panel_node_present"] = bool(panel_nodes)
    if nvt_nodes and not any("novatek,NVT-ts" in compatible for compatible in nvt_nodes.values()):
        report["warnings"].append(
            "No novatek,NVT-ts compatible: compare generated NVT node with the exact installed ROM FDT before choosing the driver binding.")
    if not fts_nodes:
        report["warnings"].append(
            "No FTS-compatible node found in this DTB; do not assume FT8719/FT5452 is enabled on this panel variant.")
    failed = [name for name, passed in checks.items() if not passed]
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"DTB: {args.dtb} ({parsed['totalsize']} bytes, FDT v{parsed['version']})")
        for name, passed in checks.items():
            print(f"{'PASS' if passed else 'FAIL'} {name}")
        for group in ("gpu_nodes", "nvt_nodes", "fts_nodes", "panel_nodes"):
            for path, compatible in report[group].items():
                print(f"{group} {path}: {', '.join(compatible)}")
        print(f"Reserved-memory nodes: {len(reserved_nodes)}")
        for warning in report["warnings"]:
            print(f"WARN {warning}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
