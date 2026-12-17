#!/usr/bin/env python3
"""Inventory KGSL Kconfig and Kbuild closure against the Linux 5.10 target.

This deliberately parses only the static Kconfig/Kbuild subset used by the
Qualcomm donor. It is an inventory, not a replacement for Kbuild or a compile.
"""
from __future__ import annotations
import argparse
import re
from pathlib import Path

CONFIG_DECL = re.compile(r"^\s*(?:menu)?config\s+([A-Z0-9_]+)\b", re.M)
SYMBOL_REF = re.compile(r"\b([A-Z][A-Z0-9_]{2,})\b")
OBJECT_REF = re.compile(r"([A-Za-z0-9_./+-]+)\.o\b")
COMPOSITE_DECL = re.compile(r"^\s*([A-Za-z0-9_./+-]+)-(?:y|objs|m)\s*[:+]?=", re.M)
KCONFIG_BLOCK = re.compile(r"^config\s+[A-Z0-9_]+\b(.*?)(?=^config\s+|^menuconfig\s+|^endmenu\b|\Z)", re.M | re.S)

def kconfig_references(text: str) -> set[str]:
    refs: set[str] = set()
    for block in KCONFIG_BLOCK.findall(text):
        logical = re.sub(r"\\\s*\n\s*", " ", block)
        for line in logical.splitlines():
            if re.match(r"^\s*(?:depends on|select|imply)\b", line):
                refs.update(SYMBOL_REF.findall(line))
    refs.difference_update({"AND", "OR", "NOT", "IF"})
    return refs

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kernel")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    root = Path(args.kernel)
    donor = root / "drivers/gpu/msm"
    if not (donor / "Kconfig").is_file() or not (donor / "Makefile").is_file():
        raise SystemExit("KGSL donor Kconfig/Makefile not staged")

    declared: set[str] = set()
    for path in root.rglob("Kconfig"):
        if any(part in {".git", "out"} for part in path.parts):
            continue
        declared.update(CONFIG_DECL.findall(path.read_text(errors="replace")))
    donor_kconfig = (donor / "Kconfig").read_text(errors="replace")
    referenced = kconfig_references(donor_kconfig)
    missing_configs = sorted(referenced - declared)

    # Adreno ZAP loading uses the SSR reference-counted subsystem_get() API.
    ssr_calls = []
    for source in sorted(donor.rglob("*.c")):
        source_text = source.read_text(errors="replace")
        for line_no, line in enumerate(source_text.splitlines(), 1):
            if re.search(r"\bsubsystem_(?:get|put|get_with_fwname)\s*\(", line):
                ssr_calls.append((str(source.relative_to(root)), line_no, line.strip()))
    ssr_header = root / "include/soc/qcom/subsystem_restart.h"
    ssr_impl = root / "drivers/soc/qcom/msm_subsystem_restart.c"
    pil_impl = root / "drivers/soc/qcom/peripheral-loader.c"
    ssr_config = "MSM_SUBSYSTEM_RESTART" in declared
    pil_config = "MSM_PIL" in declared
    config_file = root / "out/.config"
    config_text = config_file.read_text(errors="replace") if config_file.is_file() else ""
    kgsl_config_match = re.search(r"^CONFIG_QCOM_KGSL=(\w+)$", config_text, re.M)
    kgsl_config = kgsl_config_match.group(1) if kgsl_config_match else "unset"

    makefiles = sorted(donor.rglob("Makefile")) + sorted(donor.rglob("Kbuild"))
    object_refs: dict[str, set[str]] = {}
    composite_targets: set[str] = set()
    for makefile in makefiles:
        text = makefile.read_text(errors="replace")
        composite_targets.update(COMPOSITE_DECL.findall(text))
        for obj in OBJECT_REF.findall(text):
            if "$" in obj or "%" in obj:
                continue
            object_refs.setdefault(obj, set()).add(str(makefile.relative_to(root)))

    missing_objects = []
    composite_objects = []
    for obj, sources in sorted(object_refs.items()):
        if obj in composite_targets:
            composite_objects.append(obj)
            continue
        found = False
        for source in sources:
            makefile_dir = root / Path(source).parent
            if (makefile_dir / (obj + ".c")).is_file() or (makefile_dir / (obj + ".S")).is_file():
                found = True
                break
            if (root / (obj + ".c")).is_file() or (root / (obj + ".S")).is_file():
                found = True
                break
        if not found:
            missing_objects.append((obj, sorted(sources)))

    lines = [
        "# KGSL Kconfig/Kbuild dependency closure audit",
        "",
        "- Target kernel: pinned Linux 5.10.3 source tree.",
        "- Scope: staged rebaseexp donor Kconfig and recursive Makefile/Kbuild object references.",
        "- Composite Kbuild targets (for example msm_kgsl.o built from msm_kgsl-y) are recognized separately.",
        "- This is a static inventory, not a compile or API compatibility proof.",
        "",
        f"- Target Kconfig symbols declared: {len(declared)}",
        f"- Donor Kconfig symbols referenced: {len(referenced)}",
        f"- Referenced symbols absent from target declarations: {len(missing_configs)}",
        f"- Distinct object references inspected: {len(object_refs)}",
        f"- Composite objects recognized: {len(composite_objects)}",
        f"- Object references without a matching donor .c/.S file: {len(missing_objects)}",
        f"- SSR/PIL API call sites found in donor C files: {len(ssr_calls)}",
        f"- Target declares MSM_SUBSYSTEM_RESTART: {'yes' if ssr_config else 'no'}",
        f"- Target declares MSM_PIL: {'yes' if pil_config else 'no'}",
        f"- CONFIG_QCOM_KGSL in out/.config: {kgsl_config}",
        f"- Target SSR public header present: {'yes' if ssr_header.is_file() else 'no'}",
        f"- Target SSR implementation present: {'yes' if ssr_impl.is_file() else 'no'}",
        f"- Target PIL implementation present: {'yes' if pil_impl.is_file() else 'no'}",
        "",
        "## SSR/PIL call sites",
        "",
    ]
    if ssr_calls:
        lines.extend(f"- {path}:{line_no}: {source_line}" for path, line_no, source_line in ssr_calls)
    else:
        lines.append("None detected.")
    lines += ["", "## Missing Kconfig declarations", ""]

    if missing_configs:
        lines.extend("- CONFIG_" + name for name in missing_configs)
    else:
        lines.append("None detected.")
    lines += ["", "## Composite Kbuild targets", ""]
    lines.extend("- " + obj + ".o" for obj in sorted(composite_objects)) or lines.append("None detected.")
    lines += ["", "## Missing object source files", ""]
    if not missing_objects:
        lines.append("None detected by the static object scan.")
    for obj, sources in missing_objects:
        lines.append("- " + obj + ".o (referenced by " + ", ".join(sources) + ")")
    lines += [
        "",
        "## Integration rule",
        "",
        "KGSL is intentionally held at CONFIG_QCOM_KGSL=n in the standard kernel while the donor API port "
        "is incomplete. The staged source and isolated KGSL DTB are audit/test inputs only; no msm_kgsl.ko "
        "may be shipped or loaded. After a real 5.10 API port and compile, verify a630_gmu.bin, a630_sqe.fw "
        "and a630_zap firmware availability, PIL/SSR load order, physical boot, rendering, suspend/resume "
        "and GPU thermal behavior before selecting the KGSL profile. Secure GPU contexts remain disabled "
        "pending the qcom_scm secure-buffer API backport.",
    ]
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
