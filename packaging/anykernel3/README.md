# SynThink 5.10 AnyKernel3 template

This directory holds the device-specific installer template for POCO F1
(beryllium). It is a packaging scaffold, not a release ZIP.

## Current policy

- The kernel image and DTB must be built and validated first.
- Confirm the boot partition path against the target recovery/device before
  enabling a release build.
- Confirm whether the target ROM expects a separate DTB/DTBO and preserve all
  existing boot ramdisk contents.
- Do not use this template as a flashable release until those checks pass.
- The installer intentionally performs only the AnyKernel3 boot dump/write
  flow. No vendor, modem, firmware, or unrelated partition writes are allowed.

## Upstream

AnyKernel3: https://github.com/osm0sis/AnyKernel3

The build workflow should clone a pinned/reviewed AnyKernel3 revision and copy
the verified kernel image into its root. Do not package the source template
directory as a ZIP without running the installer validation.
