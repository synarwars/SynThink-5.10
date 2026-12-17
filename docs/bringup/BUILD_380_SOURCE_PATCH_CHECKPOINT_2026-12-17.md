# Build #380 source-patch checkpoint — 2026-12-17

## CI evidence

- Current source framework head at this checkpoint: `0fb850939ef9706a2b1b1eb34f376ee1114b3490`
- Patch Validation #148: **success**
  - https://github.com/synarwars/SynThink-5.10/actions/runs/49957767103
- Build #380: compiling at checkpoint time
  - https://github.com/synarwars/SynThink-5.10/actions/runs/49957767078

## Applied source changes

1. **blk-mq CSD alignment:** adapted upstream Linux commit `1139aeb1c521eb4a050920ce6c64c36c4f2a3ab7` to the exact Linux 5.10.3 source signatures. The async SMP API and its internal CSD helpers now accept `struct __call_single_data *`; `struct request` retains its original unaligned member/layout.
2. **Clang typecheck temporary:** backported the upstream zero-initialization approach for the unused `typeof(x) __dummy2` compile-time typecheck temporary. This targets the 238 Clang 24 diagnostic instances found in Build #367; it does not blanket-disable uninitialized warnings.
3. **Compiler-warning classification:** `audit-compiler-warnings.py` now separates const-qualified `typeof(x)` temporaries and const-member aggregate initialization from genuine uninitialized-state diagnostics.

## Validation boundary

Patch Validation #148 confirms all patches and source transforms apply cleanly to the pinned target source and the DTS/FTS/NVT/BakaSU checks pass. It does not compile the kernel, prove the ROM's 4.9 vendor ABI compatibility, or prove physical boot.

## Remaining source-level warning cleanup

- Build #367 still recorded 5 eager-evaluation boolean bitwise warnings in `of_touchscreen.c`, 3 signed one-bit accessory flag warnings, and 3 const-member aggregate initialization warnings. Narrow semantics-preserving cleanups are prepared for review; they must be built before claiming resolved.
- 55 unused-code warnings and 7 host OpenSSL deprecation warnings remain individually classified, not suppressed.
- `blk-mq` alignment warning must disappear in the fresh build after the API adaptation; verify the actual compiler log.

## Major bring-up gates still open

- KGSL/Adreno 630 integration and dependencies; current donor staging is not a working GPU driver.
- Production LZ4 v1.10.0 backport; current LZ4 audit is contract-only.
- Exact panel identity and physical NVT/FT5452/FT8719 DT2W validation; no unverified panel is selected by generic DTS.
- Camera/ISP/VIDC, charging/USB-PD/fuel gauge, vendor module ABI and Magisk/BakaSU runtime behavior.
- Exact boot image/DTB/ramdisk integration, recovery ZIP and physical POCO F1 boot testing.

A successful patch-validation run is not a successful kernel build or flash-ready release.
