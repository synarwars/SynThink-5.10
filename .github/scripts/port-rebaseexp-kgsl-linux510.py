#!/usr/bin/env python3
"""Semantically port the four known RebaseExp KGSL API blockers to Linux 5.10.

No unresolved runtime API is replaced with an empty stub:
- mmap_sem -> paired mmap_read_lock/unlock
- set_dma_ops(dev, NULL) -> arm64 arch_setup_dma_ops lifecycle
- Qualcomm DDR FDT accessor -> backport of the real /memory/ddr_device_type reader
- place_marker -> trace_printk boot marker (observable through ftrace)
"""
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
kgsl = root / "drivers/gpu/msm/kgsl.c"
fdt = root / "drivers/of/fdt.c"
fdt_h = root / "include/linux/of_fdt.h"
for p in (kgsl, fdt, fdt_h):
    if not p.is_file():
        raise SystemExit(f"required Linux 5.10 source missing: {p}")

s = kgsl.read_text()
# Keep lock/unlock pairing and the original current->mm ownership.
s = s.replace("down_read(&current->mm->mmap_sem);", "mmap_read_lock(current->mm);")
s = s.replace("up_read(&current->mm->mmap_sem);", "mmap_read_unlock(current->mm);")
if "mmap_sem" in s:
    raise SystemExit("unported mmap_sem call remains in KGSL")
if "mmap_read_lock(current->mm);" not in s or "mmap_read_unlock(current->mm);" not in s:
    raise SystemExit("expected KGSL mmap locking call sites were not all ported")
if "#include <linux/mm.h>" not in s:
    s = s.replace("#include <linux/", "#include <linux/mm.h>\n#include <linux/", 1)

# On arm64 Linux 5.10, this is the supported DMA-ops setup interface.
old_dma = "set_dma_ops(device->dev, NULL);"
new_dma = "arch_setup_dma_ops(device->dev, 0, 0, NULL, false);"
if old_dma in s:
    s = s.replace(old_dma, new_dma)
if old_dma in s:
    raise SystemExit("legacy set_dma_ops call remains")
if new_dma not in s:
    raise SystemExit("expected KGSL DMA ops reset call not found")
if "#include <asm/dma-mapping.h>" not in s:
    s = s.replace("#include <linux/", "#include <asm/dma-mapping.h>\n#include <linux/", 1)

# The vendor marker is boot instrumentation, not a GPU control interface.
# Preserve its marker text in the kernel trace buffer rather than dropping it.
marker = re.compile(r'\bplace_marker\(\s*("([^"\\]|\\.)*")\s*\)\s*;')
s, marker_count = marker.subn(r'trace_printk("%s\\n", \1);', s)
if marker_count == 0 and "place_marker(" in s:
    raise SystemExit("non-literal place_marker call needs manual semantic port")
if "place_marker(" in s:
    raise SystemExit("unported place_marker call remains")
if marker_count and "#include <linux/kernel.h>" not in s:
    s = s.replace("#include <linux/", "#include <linux/kernel.h>\n#include <linux/", 1)
kgsl.write_text(s)

# Backport the Qualcomm accessor contract: /memory/ddr_device_type, one BE u32,
# returning -ENOENT when the boot FDT does not provide it.
fh = fdt_h.read_text()
decl = "extern int of_fdt_get_ddrtype(void);"
if decl not in fh:
    anchor = "extern void of_fdt_limit_memory(int limit);"
    if fh.count(anchor) != 1:
        raise SystemExit("cannot find unique of_fdt_limit_memory declaration anchor")
    fh = fh.replace(anchor, anchor + "\n" + decl, 1)
    fdt_h.write_text(fh)

fs = fdt.read_text()
func = """/*
 * Qualcomm KGSL selects DDR-specific GPU bus/power tables using this value.
 * Read the bootloader-provided DDR type from the original flattened /memory
 * node; absence is reported so callers can use their documented default.
 */
int of_fdt_get_ddrtype(void)
{
	int memory;
	int len;
	const fdt32_t *prop = NULL;

	if (!initial_boot_params)
		return -ENOENT;

	memory = fdt_path_offset(initial_boot_params, "/memory");
	if (memory >= 0)
		prop = fdt_getprop(initial_boot_params, memory,
				   "ddr_device_type", &len);

	if (!prop || len != sizeof(u32))
		return -ENOENT;

	return fdt32_to_cpu(*prop);
}
EXPORT_SYMBOL_GPL(of_fdt_get_ddrtype);

"""
if "int of_fdt_get_ddrtype(void)" not in fs:
    anchor = "void of_fdt_limit_memory(int limit)"
    if fs.count(anchor) != 1:
        raise SystemExit("cannot find unique of_fdt_limit_memory implementation anchor")
    fs = fs.replace(anchor, func + anchor, 1)
    fdt.write_text(fs)

# Verify all intended changes and keep the helper idempotent.
assert "mmap_sem" not in kgsl.read_text()
assert "arch_setup_dma_ops(device->dev, 0, 0, NULL, false);" in kgsl.read_text()
assert "place_marker(" not in kgsl.read_text()
assert "int of_fdt_get_ddrtype(void)" in fdt.read_text()
assert decl in fdt_h.read_text()
print(f"PASS: KGSL Linux 5.10 API port applied; trace markers preserved: {marker_count}")
print("PASS: Qualcomm DDR FDT accessor backported with -ENOENT fallback; no dummy stubs.")
