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
    
# Port the donor's 32-bit timespec wall-clock profiling field to the
# time64 API used by Linux 5.10. Keep the original seconds/nanoseconds
# semantics: ktime_get_real_ts64() supplies CLOCK_REALTIME in timespec64.
ringbuffer_h = target / "adreno_ringbuffer.h"
ringbuffer_c = target / "adreno_ringbuffer.c"
h = ringbuffer_h.read_text()
old_type = "struct timespec utime;"
new_type = "struct timespec64 utime;"
if old_type in h:
    if h.count(old_type) != 1:
        raise SystemExit("unexpected number of legacy KGSL timespec fields")
    h = h.replace(old_type, new_type)
elif h.count(new_type) != 1:
    raise SystemExit("KGSL wall-clock field is neither pristine timespec nor ported timespec64")
if "#include <linux/time64.h>" not in h:
    h = h.replace("#define __ADRENO_RINGBUFFER_H\\n",
                  "#define __ADRENO_RINGBUFFER_H\\n\\n#include <linux/time64.h>\\n", 1)
ringbuffer_h.write_text(h)
c = ringbuffer_c.read_text()
old_clock = "getnstimeofday(&time->utime);"
new_clock = "ktime_get_real_ts64(&time->utime);"
if old_clock in c:
    if c.count(old_clock) != 1:
        raise SystemExit("unexpected number of legacy KGSL wall-clock reads")
    c = c.replace(old_clock, new_clock)
elif c.count(new_clock) != 1:
    raise SystemExit("KGSL wall-clock sampling is neither pristine nor ported")
if "#include <linux/timekeeping.h>" not in c:
    c = c.replace('#include "adreno_ringbuffer.h"',
                  '#include "adreno_ringbuffer.h"\\n#include <linux/timekeeping.h>', 1)
ringbuffer_c.write_text(c)
if h.count(new_type) != 1 or c.count(new_clock) != 1:
    raise SystemExit("KGSL timespec64 wall-clock port postcondition failed")
print("KGSL wall-clock profiling port: timespec64 + ktime_get_real_ts64")

print(f"staged_kgsl_files={len(members)}")
    print("donor_files_modified=0")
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
