# SynThink 5.10 — boot-image development ledger

Updated: 2026-12-16 17:34 UTC

This ledger tracks raw kernel-image progress separately from final Android boot-image assembly. It is deliberately not a release or flashable-package declaration.

## Latest verified raw Image

- Repository branch: `main`; HEAD at this checkpoint: `5a2772e89059ad17b4cb898e0e7129eaa601a3ad`.
- Latest successful raw Image build: [Build #311](https://github.com/synarwars/SynThink-5.10/actions/runs/49842839718).
- Build framework commit: `84a13b6ec7b7d22a6c44b5cf9c06a553202e06df`.
- Exact external kernel source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- CI artifact: [diagnostics artifact #17020883006](https://github.com/synarwars/SynThink-5.10/actions/runs/49842839718/artifacts/17020883006), ZIP SHA-256 `2af5fe84454c5afab63b2e8687ab295ca48db4ceef383db8ee17ec0c6e6ba102`.

| Output | Size | SHA-256 |
|---|---:|---|
| Raw ARM64 `Image` | 60,293,632 bytes | `cdeb4863ed7864aa669d1dd99ae23a010bba8ff215534b02d0a0d96ac0545a6d` |
| MP v2.1 DTB | 87,880 bytes | `319bc69f6299ec3a7f58dcd8c59ef26676ae6da18358d216c7d3f9dfc0beb0eb` |
| Resolved config | 177,667 bytes | `fce03eed526e985231ffbdb1ed0a7543614298f0de65c5a66f8765b240613583` |

- Image banner: `5.10.3-mainline-g8675b51ec28a-dirty`.
- DTB identity: MP v2.1, board ID `(69,0)`, MSM ID `(321,0x20001)`.
- Built-in driver inventory: 707; loadable `.ko` inventory: 0.
- Build #311 passed kernel compile, config/output, FDT identity, checksum and artifact-upload gates. Patch validation #87 passed separately; it is not a physical-device test.

## Reconciliation against current main

The current `main` HEAD is 30 commits ahead of the Build #311 framework commit. GitHub's compare result lists documentation updates and a patch-check workflow update; it lists no build-script or kernel-patch source changes. Therefore Build #311 remains the latest verified raw Image artifact, but it is not a rebuild of the current documentation HEAD.

## Boot-image constraints

The user-supplied stock and working boot images were recorded in [BOOT_IMAGE_INPUTS_2026-12-16.md](../bringup/BOOT_IMAGE_INPUTS_2026-12-16.md) and [BOOT_IMAGE_COMPARISON_2026-12-16.md](../bringup/BOOT_IMAGE_COMPARISON_2026-12-16.md). The working image is customized Linux 4.9.337 and contains five Beryllium board DTBs. Build #311 has only one compiled MP v2.1 DTB; do not relabel or duplicate it as the other four variants.

The raw Image is not a complete Android boot image. Ramdisk/header/AVB metadata, board selection, all five real DTB variants and vendor compatibility remain unresolved. The local development directory now retains the full Build #311 diagnostic artifact and extracted outputs under `/mnt/data/SynThink-5.10/boot-image/build-311/`; this is a development snapshot, not a full kernel source checkout.

## Remaining work before release packaging

1. Port all five genuine Beryllium DTS variants and compare their semantic hardware properties with the ROM golden FDTs.
2. Confirm the phone's board ID and actual panel/touch hardware.
3. Complete the Linux 4.9.337 vendor contracts, especially KGSL/Adreno 630 + GMU, camera_v2/VIDC, PMIC charger/fuel gauge/USB-PD, thermal, and display/touch firmware/power sequencing.
4. Validate BakaSU runtime and Magisk ramdisk behavior independently.
5. Review the 63-conflict Linux 5.10.276 stable merge report as individual, dependency-reviewed backports; do not bulk merge.
6. Verify AVB/vbmeta and a boot-image unpack/repack round trip.
7. Complete real-device boot, encrypted storage, touch/display, GPU, camera, USB/charging, thermal, suspend/resume, root and long-soak tests.

Only after the missing source work is complete and the final audit passes may `Image.gz` and the single guarded TWRP/OrangeFox All-in-One flash ZIP be generated. No flashable package is created by this checkpoint.
