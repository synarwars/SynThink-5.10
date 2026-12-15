#!/usr/bin/env python3
"""Inventory an ArrowOS ROM ZIP and extract boot-critical metadata only."""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import zipfile

ROM = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
IMAGES = OUT / "images"
META = OUT / "metadata"
IMAGES.mkdir(exist_ok=True)
META.mkdir(exist_ok=True)

BOOT_NAMES = {
    "boot.img", "vendor_boot.img", "dtbo.img", "vbmeta.img",
    "vbmeta_system.img", "vbmeta_vendor.img",
}
PARTITION_NAMES = {
    "super.img", "system.img", "vendor.img", "product.img",
    "odm.img", "payload.bin", "payload_properties.txt",
}

def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

if not zipfile.is_zipfile(ROM):
    raise SystemExit(f"ERROR: not a valid ZIP archive: {ROM}")

rows = []
extracted = []
with zipfile.ZipFile(ROM) as zf:
    bad_member = zf.testzip()
    if bad_member:
        raise SystemExit(f"ERROR: ZIP CRC failure in {bad_member}")

    infos = zf.infolist()
    for info in infos:
        if info.is_dir():
            continue
        name = info.filename
        base = pathlib.PurePosixPath(name).name
        low = name.lower()
        rows.append((name, info.file_size, info.compress_size))

        target = None
        if base.lower() in BOOT_NAMES:
            target = IMAGES / base
        elif ("fstab" in base.lower() or
              low.endswith("meta-inf/com/android/metadata") or
              low.endswith("meta-inf/com/google/android/updater-script") or
              base.lower() in {"file_contexts", "init.rc"}):
            safe = name.replace("/", "__").replace("\\", "__")
            target = META / safe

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

names = [r[0] for r in rows]
lower_names = [n.lower() for n in names]
report = {
    "archive": ROM.name,
    "archive_bytes": ROM.stat().st_size,
    "archive_sha256": sha256(ROM),
    "zip_crc_check": "passed",
    "entry_count": len(rows),
    "boot_critical_entries": {
        key: [n for n in names if pathlib.PurePosixPath(n).name.lower() == key]
        for key in sorted(BOOT_NAMES | PARTITION_NAMES)
    },
    "fstab_entries": [n for n in names if "fstab" in pathlib.PurePosixPath(n).name.lower()],
    "metadata_entries": [n for n in names if n.lower().endswith("meta-inf/com/android/metadata")],
    "extracted_files": extracted,
    "boot_images": [],
}

for image_path in sorted(IMAGES.iterdir()):
    data = image_path.read_bytes()[:4096]
    item = {"name": image_path.name, "size": image_path.stat().st_size, "sha256": sha256(image_path)}
    if data.startswith(b"ANDROID!"):
        item["magic"] = "ANDROID!"
        item["kernel_size_field_le"] = int.from_bytes(data[8:12], "little")
        item["ramdisk_size_field_le"] = int.from_bytes(data[12:16], "little")
        item["header_version_field_le"] = int.from_bytes(data[40:44], "little")
    elif data.startswith(b"VNDRBOOT"):
        item["magic"] = "VNDRBOOT"
    elif data.startswith(b"AVB0"):
        item["magic"] = "AVB0"
    else:
        item["magic"] = data[:8].hex()
    report["boot_images"].append(item)

(OUT / "rom-audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "archive": report["archive"],
    "sha256": report["archive_sha256"],
    "entry_count": report["entry_count"],
    "boot_critical_entries": report["boot_critical_entries"],
    "fstab_entries": report["fstab_entries"],
    "extracted": extracted,
    "boot_images": report["boot_images"],
}, indent=2))
