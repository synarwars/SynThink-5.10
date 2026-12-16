# Build #185 source-stage verification report

Date: 2026-12-16

## Result

- GitHub Actions build: [#185](https://github.com/synarwars/SynThink-5.10/actions/runs/49695319280) — SUCCESS.
- Source audit: [#455](https://github.com/synarwars/SynThink-5.10/actions/runs/49695334474) — SUCCESS.
- Build source commit: `989c95c8638cc253c4beca6b6187a662f0bf8514`.
- Audit source commit: `9da8213fb3deaaca923988e4aac2ed751c909efe`.
- Pinned kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- Pinned BakaSU: `Baka-SU/BakaSU@239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb` (v4.2.0-rc3).

## Build evidence

The complete build job passed all steps: recursive submodule checkout, pinned source verification, host dependency installation, Neutron Clang/LLVM installation, toolchain verification, source-stage compilation, config/DTB verification, diagnostic collection and artifact upload.

The build log explicitly records:
- `CONFIG_EXT4_FS=y`
- `CONFIG_KSU=y`
- `CONFIG_KSU_MANUAL_HOOK=y`
- successful final `LD vmlinux`
- successful DTB output `sdm845-xiaomi-beryllium.dtb`
- `vmlinux` size: 324 MiB
- DTB size: 86 KiB
- final script message: `Source-stage build completed. Image.gz remains deferred.`

The uploaded artifact is `SynThink-5.10-beryllium-build-diagnostics`, artifact ID `16954165149`, size 150,095,875 bytes, SHA-256 `4bea7ce246e804157d1e742e311981dbc82fadf5d4bfcf34a9b972404069f050`. Artifact URL: https://github.com/synarwars/SynThink-5.10/actions/runs/49695319280/artifacts/16954165149

## What this proves

- The pinned Linux 5.10.3 source compiles to `vmlinux`.
- The selected Beryllium DTB compiles.
- The resolved configuration contains ext4 and BakaSU Manual Hook.
- The source-audit workflow independently passed its source completeness, BakaSU preparation, GPU/Android ABI, AnyKernel3 and script/manifest validation stages.

## What this does not prove

- No `Image.gz`, boot.img or flashable package was produced.
- No physical POCO F1 boot was performed.
- No live ext4 first-stage mount was tested on Arrosos13.
- No GPU/display, camera, modem, Wi-Fi, Bluetooth, FTS/NVT, thermal, charging or USB runtime function is proven.
- BakaSU manager/root grant and Magisk ramdisk compatibility were not runtime-tested.
- Build warnings in unrelated HID/ashmem objects were non-fatal; review only if a subsystem-specific regression is later observed.

## Next gate

Proceed with static boot-critical closure against the exact Arrosos13 ROM: board-selected FDT and reserved memory, UFS/ext4 first-stage path, vendor ABI, GPU/KGSL/SDE/ION provider graph, touch/panel variants, firmware and root/ramdisk requirements. Keep Image.gz deferred until those blockers have evidence-based dispositions. Never convert source/build success into a boot-pass claim.
