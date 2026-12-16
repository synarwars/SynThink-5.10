#!/usr/bin/env python3
"""Verify the locally supplied rebaseexp archive before KGSL/DT porting."""
from __future__ import annotations
import argparse
import hashlib
import sys
import zipfile
from pathlib import PurePosixPath

EXPECTED_SHA256 = "551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d"
REQUIRED = (
    "gpu-msm/Kconfig", "gpu-msm/Makefile", "gpu-msm/kgsl.c",
    "gpu-msm/kgsl_device.h", "gpu-msm/adreno_a6xx.c",
    "gpu-msm/adreno_a6xx_gmu.c", "gpu-msm/adreno_a6xx_hfi.c",
    "qcom/sdm845-gpu.dtsi", "qcom/sdm845.dtsi",
    "qcom/sdm845-v2.dtsi", "qcom/sdm845-v2.1.dtsi",
    "configs/vendor/xiaomi/beryllium.config",
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", help="path to the user-supplied rebaseexp.zip")
    parser.add_argument("--allow-new-hash", action="store_true",
                        help="report a changed hash without failing; not for release sign-off")
    args = parser.parse_args()
    digest = hashlib.sha256()
    with open(args.archive, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != EXPECTED_SHA256 and not args.allow_new_hash:
        raise SystemExit(f"archive SHA-256 mismatch: {actual}; expected {EXPECTED_SHA256}")
    with zipfile.ZipFile(args.archive) as archive:
        names = set(archive.namelist())
        missing = [name for name in REQUIRED if name not in names]
        if missing:
            raise SystemExit("missing donor inputs:\\n  " + "\\n  ".join(missing))
        gpu_files = [n for n in names if n.startswith("gpu-msm/") and
                     PurePosixPath(n).suffix in {".c", ".h"}]
        print(f"archive_sha256={actual}")
        print(f"kgsl_c_header_files={len(gpu_files)}")
        print("required_inputs=PASS")
        print("kgsl_core=", archive.getinfo("gpu-msm/kgsl.c").file_size, "bytes")
        print("a630_driver=", archive.getinfo("gpu-msm/adreno_a6xx.c").file_size, "bytes")
        print("sdm845_gpu_dtsi=", archive.getinfo("qcom/sdm845-gpu.dtsi").file_size, "bytes")
        config = archive.read("configs/vendor/xiaomi/beryllium.config").decode("utf-8", "replace")
        if "CONFIG_MACH_XIAOMI_E10=y" not in config:
            raise SystemExit("Beryllium donor config identity not found")
        print("beryllium_config_identity=PASS")
        print("NOTE: inventory validation only; not proof of API compatibility or a successful build.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
