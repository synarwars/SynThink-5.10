#!/usr/bin/env python3
"""Compare a pinned Linux 5.10.246 KGSL donor against SynThink's 5.10.3 tree."""
from __future__ import annotations
import argparse
import collections
import pathlib
import re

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
mk = src / "Makefile"
make_text = mk.read_text() if mk.exists() else ""
objects = sorted(set(re.findall(r"\\b([A-Za-z0-9_]+)\\.o\\b", make_text)))

def candidates(root: pathlib.Path, include: str, local: pathlib.Path):
    result = [local / include]
    if include.startswith(("linux/", "asm/", "uapi/", "soc/", "dt-bindings/")):
        result += [root / "include" / include, root / "include/uapi" / include]
    else:
        result += [root / "include" / include]
    result += [
        root / "drivers/gpu/msm" / include,
        root / "drivers/gpu/drm/msm" / include,
        root / "drivers/devfreq" / include,
        root / "drivers/staging/oculus/include" / include,
        root / "arch/arm64/include" / include,
        root / "arch/arm64/include/uapi" / include,
    ]
    return result

inc_re = re.compile(r'^\\s*#\\s*include\\s*[<"]([^>"]+)[>"]', re.M)
queue = collections.deque(source_files)
scanned = set()
missing_external = collections.defaultdict(set)
missing_donor = collections.defaultdict(set)
internal_headers = collections.defaultdict(set)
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
            rel = resolved.relative_to(donor).as_posix()
            consumer = file.relative_to(donor).as_posix()
            if rel.startswith("drivers/gpu/msm/"):
                if not target_matches:
                    internal_headers[header].add(consumer)
                continue
            if not target_matches:
                missing_external[header].add(consumer)
                if resolved.suffix in {".h", ".inc"}:
                    queue.append(resolved)
        elif not target_matches:
            missing_donor[header].add(file.relative_to(donor).as_posix())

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
critical_rows = [(rel, (donor / rel).exists(), (target / rel).exists()) for rel in critical]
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
    f"- Internal KGSL headers that must be staged with the driver: {len(internal_headers)}",
    f"- Donor-supplied external headers absent from target: {len(missing_external)}",
    f"- Includes unresolved in donor sparse checkout and target: {len(missing_donor)}",
    "",
    "Internal headers under `drivers/gpu/msm` are part of the donor source itself and are not counted as missing kernel dependencies.",
    "",
    "## Critical header presence",
    "",
    "| Header | Donor | Target |",
    "|---|---:|---:|",
]
for rel, d, t in critical_rows:
    report.append(f"| `{rel}` | {'yes' if d else 'no'} | {'yes' if t else 'no'} |")
report += ["", "## External headers missing from target", ""]
if missing_external:
    for header, consumers in sorted(missing_external.items()):
        report.append(f"- `{header}`")
        for consumer in sorted(consumers)[:8]:
            report.append(f"  - consumer: `{consumer}`")
else:
    report.append("- None detected in the recursively scanned external header graph.")
report += ["", "## Internal donor headers", ""]
if internal_headers:
    for header, consumers in sorted(internal_headers.items()):
        report.append(f"- `{header}` — " + ", ".join(f"`{x}`" for x in sorted(consumers)[:4]))
else:
    report.append("- None.")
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
    "This is a source/include inventory only. It does not establish API compatibility, Kbuild success, DT/firmware completeness, or Adreno 630 runtime support. The 5.10.246 donor also carries A3xx/A5xx/Gen7 and optional Oculus features; a Beryllium port must explicitly select the required A6xx objects and reconcile ION/DMA-BUF, SMMU, GMU, clocks, regulators, interconnect, LLCC, firmware and DT.",
    "Do not enable CONFIG_QCOM_KGSL from this report alone.",
]
(out / "kgsl-510-donor-audit.md").write_text("\\n".join(report) + "\\n")
(out / "kgsl-510-donor-manifest.txt").write_text("\\n".join(p.relative_to(donor).as_posix() for p in source_files) + "\\n")
print("\\n".join(report))
