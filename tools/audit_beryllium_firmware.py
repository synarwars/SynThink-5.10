#!/usr/bin/env python3
"""Audit a POCO F1 firmware ZIP without extracting or modifying it."""
import argparse
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path, PurePosixPath

p = argparse.ArgumentParser()
p.add_argument("--zip", required=True)
p.add_argument("--release-json", required=True)
p.add_argument("--report", required=True)
a = p.parse_args()

zpath = Path(a.zip)
release = json.loads(Path(a.release_json).read_text())
matches = [x for x in release.get("assets", []) if x.get("name") == zpath.name]
if len(matches) != 1:
    raise SystemExit("Expected exactly one matching release asset")
asset = matches[0]

h = hashlib.sha256()
with zpath.open("rb") as f:
    for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
        h.update(chunk)
sha = h.hexdigest()
size = zpath.stat().st_size
if size != asset.get("size"):
    raise SystemExit(f"Asset size mismatch: got {size}, expected {asset.get('size')}")
expected = (asset.get("digest") or "").removeprefix("sha256:")
if expected and sha.lower() != expected.lower():
    raise SystemExit("Firmware SHA-256 does not match GitHub release digest")

entries = []
scripts = []
firmware_paths = []
unsafe_paths = []
total_uncompressed = 0
with zipfile.ZipFile(zpath) as z:
    bad = z.testzip()
    if bad:
        raise SystemExit("ZIP CRC failure at: " + bad)
    seen = set()
    for info in z.infolist():
        name = info.filename
        path = PurePosixPath(name)
        mode = info.external_attr >> 16
        if path.is_absolute() or ".." in path.parts or (mode and stat.S_ISLNK(mode)):
            unsafe_paths.append(name)
        if name in seen:
            unsafe_paths.append("duplicate:" + name)
        seen.add(name)
        total_uncompressed += info.file_size
        base = path.name.lower()
        item = {
            "path": name,
            "size": info.file_size,
            "compressed_size": info.compress_size,
            "crc32": format(info.CRC, "08x"),
            "compression": info.compress_type,
        }
        entries.append(item)
        if not info.is_dir() and (
            base in {"updater-script", "update-binary", "anykernel.sh"}
            or base.endswith((".sh", ".rc"))
            or "firmware" in base
        ):
            scripts.append(name)
        if not info.is_dir() and re.search(
            r"(firmware|modem|bluetooth|wlan|wifi|dsp|adsp|cdsp|mba|tz|rpm|xbl|abl|devcfg|keymaster|cmnlib|hyp|qupfw|uefi|persist)",
            name, re.I
        ):
            firmware_paths.append(name)

if unsafe_paths:
    raise SystemExit("Unsafe ZIP member paths or duplicate names: " + repr(unsafe_paths[:20]))

report = {
    "release": {
        "tag": release.get("tag_name"),
        "name": release.get("name"),
        "url": release.get("html_url"),
        "asset": asset.get("name"),
        "asset_id": asset.get("id"),
        "github_digest": asset.get("digest"),
    },
    "download": {"size": size, "sha256": sha},
    "zip": {
        "integrity": "PASS",
        "entry_count": len(entries),
        "uncompressed_total_bytes": total_uncompressed,
        "entries": entries,
    },
    "firmware_candidate_paths": sorted(set(firmware_paths)),
    "installer_or_firmware_script_paths": sorted(set(scripts)),
    "safety_notes": [
        "Archive was inspected in place; no firmware was flashed or executed.",
        "Filename/path matches are triage hints, not proof of partition contents.",
        "Firmware compatibility must be checked against the exact POCO F1 board, bootloader/baseband expectations and current firmware before installation.",
        "A successful ZIP/hash audit does not prove that flashing this package is safe or required for Linux 5.10 boot.",
    ],
}
Path(a.report).parent.mkdir(parents=True, exist_ok=True)
Path(a.report).write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({
    "asset": asset["name"], "asset_id": asset.get("id"), "size": size,
    "sha256": sha, "zip_integrity": "PASS", "entries": len(entries),
    "firmware_candidate_paths": report["firmware_candidate_paths"],
    "installer_or_firmware_script_paths": report["installer_or_firmware_script_paths"],
}, indent=2))
