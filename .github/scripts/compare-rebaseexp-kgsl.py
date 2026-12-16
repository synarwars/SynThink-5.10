#!/usr/bin/env python3
"""Compare the existing Linux 5.10 KGSL tree with the supplied rebaseexp donor."""
from __future__ import annotations
import argparse
import hashlib
import pathlib
import zipfile

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("kernel_dir")
    args = ap.parse_args()
    root = pathlib.Path(args.kernel_dir)
    z = zipfile.ZipFile(args.archive)
    files = [n for n in z.namelist()
             if n.startswith("gpu-msm/") and pathlib.PurePosixPath(n).suffix in {".c", ".h", ".S"}]
    identical, different, missing = [], [], []
    for member in files:
        rel = pathlib.PurePosixPath(member).relative_to("gpu-msm")
        target = root / "drivers/gpu/msm" / rel
        if not target.is_file():
            missing.append(str(rel))
            continue
        if sha(z.read(member)) == sha(target.read_bytes()):
            identical.append(str(rel))
        else:
            different.append(str(rel))
    print(f"donor_source_files={len(files)}")
    print(f"identical={len(identical)}")
    print(f"different={len(different)}")
    print(f"missing={len(missing)}")
    for label, values in (("DIFFERENT", different), ("MISSING", missing)):
        for value in values:
            print(f"{label}: {value}")
    print("Kconfig_identical=",
          (root / "drivers/gpu/msm/Kconfig").read_bytes() == z.read("gpu-msm/Kconfig"))
    print("Makefile_identical=",
          (root / "drivers/gpu/msm/Makefile").read_bytes() == z.read("gpu-msm/Makefile"))
    if different or missing:
        return 1
    print("KGSL donor source parity: PASS")
    print("This is source parity only; Kconfig resolution, compilation, DT and runtime are separate.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
