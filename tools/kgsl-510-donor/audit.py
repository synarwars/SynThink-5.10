#!/usr/bin/env python3
"""Compare a pinned Linux 5.10.246 KGSL donor against SynThink's 5.10.3 tree."""
from __future__ import annotations
import argparse
import collections
import pathlib
import re
import sys

ap = argparse.ArgumentParser()
ap.add_argument("donor", type=pathlib.Path)
ap.add_argument("target", type=pathlib.Path)
ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("kgsl-510-donor-audit"))
args = ap.parse_args()
donor, target, out = args.donor.resolve(), args.target.resolve(), args.out.resolve()
src = donor / "drivers/gpu/msm"
if not src.is_dir():
    raise SystemExit(f"missing donor KGSL directory: {src}")
out.mkdir(parents=True, exist_ok=True)

source_files = sorted(p for p in src.rglob("*") if p.suffix in {".c", ".h", ".S"})
objects = []
mk = src / "Makefile"
if mk.exists():
    objects = sorted(set(re.findall(r"\b([A-Za-z0-9_]+)\.o\b", mk.read_text())))

def candidates(root: pathlib.Path, include: str, local: pathlib.Path):
    result = []
    if include.startswith("/"):
        return result
    if include.startswith(("linux/", "asm/", "uapi/", "soc/", "dt-bindings/")):
        result += [root / "include" / include, root / "include/uapi" / include]
    result += [local / include, root / "include" / include, root / "include/uapi" / include]
    result += [root / "drivers/gpu/msm" / include, root / "drivers/gpu/drm/msm" / include]
    return result

inc_re = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', re.M)
queue = collections.deque(source_files)
scanned = set()
missing_target = collections.defaultdict(set)
missing_donor = collections.defaultdict(set)
found_headers = set()
while queue:
    file = queue.popleft()
    if file in scanned or not file.is_file():
        continue
    scanned.add(file)
    try:
        text = file.read_text(errors="ignore")
    except OSError:
        continue
    for header in inc_re.findall(text):
        donor_local = file.parent
        target_local = target / file.parent.relative_to(donor)
        donor_matches = [p for p in candidates(donor, header, donor_local) if p.is_file()]
        target_matches = [p for p in candidates(target, header, target_local) if p.is_file()]
        if donor_matches:
            resolved = donor_matches[0]
            found_headers.add(resolved.relative_to(donor).as_posix())
            if not target_matches:
                missing_target[header].add(file.relative_to(donor).as_posix())
                if resolved.is_file() and (resolved.suffix in {".h", ".inc"}):
                    queue.append(resolved)
        else:
            # Local includes may be generated or supplied by another driver directory.
            if not target_matches:
                missing_donor[header].add(file.relative_to(donor).as_posix())

# Check whether the target already has the most important vendor KGSL UAPI/internal headers.
critical = [
    "include/linux/msm_kgsl.h",
    "include/uapi/linux/msm_kgsl.h",
    "include/uapi/linux/msm_ion.h",
    "include/linux/qtee_shmbridge.h",
    "include/soc/qcom/secure_buffer.h",
    "include/soc/qcom/minidump.h",
    "include/soc/qcom/subsystem_restart.h",
    "include/soc/qcom/msm_performance.h",
    "include/linux/clk/qcom.h",
    "include/linux/mailbox/qmp.h",
    "include/dt-bindings/regulator/qcom,rpmh-regulator-levels.h",
    "include/soc/qcom/boot_stats.h",
]
critical_rows = []
for rel in critical:
    critical_rows.append((rel, (donor / rel).exists(), (target / rel).exists()))

a6xx = [p.relative_to(src).as_posix() for p in source_files if "a6xx" in p.name.lower()]
report = [
    "# Linux 5.10.246 KGSL donor comparison",
    "",
    "- Donor: `facebookincubator/oculus-linux-kernel` @ `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`",
    "- Target: `pundiramit/linux` @ `8675b51ec28a3feafed4e230dd9f62f11b3d8903`",
    f"- Donor KGSL source files (.c/.h/.S): {len(source_files)}",
    f"- Makefile object references: {len(objects)}",
    f"- Adreno 6xx-named source files: {len(a6xx)}",
    f"- Include-bearing source/header files scanned recursively: {len(scanned)}",
    f"- Distinct donor headers absent from target: {len(missing_target)}",
    f"- Includes unresolved even in donor sparse checkout: {len(missing_donor)}",
    "",
    "## Critical header presence",
    "",
    "| Header | Donor | Target |",
    "|---|---:|---:|",
]
for rel, d, t in critical_rows:
    report.append(f"| `{rel}` | {'yes' if d else 'no'} | {'yes' if t else 'no'} |")
report += ["", "## Headers missing from target", ""]
if missing_target:
    for header, consumers in sorted(missing_target.items()):
        report.append(f"- `{header}`")
        for consumer in sorted(consumers)[:8]:
            report.append(f"  - consumer: `{consumer}`")
else:
    report.append("- None detected in recursively scanned KGSL source/header graph.")
report += ["", "## Includes unresolved in donor checkout", ""]
if missing_donor:
    for header, consumers in sorted(missing_donor.items()):
        report.append(f"- `{header}` — " + ", ".join(f"`{x}`" for x in sorted(consumers)[:6]))
else:
    report.append("- None.")
report += ["", "## Adreno 6xx source files", ""]
report += [f"- `{p}`" for p in a6xx]
report += [
    "",
    "## Decision boundary",
    "",
    "This is a header/include and source-manifest comparison only. It does not establish API compatibility, Kbuild success, DT/firmware completeness, or Adreno 630 runtime support. Do not enable CONFIG_QCOM_KGSL from this report alone.",
]
(out / "kgsl-510-donor-audit.md").write_text("\n".join(report) + "\n")
(out / "kgsl-510-donor-manifest.txt").write_text("\n".join(p.relative_to(donor).as_posix() for p in source_files) + "\n")
print("\n".join(report))
