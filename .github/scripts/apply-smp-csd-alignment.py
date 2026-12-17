#!/usr/bin/env python3
"""Apply the upstream SMP CSD alignment fix adapted to the pinned 5.10.3 tree."""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "kernel")

def replace_exact(path, old, new, expected):
    file = root / path
    text = file.read_text()
    count = text.count(old)
    if count == 0 and text.count(new) == expected:
        return
    if count != expected:
        raise SystemExit(f"{path}: expected {expected} old occurrence(s), found {count}")
    file.write_text(text.replace(old, new))
    print(f"patched {path}: {expected} occurrence(s)")

replace_exact(
    "include/linux/smp.h",
    "int smp_call_function_single_async(int cpu, call_single_data_t *csd);",
    "int smp_call_function_single_async(int cpu, struct __call_single_data *csd);",
    1,
)

smp_signatures = (
    ("static void csd_lock_record(call_single_data_t *csd)",
     "static void csd_lock_record(struct __call_single_data *csd)", 2),
    ("static __always_inline int csd_lock_wait_getcpu(call_single_data_t *csd)",
     "static __always_inline int csd_lock_wait_getcpu(struct __call_single_data *csd)", 1),
    ("static __always_inline bool csd_lock_wait_toolong(call_single_data_t *csd, u64 ts0, u64 *ts1, int *bug_id)",
     "static __always_inline bool csd_lock_wait_toolong(struct __call_single_data *csd, u64 ts0, u64 *ts1, int *bug_id)", 1),
    ("static __always_inline void csd_lock_wait(call_single_data_t *csd)",
     "static __always_inline void csd_lock_wait(struct __call_single_data *csd)", 2),
    ("static __always_inline void csd_lock(call_single_data_t *csd)",
     "static __always_inline void csd_lock(struct __call_single_data *csd)", 1),
    ("static __always_inline void csd_unlock(call_single_data_t *csd)",
     "static __always_inline void csd_unlock(struct __call_single_data *csd)", 1),
    ("static int generic_exec_single(int cpu, call_single_data_t *csd)",
     "static int generic_exec_single(int cpu, struct __call_single_data *csd)", 1),
    ("int smp_call_function_single_async(int cpu, call_single_data_t *csd)",
     "int smp_call_function_single_async(int cpu, struct __call_single_data *csd)", 1),
)
for old, new, count in smp_signatures:
    replace_exact("kernel/smp.c", old, new, count)

replace_exact(
    "kernel/up.c",
    "int smp_call_function_single_async(int cpu, call_single_data_t *csd)",
    "int smp_call_function_single_async(int cpu, struct __call_single_data *csd)",
    1,
)

# The request's CSD member intentionally remains the unaligned raw structure.
blkdev = (root / "include/linux/blkdev.h").read_text()
if "struct __call_single_data csd;" not in blkdev:
    raise SystemExit("struct request CSD layout changed unexpectedly; review before applying")
if "call_single_data_t csd;" in blkdev:
    raise SystemExit("unexpected aligned CSD member; do not silently change struct request layout")

checks = (
    ("include/linux/smp.h", "int smp_call_function_single_async(int cpu, struct __call_single_data *csd);"),
    ("kernel/smp.c", "int smp_call_function_single_async(int cpu, struct __call_single_data *csd)"),
    ("kernel/up.c", "int smp_call_function_single_async(int cpu, struct __call_single_data *csd)"),
)
for path, token in checks:
    if token not in (root / path).read_text():
        raise SystemExit(f"missing patched API contract: {path}: {token}")
print("PASS: SMP CSD API accepts the intentionally unaligned blk-mq request member.")
