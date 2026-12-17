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


## Latest continuation — Build #339 (2026-12-16 23:40 UTC)

- Latest successful raw kernel build: [Build #339](https://github.com/synarwars/SynThink-5.10/actions/runs/49930819156), source framework commit `ce4560d2d38e0f3318eb380724d931773ccfcc31`.
- Latest patch validation: [#107](https://github.com/synarwars/SynThink-5.10/actions/runs/49930830835), success.
- Diagnostics artifact: [artifact #17061810710](https://github.com/synarwars/SynThink-5.10/actions/runs/49930819156/artifacts/17061810710), ZIP SHA-256 `2cbea6d8e40e94b50e004c3b3245a3c0451ba88070d0660f7d0111d6d277c2d9`.
- Verified outputs: uncompressed ARM64 `Image`, `vmlinux`, resolved config, MP v2.1 Beryllium DTB, module inventories, checksums and diagnostic audits.
- Loadable modules: 0; built-in inventory: 707. `Image.gz` remains deferred.
- DTB identity check: MP v2.1 board ID `(69,0)`, MSM ID `(321,0x20001)`; one variant passed, four board variants remain deferred.
- Compiler warning inventory: 313 warnings, 0 errors. Warning triage remains open.
- This build is a compile/output gate only. It is not a boot.img, recovery ZIP, or physical-device boot test.
- Touchscreen static wake-lifecycle patch validation #107 passed; it does not establish NVT/FT8719 hardware gesture functionality. FT5452 DT2W remains unimplemented.
- The current repository checkpoint and subsystem ledger are in [CONTINUATION_STATUS_2026-12-16_2340.md](../bringup/CONTINUATION_STATUS_2026-12-16_2340.md).

The earlier Build #311 measurements above are retained as historical measurements, not overwritten with unverified file hashes. Build #339 is the newest successful build artifact.


## Latest raw Image checkpoint — Build #367 (2026-12-17 01:45 UTC)

- Build #367: https://github.com/synarwars/SynThink-5.10/actions/runs/49951276837 (PASS).
- Patch Validation #134: https://github.com/synarwars/SynThink-5.10/actions/runs/49951276898 (PASS).
- Framework commit: `8b58e621c43e59c833cbb3d8374172b25276fcc0`.
- Diagnostic artifact ID `17070625808`; ZIP SHA-256 `0a86e3713ebbdd8f269e8a47b66cd6c172a6f808bf3cfad80fbb3a1eaaab2e76`.
- ARM64 `Image`, `vmlinux`, resolved config and the available Beryllium DTB were produced and checksum-verified.
- 313 compiler warnings, 0 errors; 707 built-in inventory entries and 0 loadable modules.
- The artifact is a diagnostic build bundle. It is not a boot.img, does not contain a recovery-flashable ZIP, and has not been boot-tested on a POCO F1.
- The selected ROM is Linux 4.9.337; exact boot header/ramdisk/AVB, board-specific DTB/DTBO, firmware and vendor interface reconciliation remains mandatory.
- Four Beryllium DTB variants remain deferred. Only one board target is compiled.
- Do not package or flash this raw Image until the target board/panel, boot-image contract and critical vendor dependencies have been reconciled.

See [Build #367 continuation](../bringup/CONTINUATION_STATUS_2026-12-17_0145.md) for the complete subsystem gate list.
