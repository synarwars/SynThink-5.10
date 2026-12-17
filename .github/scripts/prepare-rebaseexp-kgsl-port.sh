#!/usr/bin/env bash
# Stage the complete user-supplied KGSL tree byte-for-byte. Never edit donor files.
set -Eeuo pipefail
ARCHIVE="${1:?usage: prepare-rebaseexp-kgsl-port.sh rebaseexp.zip kernel-dir}"
KERNEL_DIR="${2:?usage: prepare-rebaseexp-kgsl-port.sh rebaseexp.zip kernel-dir}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/audit-rebaseexp-donor.py" "$ARCHIVE"
python3 - "$ARCHIVE" "$KERNEL_DIR" <<'PY'
import pathlib, sys, zipfile, hashlib
archive, kernel = sys.argv[1], pathlib.Path(sys.argv[2])
target = kernel / "drivers/gpu/msm"
with zipfile.ZipFile(archive) as z:
    members = [n for n in z.namelist()
               if n.startswith("gpu-msm/") and not n.endswith("/")]
    if len(members) != 105:
        raise SystemExit(f"unexpected donor file count: {len(members)} (expected 105)")
    for name in members:
        rel = pathlib.PurePosixPath(name).relative_to("gpu-msm")
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = z.read(name)
        if dest.exists() and dest.read_bytes() != data:
            raise SystemExit(f"refusing to overwrite differing target file: {dest}")
        dest.write_bytes(data)
    
# Keep all 105 donor files byte-identical here. Linux 5.10 API adaptations,
# including timespec64, are applied later by port-rebaseexp-kgsl-linux510.py
# after this script's donor parity check.
PY
# Wire the imported subsystem into the existing GPU build hierarchy.
python3 - "$KERNEL_DIR" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1])
makefile = root / "drivers/gpu/Makefile"
text = makefile.read_text()
entry = "obj-$(CONFIG_QCOM_KGSL) += msm/\n"
if entry not in text:
    makefile.write_text(text.rstrip() + "\n" + entry)
kconfig = root / "drivers/Kconfig"
text = kconfig.read_text()
entry = 'source "drivers/gpu/msm/Kconfig"'
if entry not in text:
    anchor = 'source "drivers/gpu/trace/Kconfig"'
    if text.count(anchor) != 1:
        raise SystemExit("cannot identify unique GPU Kconfig insertion point")
    kconfig.write_text(text.replace(anchor, entry + "\n" + anchor, 1))
PY
# Verify the copied donor remains byte-identical, including its Kconfig/Makefile.
python3 - "$ARCHIVE" "$KERNEL_DIR" <<'PY'
import pathlib, sys, zipfile, hashlib
archive, root = sys.argv[1], pathlib.Path(sys.argv[2])
with zipfile.ZipFile(archive) as z:
    checked = 0
    for name in z.namelist():
        if not name.startswith("gpu-msm/") or name.endswith("/"):
            continue
        rel = pathlib.PurePosixPath(name).relative_to("gpu-msm")
        data = (root / "drivers/gpu/msm" / rel).read_bytes()
        if hashlib.sha256(data).digest() != hashlib.sha256(z.read(name)).digest():
            raise SystemExit(f"donor byte parity failed: {name}")
        checked += 1
print(f"KGSL donor byte parity: PASS ({checked} files)")
PY
