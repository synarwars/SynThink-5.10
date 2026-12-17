#!/usr/bin/env python3
"""Semantically port the four known RebaseExp KGSL API blockers to Linux 5.10.

No unresolved runtime API is replaced with an empty stub:
- mmap_sem -> paired mmap_read_lock/unlock
- set_dma_ops(dev, NULL) -> Linux 5.10 dma-map-ops inline API (same reset semantics)
- Qualcomm DDR FDT accessor -> backport of the real /memory/ddr_device_type reader
- place_marker -> trace_printk boot marker (observable through ftrace)
"""
from pathlib import Path
import re, sys

root = Path(sys.argv[1])

# Linux 5.10 removed the legacy struct timespec definition. KGSL uses this
# member only as the wall-clock sample filled by ktime_get_real_ts64();
# timespec64 preserves the 64-bit seconds/nanoseconds representation.
ringbuffer_h = root / "drivers/gpu/msm/adreno_ringbuffer.h"
if not ringbuffer_h.is_file():
    raise SystemExit(f"required KGSL ringbuffer header missing: {ringbuffer_h}")
rh = ringbuffer_h.read_text()
legacy_time = "struct timespec utime;"
modern_time = "struct timespec64 utime;"
if legacy_time in rh:
    if rh.count(legacy_time) != 1:
        raise SystemExit(f"unexpected legacy KGSL timespec field count: {rh.count(legacy_time)}")
    rh = rh.replace(legacy_time, modern_time, 1)
if modern_time not in rh:
    raise SystemExit("KGSL submit-time field is neither expected timespec nor timespec64")
if "#include <linux/time64.h>" not in rh:
    rh = rh.replace("#define __ADRENO_RINGBUFFER_H", "#define __ADRENO_RINGBUFFER_H\n\n#include <linux/time64.h>", 1)
if "#include <linux/time64.h>" not in rh:
    raise SystemExit("KGSL timespec64 definition header was not included")
ringbuffer_h.write_text(rh)
kgsl = root / "drivers/gpu/msm/kgsl.c"
fdt = root / "drivers/of/fdt.c"
fdt_h = root / "include/linux/of_fdt.h"
for p in (kgsl, fdt, fdt_h):
    if not p.is_file():
        raise SystemExit(f"required Linux 5.10 source missing: {p}")

s = kgsl.read_text()
# Keep lock/unlock pairing and the original current->mm ownership.
down = re.compile(r"down_read\s*\(\s*&current->mm->mmap_sem\s*\)\s*;")
up = re.compile(r"up_read\s*\(\s*&current->mm->mmap_sem\s*\)\s*;")
s, down_count = down.subn("mmap_read_lock(current->mm);", s)
s, up_count = up.subn("mmap_read_unlock(current->mm);", s)
# The donor uses multiple early-exit cleanup branches: textual unlock call-site
# count is intentionally not equal to the lock-entry count. Require both sides
# of the API to be present, and reject any remaining legacy member reference.
if down_count == 0 and up_count == 0 and (
    "mmap_read_lock(current->mm);" not in s or
    "mmap_read_unlock(current->mm);" not in s
):
    raise SystemExit("no legacy mmap_sem sites or already-ported mmap lock calls found")
if (down_count == 0) != (up_count == 0):
    raise SystemExit(f"incomplete mmap API conversion: down={down_count}, up={up_count}")
if "mmap_sem" in s:
    raise SystemExit("unported mmap_sem call remains in KGSL")
if "mmap_read_lock(current->mm);" not in s or "mmap_read_unlock(current->mm);" not in s:
    raise SystemExit("expected KGSL mmap locking call sites were not all ported")
if "#include <linux/mm.h>" not in s:
    s = s.replace("#include <linux/", "#include <linux/mm.h>\n#include <linux/", 1)

# Preserve the donor's exact DMA-ops reset operation. Linux 5.10 exposes
# set_dma_ops() as an inline helper in linux/dma-map-ops.h; arch_setup_dma_ops()
# configures new DMA ops and is NOT equivalent to clearing the current ops.
dma = re.compile(r"set_dma_ops\s*\(\s*device->dev\s*,\s*NULL\s*\)\s*;")
if not dma.search(s) and "set_dma_ops(device->dev, NULL);" not in s:
    raise SystemExit("expected KGSL DMA ops reset call not found")
dma_count = len(dma.findall(s))
if "#include <linux/dma-map-ops.h>" not in s:
    s = s.replace("#include <linux/", "#include <linux/dma-map-ops.h>\n#include <linux/", 1)
if "#include <asm/dma-mapping.h>" in s:
    s = s.replace("#include <asm/dma-mapping.h>\n", "")
if "#include <linux/of_fdt.h>" not in s:
    s = s.replace("#include <linux/", "#include <linux/of_fdt.h>\n#include <linux/", 1)

# The vendor marker is boot instrumentation, not a GPU control interface.
# Preserve its marker text in the kernel trace buffer rather than dropping it.
marker = re.compile(r'\bplace_marker\(\s*("([^"\\]|\\.)*")\s*\)\s*;')
s, marker_count = marker.subn(lambda m: 'trace_printk("%s", ' + m.group(1) + ");", s)
if marker_count == 0 and "place_marker(" in s:
    raise SystemExit("non-literal place_marker call needs manual semantic port")
if "place_marker(" in s:
    raise SystemExit("unported place_marker call remains")
if marker_count and "#include <linux/kernel.h>" not in s:
    s = s.replace("#include <linux/", "#include <linux/kernel.h>\n#include <linux/", 1)
kgsl.write_text(s)

# Linux 5.10 removed the 32-bit struct timespec/getnstimeofday interface.
# KGSL profiling stores wall-clock timestamps only for user profiling buffers;
# use the kernel's native 64-bit representation and accessor without changing
# the seconds/nanoseconds values consumed by the profiling ABI.
rb_h = root / "drivers/gpu/msm/adreno_ringbuffer.h"
rb_c = root / "drivers/gpu/msm/adreno_ringbuffer.c"
if not rb_h.is_file() or not rb_c.is_file():
    raise SystemExit("required Adreno ringbuffer profiling sources missing")
rhs = rb_h.read_text()
# The donor header is consumed by several KGSL translation units. Keep the
# compatibility conversion explicit and fail closed if any other donor
# header still embeds the removed 32-bit timespec type.
legacy_fields = list((root / "drivers/gpu/msm").rglob("*.h"))
legacy_fields = [p for p in legacy_fields if re.search(r"\bstruct\s+timespec\s+[A-Za-z_]\w*\s*;", p.read_text(errors="replace"))]
for header in legacy_fields:
    text = header.read_text()
    text, count = re.subn(r"\bstruct\s+timespec\s+(utime)\s*;", r"struct timespec64 \1;", text)
    if count == 0:
        raise SystemExit(f"unreviewed legacy timespec field in {header}")
    header.write_text(text)
    if header == rb_h:
        rhs = text
if re.search(r"\bstruct\s+timespec\s+[A-Za-z_]\w*\s*;", "\n".join(p.read_text(errors="replace") for p in (root / "drivers/gpu/msm").rglob("*.h"))):
    raise SystemExit("legacy struct timespec field remains in KGSL headers")
if "struct timespec utime;" in rhs:
    raise SystemExit("Adreno profiling timestamp field was not ported")
if "struct timespec64 utime;" not in rhs:
    raise SystemExit("expected Adreno timespec64 field is missing")
if "#include <linux/time64.h>" not in rhs:
    rhs = rhs.replace("#define __ADRENO_RINGBUFFER_H", "#define __ADRENO_RINGBUFFER_H\n\n#include <linux/time64.h>", 1)
rb_h.write_text(rhs)
rhs = rb_h.read_text()
if "struct timespec utime;" in rhs or "struct timespec64 utime;" not in rhs:
    raise SystemExit("Adreno profiling timestamp field failed post-write verification")
rb_c = root / "drivers/gpu/msm/adreno_ringbuffer.c"
rcs = rb_c.read_text()
legacy_wallclock = "getnstimeofday(&time->utime);"
native_wallclock = "ktime_get_real_ts64(&time->utime);"
if legacy_wallclock in rcs:
    if rcs.count(legacy_wallclock) != 1:
        raise SystemExit("unexpected number of KGSL getnstimeofday call sites")
    rcs = rcs.replace(legacy_wallclock, native_wallclock)
if legacy_wallclock in rcs or native_wallclock not in rcs:
    raise SystemExit("Adreno profiling wall-clock accessor was not ported")
if "#include <linux/timekeeping.h>" not in rcs:
    rcs = rcs.replace("#include <linux/", "#include <linux/timekeeping.h>\\n#include <linux/", 1)
rb_c.write_text(rcs)

# Port the second A6xx wall-clock timestamp site used by the HWSCHED HFI trace.
hfi_c = root / "drivers/gpu/msm/adreno_a6xx_hwsched_hfi.c"
if not hfi_c.is_file():
    raise SystemExit("required A6xx HWSCHED HFI source missing")
hfi = hfi_c.read_text()
if legacy_wallclock in hfi:
    if hfi.count(legacy_wallclock) != 1:
        raise SystemExit("unexpected number of HWSCHED getnstimeofday call sites")
    hfi = hfi.replace(legacy_wallclock, native_wallclock)
if legacy_wallclock in hfi or native_wallclock not in hfi:
    raise SystemExit("A6xx HWSCHED wall-clock accessor was not ported")
if "#include <linux/timekeeping.h>" not in hfi:
    hfi = hfi.replace("#include <linux/", "#include <linux/timekeeping.h>\n#include <linux/", 1)
hfi_c.write_text(hfi)

# Snapshot timestamp is elapsed seconds since boot; use the native accessor.
snap_c = root / "drivers/gpu/msm/kgsl_snapshot.c"
if not snap_c.is_file():
    raise SystemExit("required KGSL snapshot source missing")
snap = snap_c.read_text()
snap = snap.replace("\tstruct timespec boot;\n", "")
legacy_boot = "\tgetboottime(&boot);\n\tsnapshot->timestamp = get_seconds() - boot.tv_sec;"
native_boot = "\tsnapshot->timestamp = ktime_get_boottime_seconds();"
if legacy_boot in snap:
    snap = snap.replace(legacy_boot, native_boot)
if "struct timespec boot;" in snap or "getboottime(&boot)" in snap or "get_seconds() - boot.tv_sec" in snap:
    raise SystemExit("KGSL snapshot still uses legacy boot-time APIs")
if native_boot.strip() not in snap:
    raise SystemExit("KGSL snapshot boottime conversion missing")
if "#include <linux/timekeeping.h>" not in snap:
    snap = snap.replace("#include <linux/", "#include <linux/timekeeping.h>\n#include <linux/", 1)
snap_c.write_text(snap)

# Backport the Qualcomm accessor contract: /memory/ddr_device_type, one BE u32,\n# returning -ENOENT when the boot FDT does not provide it.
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
    anchor = re.compile(r"(?m)^void\s+(?:__init\s+)?of_fdt_limit_memory\s*\(int limit\)")
    matches = list(anchor.finditer(fs))
    if len(matches) != 1:
        raise SystemExit(f"cannot find unique of_fdt_limit_memory implementation anchor: {len(matches)}")
    fs = anchor.sub(lambda match: func + match.group(0), fs, count=1)
    fdt.write_text(fs)

# Port the RebaseExp DDR bus governor vote to Linux 5.10's PM-QoS API.
# This tree removed devfreq.min_freq/max_freq and the downstream event_mutex
# helpers. The devfreq core initializes user_min_freq_req/user_max_freq_req;
# updating those requests is the supported path and invokes its notifier,
# which serializes update_devfreq() with devfreq->lock.
bus = root / "drivers/gpu/msm/kgsl_bus.c"
if not bus.is_file():
    raise SystemExit(f"required KGSL bus source missing: {bus}")
bs = bus.read_text()
if "#include <linux/pm_qos.h>" not in bs:
    bs = bs.replace("#include <linux/devfreq.h>",
                    "#include <linux/devfreq.h>\n#include <linux/pm_qos.h>", 1)

pattern = re.compile(
    r"static void set_ddr_qos\s*\(struct kgsl_device \*device,\s*int buslevel\)\s*\{.*?\n\}",
    re.S,
)
replacement = """static void set_ddr_qos(struct kgsl_device *device, int buslevel)
{
	struct kgsl_pwrctrl *pwr = &device->pwrctrl;
	struct devfreq *dev = pwr->ddr_qos_devfreq;
	unsigned long target_min = DEVFREQ_MIN_FREQ;
	unsigned long max_freq = 0;
	unsigned long min_khz;
	unsigned int i;
	int ret;

	if (!dev)
		return;

	/*
	 * The legacy driver forced the DDR devfreq governor to its highest
	 * available OPP by setting both bounds to ULONG_MAX. Linux 5.10
	 * represents these bounds with PM QoS requests in kHz. Resolve the
	 * actual highest supported OPP rather than overflowing ULONG_MAX.
	 */
	if (buslevel == pwr->pwrlevels[0].bus_max) {
		if (!dev->profile || !dev->profile->freq_table ||
		    !dev->profile->max_state) {
			dev_warn(device->dev,
				 "DDR devfreq has no frequency table for max vote\\\\n");
			return;
		}

		for (i = 0; i < dev->profile->max_state; i++)
			max_freq = max(max_freq, dev->profile->freq_table[i]);

		target_min = max_freq;
	}

	if (target_min)
		min_khz = DIV_ROUND_UP(target_min, 1000UL);
	else
		min_khz = 0;

	ret = dev_pm_qos_update_request(&dev->user_min_freq_req,
					(s32)min_khz);
	if (ret < 0) {
		dev_warn(device->dev, "DDR minimum QoS update failed: %d\\\\n",
			 ret);
		return;
	}

	/* No independent maximum cap: let the OPP table define the ceiling. */
	ret = dev_pm_qos_update_request(&dev->user_max_freq_req,
					PM_QOS_MAX_FREQUENCY_DEFAULT_VALUE);
	if (ret < 0)
		dev_warn(device->dev, "DDR maximum QoS reset failed: %d\\\\n",
			 ret);
}"""
bs, n = pattern.subn(replacement, bs, count=1)
if n != 1:
    raise SystemExit(f"expected one set_ddr_qos function, found {n}")
if "event_mutex_" in bs or "dev->min_freq" in bs or "dev->max_freq" in bs:
    raise SystemExit("legacy devfreq event/limit API remains in KGSL bus source")
if "dev_pm_qos_update_request(&dev->user_min_freq_req" not in bs:
    raise SystemExit("Linux 5.10 DDR min QoS port missing")
if "#include <linux/of_fdt.h>" not in bs:
    bs = bs.replace("#include <linux/devfreq.h>",
                    "#include <linux/devfreq.h>\n#include <linux/of_fdt.h>", 1)
bus.write_text(bs)

# Verify all intended changes and keep the helper idempotent.
assert "struct timespec utime;" not in rb_h.read_text()
assert "struct timespec64 utime;" in rb_h.read_text()
assert "getnstimeofday(" not in rb_c.read_text()
assert "ktime_get_real_ts64(&time->utime);" in rb_c.read_text()
assert "ktime_get_real_ts64(&time->utime);" in hfi_c.read_text()
assert "getnstimeofday(" not in hfi_c.read_text()
assert "struct timespec boot;" not in snap_c.read_text()
assert "getboottime(&boot)" not in snap_c.read_text()
assert "ktime_get_boottime_seconds()" in snap_c.read_text()
assert "mmap_sem" not in kgsl.read_text()
assert "set_dma_ops(device->dev, NULL);" in kgsl.read_text()
assert "place_marker(" not in kgsl.read_text()
assert "int of_fdt_get_ddrtype(void)" in fdt.read_text()
assert decl in fdt_h.read_text()
assert "event_mutex_" not in bus.read_text()
assert "dev->min_freq" not in bus.read_text()
assert "dev->max_freq" not in bus.read_text()
assert "dev_pm_qos_update_request(&dev->user_min_freq_req" in bus.read_text()
print(f"PASS: KGSL Linux 5.10 API port applied; mmap pairs={down_count}, DMA resets={dma_count}, trace markers={marker_count}")
print("PASS: Qualcomm DDR FDT accessor backported with -ENOENT fallback; no dummy stubs.")
