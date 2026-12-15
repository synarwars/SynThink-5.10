#!/usr/bin/env python3
"""Compare Android boot.img and boot-4.9-gua.img, including ramdisk and appended DTBs."""
from __future__ import annotations

import gzip
import hashlib
import json
import pathlib
import re
import struct
import sys
import zlib

IMAGES = pathlib.Path(sys.argv[1])
OUTPUT = pathlib.Path(sys.argv[2])


def align(value: int, boundary: int) -> int:
    return (value + boundary - 1) // boundary * boundary


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decode_fdt_value(value: bytes, key: str = ""):
    numeric_keys = {
        "qcom,board-id", "qcom,msm-id", "reg", "interrupts",
        "interrupt-parent", "novatek,reset-gpio", "novatek,irq-gpio",
        "focaltech,reset-gpio", "focaltech,irq-gpio",
        "focaltech,max-touch-number", "focaltech,display-coords",
        "qcom,mdss-dsi-reset-sequence", "csiphy-sd-index", "cci-master",
        "qcom,platform-reset-gpio", "gpio-reset",
    }
    if key in numeric_keys or key.endswith("-supply"):
        if len(value) % 4 == 0:
            return list(struct.unpack(">" + "I" * (len(value) // 4), value))
        return value.hex()
    if value.endswith(b"\0") and all(byte == 0 or 32 <= byte < 127 for byte in value):
        return [item.decode("ascii", errors="replace") for item in value.rstrip(b"\0").split(b"\0")]
    if len(value) % 4 == 0:
        return list(struct.unpack(">" + "I" * (len(value) // 4), value))
    return value.hex()


def parse_fdt_root(blob: bytes):
    """Read root properties using FDT depth, matching the main ROM auditor."""
    if len(blob) < 40 or blob[:4] != bytes((0xD0, 0x0D, 0xFE, 0xED)):
        return {}
    total, off_struct, off_strings, _off_rsv, version, _last_comp, _boot_cpu, size_strings, size_struct = struct.unpack_from(">9I", blob, 4)
    if total > len(blob) or off_struct + size_struct > total or off_strings + size_strings > total:
        return {}
    structure = blob[off_struct:off_struct + size_struct]
    strings = blob[off_strings:off_strings + size_strings]
    pos = 0
    depth = -1
    root = {}
    while pos + 4 <= len(structure):
        token = struct.unpack_from(">I", structure, pos)[0]
        pos += 4
        if token == 1:
            end = structure.find(bytes((0,)), pos)
            if end < 0:
                break
            pos = align(end + 1, 4)
            depth += 1
        elif token == 2:
            depth -= 1
        elif token == 3:
            if pos + 8 > len(structure):
                break
            length, name_offset = struct.unpack_from(">II", structure, pos)
            pos += 8
            value = structure[pos:pos + length]
            pos = align(pos + length, 4)
            if depth == 0 and name_offset < len(strings):
                end = strings.find(bytes((0,)), name_offset)
                if end >= 0:
                    key = strings[name_offset:end].decode("ascii", errors="replace")
                    root[key] = value
        elif token == 4:
            continue
        elif token == 9:
            break
        else:
            break
    result = {}
    for key in ("model", "compatible", "qcom,board-id", "qcom,msm-id"):
        value = root.get(key)
        if value is None:
            continue
        if key in ("qcom,board-id", "qcom,msm-id") and len(value) % 4 == 0:
            result[key] = list(struct.unpack(">" + "I" * (len(value) // 4), value))
        elif value.endswith(bytes((0,))) and all(byte == 0 or 32 <= byte < 127 for byte in value):
            result[key] = [item.decode("ascii", errors="replace") for item in value.rstrip(bytes((0,))).split(bytes((0,)))]
        elif len(value) % 4 == 0:
            result[key] = list(struct.unpack(">" + "I" * (len(value) // 4), value))
        else:
            result[key] = value.hex()
    return result


def parse_fdt(blob: bytes):
    if len(blob) < 40 or blob[:4] != bytes((0xD0, 0x0D, 0xFE, 0xED)):
        return {}
    total = struct.unpack_from(">I", blob, 4)[0]
    off_struct, off_strings, _off_rsv, version, _last, _cpu, size_strings, size_struct = struct.unpack_from(">8I", blob, 8)
    if total > len(blob) or version < 16 or version > 20:
        return {}
    if off_struct + size_struct > total or off_strings + size_strings > total:
        return {}
    structure = blob[off_struct:off_struct + size_struct]
    strings = blob[off_strings:off_strings + size_strings]
    pos = 0
    stack = []
    root = {}
    nodes = []
    wanted = {
        "model", "compatible", "qcom,board-id", "qcom,msm-id",
        "status", "reg", "interrupts", "interrupt-parent",
        "vddio-supply", "lab-supply", "ibb-supply", "vdd-supply", "vio-supply",
        "novatek,reset-gpio", "novatek,irq-gpio", "novatek,fw-name",
        "novatek,tp-vendor", "novatek,hw-version", "novatek,vddio-reg-name",
        "novatek,lab-reg-name", "novatek,ibb-reg-name",
        "focaltech,reset-gpio", "focaltech,irq-gpio", "focaltech,max-touch-number",
        "focaltech,display-coords", "focaltech,project-name",
        "pinctrl-names", "gpio-reset", "gpio-req-tbl-label",
        "cam_vio-supply", "cam_vana-supply", "cam_vdig-supply", "cam_clk-supply",
        "csiphy-sd-index", "cci-master",
        "qcom,mdss-dsi-panel-name", "qcom,mdss-dsi-panel-model",
        "qcom,mdss-dsi-panel-type", "qcom,mdss-dsi-reset-sequence",
    }
    while pos + 4 <= len(structure):
        token = struct.unpack_from(">I", structure, pos)[0]
        pos += 4
        if token == 1:
            end = structure.find(b"\0", pos)
            if end < 0:
                break
            name = structure[pos:end].decode("utf-8", errors="replace")
            pos = align(end + 1, 4)
            stack.append({"name": name, "properties": {}})
        elif token == 2:
            if not stack:
                continue
            node = stack.pop()
            path = "/" + "/".join(item["name"] for item in stack + [node] if item["name"])
            if len(stack) == 0:
                root = node["properties"]
            if any(part in path.lower() for part in (
                "novatek@62", "focaltech@38", "mdss_dsi_tianma",
                "cci@", "csiphy@", "csid", "cam-sensor@", "eeprom@",
                "actuator@", "camera-flash", "mdss_mdp@",
            )):
                nodes.append({"path": path, "properties": node["properties"]})
        elif token == 3:
            if pos + 8 > len(structure):
                break
            length, name_offset = struct.unpack_from(">II", structure, pos)
            pos += 8
            value = structure[pos:pos + length]
            pos = align(pos + length, 4)
            if name_offset >= len(strings):
                continue
            end = strings.find(b"\0", name_offset)
            if end < 0:
                continue
            key = strings[name_offset:end].decode("ascii", errors="replace")
            if key not in wanted:
                continue
            decoded = decode_fdt_value(value, key)
            if stack:
                stack[-1]["properties"][key] = decoded
        elif token == 4:
            continue
        elif token == 9:
            break
        else:
            break

    root_props = parse_fdt_root(blob)
    return {"root": root_props, "device_nodes": nodes}


def parse_newc(data: bytes):
    pos = 0
    entries = {}
    while pos + 110 <= len(data) and data[pos:pos + 6] in (b"070701", b"070702"):
        header = data[pos:pos + 110]
        fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        file_size, name_size = fields[6], fields[11]
        name_start = pos + 110
        name_end = name_start + name_size
        if name_size < 1 or name_end > len(data):
            break
        name = data[name_start:name_end - 1].decode("utf-8", errors="replace")
        data_start = align(name_end, 4)
        data_end = data_start + file_size
        if data_end > len(data):
            break
        if name == "TRAILER!!!":
            break
        entries[name] = data[data_start:data_end]
        pos = align(data_end, 4)
    return entries


def extract_embedded_config(kernel_raw: bytes, image_name: str):
    """Extract the compressed IKCONFIG payload embedded in a Linux kernel image."""
    start = kernel_raw.find(b"IKCFG_ST")
    if start < 0:
        return None
    start += len(b"IKCFG_ST")
    end = kernel_raw.find(b"IKCFG_ED", start)
    if end < 0:
        return {"error": "IKCFG_ED marker not found"}
    try:
        config = gzip.decompress(kernel_raw[start:end])
    except (OSError, EOFError) as exc:
        return {"error": f"embedded config decompression failed: {exc}"}
    path = IMAGES / f"{image_name}.config"
    path.write_bytes(config)
    return {
        "file": path.name,
        "size": len(config),
        "sha256": hashlib.sha256(config).hexdigest(),
        "header": next((line for line in config.decode("utf-8", errors="replace").splitlines()
                        if line.startswith("# Linux/arm64 ")), None),
    }


def audit_boot(path: pathlib.Path):
    data = path.read_bytes()
    if len(data) < 4096 or data[:8] != b"ANDROID!":
        return {"name": path.name, "error": "invalid Android boot image magic"}
    kernel_size = struct.unpack_from("<I", data, 8)[0]
    ramdisk_size = struct.unpack_from("<I", data, 16)[0]
    second_size = struct.unpack_from("<I", data, 24)[0]
    page_size = struct.unpack_from("<I", data, 36)[0]
    header_version = struct.unpack_from("<I", data, 40)[0]
    if page_size < 512 or page_size > 65536 or page_size & (page_size - 1):
        return {"name": path.name, "error": f"invalid page size {page_size}"}
    kernel_offset = page_size
    ramdisk_offset = kernel_offset + align(kernel_size, page_size)
    if ramdisk_offset + ramdisk_size > len(data):
        return {"name": path.name, "error": "ramdisk exceeds image"}
    kernel_blob = data[kernel_offset:kernel_offset + kernel_size]
    ramdisk_blob = data[ramdisk_offset:ramdisk_offset + ramdisk_size]
    info = {
        "name": path.name,
        "size": len(data),
        "sha256": sha256(data),
        "header_version": header_version,
        "page_size": page_size,
        "kernel_size": kernel_size,
        "ramdisk_size": ramdisk_size,
        "second_size": second_size,
        "cmdline": data[64:576].split(b"\0", 1)[0].decode("ascii", errors="replace"),
    }

    kernel_decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    kernel_raw = kernel_decoder.decompress(kernel_blob)
    tail = kernel_decoder.unused_data
    versions = re.findall(rb"Linux version ([^\x00\r\n]{1,240})", kernel_raw)
    version = next((item for item in versions if b"%s" not in item), versions[0] if versions else None)
    info["kernel_compression"] = "gzip"
    info["kernel_uncompressed_size"] = len(kernel_raw)
    info["embedded_config"] = extract_embedded_config(kernel_raw, path.stem)
    info["kernel_version"] = version.decode("ascii", errors="replace") if version else None
    info["appended_dtb_bytes"] = len(tail)

    dtbs = []
    dtb_dir = IMAGES / f"{path.stem}-dtbs"
    dtb_dir.mkdir(parents=True, exist_ok=True)
    pos = 0
    while True:
        pos = tail.find(bytes((0xD0, 0x0D, 0xFE, 0xED)), pos)
        if pos < 0 or pos + 40 > len(tail):
            break
        total = struct.unpack_from(">I", tail, pos + 4)[0]
        if total < 40 or total > len(tail) - pos:
            pos += 4
            continue
        blob = tail[pos:pos + total]
        parsed = parse_fdt(blob)
        if parsed:
            dtb_name = f"appended-dtb-{len(dtbs):02d}.dtb"
            (dtb_dir / dtb_name).write_bytes(blob)
            dtbs.append({
                "index": len(dtbs),
                "file": f"{dtb_dir.name}/{dtb_name}",
                "offset": pos,
                "size": total,
                "sha256": sha256(blob),
                **parsed,
            })
        pos += total
    info["appended_dtbs"] = dtbs
    info["beryllium_dtbs"] = [
        item for item in dtbs
        if "Beryllium" in str(item.get("root", {}).get("model", ""))
    ]

    ramdisk_raw = gzip.decompress(ramdisk_blob)
    entries = parse_newc(ramdisk_raw)
    info["ramdisk_uncompressed_size"] = len(ramdisk_raw)
    info["ramdisk_entry_count"] = len(entries)
    info["ramdisk_fstab"] = {}
    for name, content in entries.items():
        if pathlib.PurePosixPath(name).name == "fstab.qcom":
            info["ramdisk_fstab"]["fstab.qcom"] = content.decode("utf-8", errors="replace")
        elif pathlib.PurePosixPath(name).name == "build.prop":
            props = {}
            for line in content.decode("utf-8", errors="replace").splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    key, value = line.split("=", 1)
                    if key.startswith(("ro.bootimage.", "ro.product.bootimage.")):
                        props[key] = value
            info["build_properties"] = props

    markers = {
        "KernelSU strings": b"KernelSU:" in kernel_raw,
        "Novatek NT36672 firmware names": b"novatek_nt36672_e10" in kernel_raw,
        "FocalTech property strings": b"focaltech,reset-gpio" in kernel_raw,
        "Qualcomm MSM camera symbols": b"msm_camera" in kernel_raw,
        "Qualcomm CAMSS symbols": b"cam_cpas" in kernel_raw,
        "WCN3990 strings": b"wcn3990" in kernel_raw.lower(),
    }
    info["kernel_string_markers"] = markers
    return info


reports = []
for name in ("boot.img", "boot-4.9-gua.img"):
    path = IMAGES / name
    if path.exists():
        reports.append(audit_boot(path))

result = {"images": reports}
if len(reports) == 2:
    result["fstab_matches"] = reports[0].get("ramdisk_fstab") == reports[1].get("ramdisk_fstab")
    result["board_variant_comparison"] = {
        report["name"]: [
            {
                "model": item.get("root", {}).get("model"),
                "board_id": item.get("root", {}).get("qcom,board-id"),
                "msm_id": item.get("root", {}).get("qcom,msm-id"),
                "sha256": item["sha256"],
            }
            for item in report.get("beryllium_dtbs", [])
        ]
        for report in reports
    }
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "images": [
        {
            "name": item.get("name"),
            "kernel_version": item.get("kernel_version"),
            "dtb_count": len(item.get("appended_dtbs", [])),
            "beryllium_dtb_count": len(item.get("beryllium_dtbs", [])),
            "kernel_string_markers": item.get("kernel_string_markers", {}),
        }
        for item in reports
    ],
    "fstab_matches": result.get("fstab_matches"),
}, indent=2))
