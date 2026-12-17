#!/usr/bin/env python3
"""Apply narrow, semantics-preserving Clang warning cleanups to pinned Linux 5.10."""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "kernel")

def replace_exact(path, old, new, expected):
    file = root / path
    source = file.read_text()
    found = source.count(old)
    if found == 0 and source.count(new) == expected:
        return
    if found != expected:
        raise SystemExit(f"{path}: expected {expected} old occurrence(s), found {found}")
    file.write_text(source.replace(old, new))
    print(f"patched {path}: {expected} occurrence(s)")

# These helper copies/dummies do not consume their const members; explicit
# zero-initialization avoids leaving those fields indeterminate.
replace_exact("kernel/params.c", "struct kernel_param dummy;",
              "struct kernel_param dummy = {};", 1)
replace_exact("kernel/params.c", "struct kernel_param kp;",
              "struct kernel_param kp = {};", 1)
replace_exact("drivers/media/v4l2-core/v4l2-ioctl.c",
              "struct v4l2_ioctl_info default_info;",
              "struct v4l2_ioctl_info default_info = {};", 1)

# These flags are boolean state; unsigned one-bit fields store 0/1 directly.
replace_exact("drivers/usb/gadget/function/f_accessory.c",
              "int online:1;", "unsigned int online:1;", 1)
replace_exact("drivers/usb/gadget/function/f_accessory.c",
              "int disconnected:1;", "unsigned int disconnected:1;", 1)

# Preserve eager evaluation: logical || would short-circuit property reads.
# Cast the boolean results to int so bitwise OR retains the exact semantics.
touch = root / "drivers/input/touchscreen/of_touchscreen.c"
source = touch.read_text()
old = "touchscreen_get_prop_u32(dev,"
new = "(int)touchscreen_get_prop_u32(dev,"
old_count = source.count(old)
if old_count == 0 and source.count(new) == 8:
    pass
elif old_count != 8:
    raise SystemExit(f"{touch}: expected 8 property calls, found {old_count}")
else:
    source = source.replace(old, new)
    anchor = "\tdata_present = (int)touchscreen_get_prop_u32(dev,"
    comment = ("\t/* Bitwise OR is intentional: evaluate every property lookup. */\n"
               "\t/* Cast bool results to int to retain eager evaluation. */\n")
    if anchor not in source:
        raise SystemExit("touchscreen eager-evaluation anchor not found")
    source = source.replace(anchor, comment + anchor, 1)
    touch.write_text(source)

# Verify semantics-preserving postconditions and exact touched sites.
acc = (root / "drivers/usb/gadget/function/f_accessory.c").read_text()
assert "unsigned int online:1;" in acc
assert "unsigned int disconnected:1;" in acc
touch_source = touch.read_text()
assert touch_source.count("(int)touchscreen_get_prop_u32(dev,") == 8
assert "Bitwise OR is intentional: evaluate every property lookup." in touch_source
for path, token in (
    ("kernel/params.c", "struct kernel_param dummy = {};"),
    ("kernel/params.c", "struct kernel_param kp = {};"),
    ("drivers/media/v4l2-core/v4l2-ioctl.c", "struct v4l2_ioctl_info default_info = {};"),
):
    assert token in (root / path).read_text(), f"missing explicit initialization: {path}"
print("PASS: Clang warning cleanup preserves eager DT reads and accessory flag semantics.")
