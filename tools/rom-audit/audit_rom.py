#!/usr/bin/env python3
"""Audit ArrowOS OTA ZIP, Android boot image, ramdisk fstab and appended DTBs."""
from __future__ import annotations

import gzip
import hashlib
import json
import pathlib
import re
import struct
import sys
import zipfile
import zlib

ROM = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
IMAGES = OUT / "images"
META = OUT / "metadata"
PARTITIONS = OUT / "partitions"
IMAGES.mkdir(exist_ok=True)
META.mkdir(exist_ok=True)
PARTITIONS.mkdir(exist_ok=True)

BOOT_NAMES = {"boot.img", "boot-4.9-gua.img", "vendor_boot.img", "dtbo.img", "vbmeta.img",
              "vbmeta_system.img", "vbmeta_vendor.img"}
PARTITION_NAMES = {"super.img", "system.img", "vendor.img", "product.img",
                   "odm.img", "payload.bin", "payload_properties.txt",
                   "system.new.dat.br", "system.transfer.list",
                   "system_ext.new.dat.br", "system_ext.transfer.list",
                   "vendor.new.dat.br", "vendor.transfer.list"}


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def align(value: int, boundary: int) -> int:
    return (value + boundary - 1) // boundary * boundary


def parse_newc(data: bytes):
    """Yield (path, file bytes) from a gzip-decompressed cpio newc archive."""
    pos = 0
    while pos + 110 <= len(data):
        magic = data[pos:pos + 6]
        if magic not in (b"070701", b"070702"):
            raise ValueError(f"Unsupported ramdisk cpio magic at offset {pos}: {magic!r}")
        fields = [int(data[pos + 6 + i * 8:pos + 14 + i * 8], 16) for i in range(13)]
        file_size = fields[6]
        name_size = fields[11]
        name_start = pos + 110
        name_end = name_start + name_size
        if name_size < 1 or name_end > len(data):
            raise ValueError("Invalid cpio name length")
        name = data[name_start:name_end - 1].decode("utf-8", errors="replace")
        data_start = align(name_end, 4)
        data_end = data_start + file_size
        if data_end > len(data):
            raise ValueError(f"Truncated cpio entry: {name}")
        if name == "TRAILER!!!":
            break
        yield name, data[data_start:data_end]
        pos = align(data_end, 4)


def parse_fstab(path: pathlib.Path):
    entries = []
    if not path.exists():
        return entries
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split()
        if len(fields) >= 5:
            entries.append({
                "source": fields[0],
                "mount_point": fields[1],
                "filesystem": fields[2],
                "mount_options": fields[3],
                "fs_mgr_flags": fields[4],
            })
    return entries


def parse_fdt_root(blob: bytes):
    """Read the root-node model, compatible, board-id and msm-id properties."""
    if len(blob) < 40 or blob[:4] != bytes((0xD0, 0x0D, 0xFE, 0xED)):
        return {}
    total, off_struct, off_strings, off_rsv, version, last_comp, boot_cpu, size_strings, size_struct = struct.unpack_from(">9I", blob, 4)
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
                key = strings[name_offset:end].decode("ascii", errors="replace")
                root[key] = value
        elif token == 4:
            continue
        elif token == 9:
            break
        else:
            break

    result = {}
    for key in ("model", "compatible", "qcom,board-id", "qcom,msm-id", "qcom,mdss-dsi-panel-name"):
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



def parse_fdt_device_nodes(blob: bytes):
    """Summarize Beryllium touchscreen and panel nodes in an appended DTB."""
    if len(blob) < 40 or blob[:4] != bytes((0xD0, 0x0D, 0xFE, 0xED)):
        return []
    total, off_struct, off_strings, off_rsv, version, last_comp, boot_cpu, size_strings, size_struct = struct.unpack_from(">9I", blob, 4)
    if total > len(blob) or off_struct + size_struct > total or off_strings + size_strings > total:
        return []
    structure = blob[off_struct:off_struct + size_struct]
    strings = blob[off_strings:off_strings + size_strings]
    wanted = {
        "compatible", "status", "reg", "interrupts", "interrupts-extended",
        "reset-gpios", "irq-gpio", "vddio-supply", "lab-supply", "ibb-supply",
        "pinctrl-names", "touchscreen-size-x", "touchscreen-size-y", "panel",
        "qcom,mdss-dsi-panel-name", "qcom,mdss-dsi-panel-model",
        "qcom,mdss-dsi-panel-type", "qcom,mdss-dsi-reset-sequence",
        "qcom,panel-supply-entries", "qcom,platform-reset-gpio",
        "qcom,mdss-dsi-bl-pmic-control-type", "qcom,mdss-dsi-panel-width",
        "qcom,mdss-dsi-panel-height",
    }
    stack = []
    nodes = []
    pos = 0

    def decode(value: bytes):
        if value.endswith(bytes((0,))) and all(byte == 0 or 32 <= byte < 127 for byte in value):
            return [item.decode("ascii", errors="replace") for item in value.rstrip(bytes((0,))).split(bytes((0,)))]
        if len(value) % 4 == 0:
            return list(struct.unpack(">" + "I" * (len(value) // 4), value))
        return value.hex()

    while pos + 4 <= len(structure):
        token = struct.unpack_from(">I", structure, pos)[0]
        pos += 4
        if token == 1:
            end = structure.find(bytes((0,)), pos)
            if end < 0:
                break
            name = structure[pos:end].decode("utf-8", errors="replace")
            pos = align(end + 1, 4)
            stack.append({"name": name, "properties": {}})
        elif token == 2:
            if stack:
                node = stack.pop()
                path = "/" + "/".join(item["name"] for item in stack + [node] if item["name"])
                if any(key in path.lower() for key in ("novatek@62", "focaltech@38", "display_panel", "panel@", "mdss_dsi_tianma", "mdss_dsi_ebbg")):
                    nodes.append({"path": path, "properties": node["properties"]})
        elif token == 3:
            if pos + 8 > len(structure):
                break
            length, name_offset = struct.unpack_from(">II", structure, pos)
            pos += 8
            value = structure[pos:pos + length]
            pos = align(pos + length, 4)
            if not stack or name_offset >= len(strings):
                continue
            end = strings.find(bytes((0,)), name_offset)
            if end < 0:
                continue
            key = strings[name_offset:end].decode("ascii", errors="replace")
            if key in wanted:
                stack[-1]["properties"][key] = decode(value)
        elif token == 4:
            continue
        elif token == 9:
            break
        else:
            break
    return nodes


def scan_appended_dtbs(tail: bytes):
    found = []
    pos = 0
    while True:
        pos = tail.find(b"\xd0\x0d\xfe\xed", pos)
        if pos < 0:
            break
        if pos + 40 > len(tail):
            break
        total = struct.unpack_from(">I", tail, pos + 4)[0]
        if total < 40 or total > len(tail) - pos:
            pos += 4
            continue
        blob = tail[pos:pos + total]
        off_struct, off_strings, off_rsvmap, version, last_comp, boot_cpu, size_strings, size_struct = struct.unpack_from(">8I", blob, 8)
        if (version < 16 or version > 20 or off_struct >= total or
                off_strings >= total or off_rsvmap >= total or
                size_strings > total or size_struct > total):
            pos += 4
            continue
        strings = re.findall(rb"[\x20-\x7e]{4,}", blob)
        labels = [x.decode("ascii", errors="replace") for x in strings
                  if any(k in x.lower() for k in (b"beryllium", b"xiaomi", b"poco", b"sdm845"))]
        index = len(found)
        filename = f"appended-dtb-{index:02d}.dtb"
        (IMAGES / filename).write_bytes(blob)
        found.append({
            "index": index,
            "offset_in_kernel_tail": pos,
            "size": total,
            "sha256": hashlib.sha256(blob).hexdigest(),
            "beryllium_marker": b"beryllium" in blob.lower(),
            "board_strings": labels[:12],
            "root_properties": parse_fdt_root(blob),
            "device_nodes": parse_fdt_device_nodes(blob),
        })
        pos += total
    return found


if not zipfile.is_zipfile(ROM):
    raise SystemExit(f"ERROR: not a valid ZIP archive: {ROM}")

rows = []
extracted = []
with zipfile.ZipFile(ROM) as zf:
    bad_member = zf.testzip()
    if bad_member:
        raise SystemExit(f"ERROR: ZIP CRC failure in {bad_member}")
    for info in zf.infolist():
        if info.is_dir():
            continue
        name = info.filename
        base = pathlib.PurePosixPath(name).name
        low = name.lower()
        rows.append((name, info.file_size, info.compress_size))
        target = None
        if base.lower() in BOOT_NAMES:
            target = IMAGES / base
        elif base.lower().endswith(".new.dat.br") or base.lower().endswith(".transfer.list"):
            target = PARTITIONS / base
        elif ("fstab" in base.lower() or
              low.endswith("meta-inf/com/android/metadata") or
              low.endswith("meta-inf/com/google/android/updater-script")):
            target = META / name.replace("/", "__").replace("\\", "__")
        if target is not None:
            with zf.open(info) as src, target.open("wb") as dst:
                while True:
                    chunk = src.read(4 * 1024 * 1024)
                    if not chunk:
                        break
                    dst.write(chunk)
            extracted.append({"archive_path": name, "output": str(target), "size": target.stat().st_size})

with (OUT / "archive-inventory.tsv").open("w", encoding="utf-8") as f:
    f.write("path\tuncompressed_bytes\tcompressed_bytes\n")
    for name, size, compressed in rows:
        f.write(f"{name}\t{size}\t{compressed}\n")

report = {
    "archive": ROM.name,
    "archive_bytes": ROM.stat().st_size,
    "archive_sha256": sha256(ROM),
    "zip_crc_check": "passed",
    "entry_count": len(rows),
    "archive_entries": [{"path": n, "size": s, "compressed_size": c} for n, s, c in rows],
    "boot_critical_entries": {
        key: [n for n in (r[0] for r in rows) if pathlib.PurePosixPath(n).name.lower() == key]
        for key in sorted(BOOT_NAMES | PARTITION_NAMES)
    },
    "fstab_entries_in_zip": [n for n, _, _ in rows if "fstab" in pathlib.PurePosixPath(n).name.lower()],
    "extracted_files": extracted,
    "partition_payloads": [{"name": p.name, "size": p.stat().st_size, "sha256": sha256(p)} for p in sorted(PARTITIONS.iterdir()) if p.is_file()],
    "boot_images": [],
    "ramdisk_fstab": [],
    "appended_dtbs": [],
}

boot_path = IMAGES / "boot.img"
if boot_path.exists():
    boot = boot_path.read_bytes()
    if len(boot) < 4096 or boot[:8] != b"ANDROID!":
        raise SystemExit("ERROR: boot.img has no Android boot image magic")
    kernel_size = struct.unpack_from("<I", boot, 8)[0]
    ramdisk_size = struct.unpack_from("<I", boot, 16)[0]
    second_size = struct.unpack_from("<I", boot, 24)[0]
    page_size = struct.unpack_from("<I", boot, 36)[0]
    header_version = struct.unpack_from("<I", boot, 40)[0]
    if page_size < 512 or page_size > 65536 or page_size & (page_size - 1):
        raise SystemExit(f"ERROR: invalid Android boot page size: {page_size}")
    kernel_offset = page_size
    ramdisk_offset = kernel_offset + align(kernel_size, page_size)
    second_offset = ramdisk_offset + align(ramdisk_size, page_size)
    if ramdisk_offset + ramdisk_size > len(boot):
        raise SystemExit("ERROR: boot.img ramdisk extends beyond file size")
    kernel_blob = boot[kernel_offset:kernel_offset + kernel_size]
    ramdisk_blob = boot[ramdisk_offset:ramdisk_offset + ramdisk_size]
    (IMAGES / "boot-kernel.bin").write_bytes(kernel_blob)
    (IMAGES / "boot-ramdisk.cpio.gz").write_bytes(ramdisk_blob)

    boot_info = {
        "name": "boot.img",
        "size": len(boot),
        "sha256": sha256(boot_path),
        "header_version": header_version,
        "page_size": page_size,
        "kernel_size": kernel_size,
        "ramdisk_size": ramdisk_size,
        "second_size": second_size,
        "kernel_offset": kernel_offset,
        "ramdisk_offset": ramdisk_offset,
        "cmdline": boot[64:576].split(b"\0", 1)[0].decode("ascii", errors="replace"),
    }

    try:
        kernel_decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
        kernel_raw = kernel_decoder.decompress(kernel_blob)
        kernel_tail = kernel_decoder.unused_data
        version_candidates = re.findall(rb"Linux version ([^\x00\r\n]{1,240})", kernel_raw)
        version_match = next((v for v in version_candidates if b"%s" not in v), version_candidates[0] if version_candidates else None)
        boot_info["kernel_compression"] = "gzip"
        boot_info["kernel_uncompressed_size"] = len(kernel_raw)
        boot_info["kernel_version"] = version_match.decode("ascii", errors="replace") if version_match else None
        boot_info["kernel_version_candidates"] = [v.decode("ascii", errors="replace") for v in version_candidates[:8]]
        boot_info["appended_dtb_bytes"] = len(kernel_tail)
        report["appended_dtbs"] = scan_appended_dtbs(kernel_tail)
    except zlib.error as exc:
        boot_info["kernel_decompression_error"] = str(exc)

    try:
        ramdisk_raw = gzip.decompress(ramdisk_blob)
        boot_info["ramdisk_compression"] = "gzip"
        boot_info["ramdisk_uncompressed_size"] = len(ramdisk_raw)
        for member, content in parse_newc(ramdisk_raw):
            base = pathlib.PurePosixPath(member).name
            if base in {"fstab.qcom", "fstab.device", "build.prop"} or (base.startswith("init") and base.endswith(".rc")):
                safe = member.replace("/", "__")
                target = META / safe
                target.write_bytes(content)
                extracted.append({"archive_path": "boot.img:/" + member, "output": str(target), "size": len(content)})
                if base.startswith("fstab"):
                    report["ramdisk_fstab"] = parse_fstab(target)
                if base == "build.prop":
                    props = {}
                    for line in content.decode("utf-8", errors="replace").splitlines():
                        if "=" in line and not line.lstrip().startswith("#"):
                            k, v = line.split("=", 1)
                            if k.startswith(("ro.bootimage.", "ro.product.bootimage.")):
                                props[k] = v
                    boot_info["build_properties"] = props
    except (OSError, ValueError) as exc:
        boot_info["ramdisk_error"] = str(exc)

    report["boot_images"].append(boot_info)

for name in sorted(BOOT_NAMES - {"boot.img"}):
    path = IMAGES / name
    if path.exists():
        data = path.read_bytes()
        report["boot_images"].append({
            "name": name,
            "size": len(data),
            "sha256": sha256(path),
            "magic": data[:4].decode("ascii", errors="replace") if len(data) >= 4 else data.hex(),
        })

(OUT / "rom-audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "archive": report["archive"],
    "sha256": report["archive_sha256"],
    "entry_count": report["entry_count"],
    "boot_critical_entries": report["boot_critical_entries"],
    "boot_images": report["boot_images"],
    "partition_payloads": report["partition_payloads"],
    "ramdisk_fstab": report["ramdisk_fstab"],
    "appended_dtbs": report["appended_dtbs"],
}, indent=2))
