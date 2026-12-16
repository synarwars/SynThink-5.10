# Continuation checkpoint — Build #339 and touch wake CI verified

Updated: 2026-12-16 23:40 UTC  
Branch: `main`

## Verified CI

- Kernel Build #339: **success** — https://github.com/synarwars/SynThink-5.10/actions/runs/49930819156
- Beryllium patch validation #107: **success** — https://github.com/synarwars/SynThink-5.10/actions/runs/49930830835
- Patch validation #106 was cancelled by the newer serialized run #107; it is superseded, not a source failure.
- Build artifact: `SynThink-5.10-beryllium-build-diagnostics`, artifact ID `17061810710`, SHA-256 `2cbea6d8e40e94b50e004c3b3245a3c0451ba88070d0660f7d0111d6d277c2d9`.

## Build outputs and limits

Artifact `17061810710` was downloaded and inspected. Its archive SHA-256 is `2cbea6d8e40e94b50e004c3b3245a3c0451ba88070d0660f7d0111d6d277c2d9`; the embedded kernel source commit is `8675b51ec28a3feafed4e230dd9f62f11b3d8903`. `Image` is an AArch64 boot executable and `vmlinux` is AArch64 ELF. The DTB identity is board-id `[45 0]`, msm-id `[141 20001]` (the artifact audit is authoritative; an earlier checkpoint tuple was incorrect and is corrected here).

- ARM64 uncompressed `Image`, `vmlinux`, config, MP v2.1 Beryllium DTB, module inventories, LZ4 callsite inventory, KGSL dependency audit and compiler warning audit were produced and checksummed.
- `Image.gz` is still deferred.
- Loadable modules: **0**; built-in inventory entries: **707**.
- Available Beryllium DTB identity checks: **1 passed** (MP v2.1, board-id `[45 0]`, msm-id `[141 20001]`); **4 board variants remain deferred**.
- Compiler inventory: **313 warnings, 0 errors**. This is not a clean-warning build; warnings still require triage.
- Build success proves compilation and output integrity only. It does not prove Android boot, vendor-module ABI compatibility, device hardware operation, thermal stability, suspend current, or charging behavior.

## Touchscreen wake status

The patch validator now applies the pinned Linux 5.10.3 compatibility patch set and passes the static wake-lifecycle audit for NVT and EDT/FT8719. The audit checks source-level suspend/resume/IRQ wake handling and event reporting only. It is not hardware validation. FT5452 DT2W remains unimplemented; DT2S remains an Android userspace/UI behavior. Do not enable both controller nodes on a single physical panel without identifying the actual panel/controller and matching DT.

## Subsystem ledger

| Area | Current verified state | Remaining work |
|---|---|---|
| Kernel core/build | Build #339 success; ARM64 Image and vmlinux generated | Image.gz; warning triage; boot-image integration and device boot |
| Linux 4.9 ROM target | ArrowOS 13 boot/vendor baseline documented | Audit exact vendor modules, ramdisk, cmdline, DTB/DTBO and firmware; replace/rebuild 4.9-only modules |
| Root | BakaSU v4.2.0-rc3 source compiles in kernel build | Runtime grant/revoke, manager app, Magisk coexistence/ramdisk and recovery tests |
| GPU/KGSL | rebaseexp donor staged and dependency audit retained; KGSL disabled | Resolve ION/DMA-BUF and 12 external dependencies; reconcile SMMU/GMU/DT/clock/regulator/interconnect/LLCC/firmware; avoid DRM/KGSL double ownership |
| Touch NVT | NT36672A match and guarded wake patch compile; static audit passes | Confirm exact panel, firmware protocol, IRQ wiring/polarity, DT and physical DT2W/suspend-current tests |
| Touch FTS | FT5452/FT8719 match data; FT8719 guarded wake patch compile; static audit passes | FT5452 gesture implementation; physical FT8719 test; identify actual panel |
| Display/camera/ISP/VIDC | Not certified by current build | Device-specific port and runtime validation |
| CPU/memory/thermal/stutter | Core build only | Validate governors, schedutil/uclamp, LMK/PSI, zRAM/writeback, thermal zones/trips, suspend and measured latency |
| USB/transfer/charging | Not certified by current build | USB role/PHY, UFS, charger/PMIC/fuel-gauge/PD integration and charge safety tests |
| LZ4 v1.11.1 | Callsite inventory exists; no standalone userspace release replacement | Evaluate kernel API-compatible backport selectively; preserve kernel LZ4 interfaces and on-disk/boot compatibility |
| Flashable package | Not produced | Requires validated boot image inputs, ramdisk handling, DTB/DTBO selection, install/rollback safeguards and package tests |

## Release gate

No recovery-flashable ZIP is published from this build. No POCO F1 boot test has been performed. Do not flash this diagnostic artifact as a boot image. The target remains ArrowOS 13 with a Linux 4.9-based vendor/userspace, but 5.10 cannot assume the 4.9 vendor module ABI.

## Workspace

GitHub source, CI and audit ledger are updated. A full persistent local kernel checkout is not available in this session, so no separate local working directory has been synchronized.


## Follow-up review — FT5452 wake design

- Added `docs/bringup/FT5452_GESTURE_RFC_REVIEW_2026-12-16.md` in commit
  `e61d26a5c144af530fd6022ee9cbc3fba4ae86ee`.
- Reviewed the November 2026 upstream FT5452 RFC against the pinned 5.10.3 EDT driver.
  The RFC's separate gesture input device, DT event children and mask-based gesture
  protocol are useful design references, but the newer regmap/PM code is not a drop-in
  for this target's I2C helpers and PM implementation.
- FT5452 DT2W remains explicitly **not implemented**. The FT8719 vendor register path
  remains isolated; do not reuse it for FT5452.
- No Beryllium controller identity is confirmed, so no FTS/NVT panel node was enabled.
- README index link for the RFC review added in commit
  `7685f9ac66eaf9bf40e971a5bd4e2fc046efe601`.


## Safety correction — generic DTS gesture wake opt-in

- Commit `95c0bb05a3fffcbd8b26b585436a3f542daa3633` removes automatic insertion
  of `wakeup-source;` into the generic Beryllium NVT node.
- The ROM audit identifies multiple alternative panel/touch-controller contracts.
  Until the handset's actual panel/controller and wiring are confirmed, the generic
  MP v2.1 DTS must not arm an unverified touchscreen as a suspend wake source.
- Build now fails if the generic DTS unexpectedly contains `wakeup-source;`.
  A verified panel-specific DTS overlay may opt in later after its rails, reset,
  IRQ and firmware contract are confirmed.
- This is a fail-closed safety correction; it does not add or claim working DT2W.


## Follow-up review — LZ4 v1.11.1 kernel integration

- Added `docs/bringup/LZ4_V1.11.1_KERNEL_BACKPORT_REVIEW_2026-12-16.md`
  in commit `23222e0c17ab026beb2bb1e793c374e133d7aee1`.
- Reviewed the upstream 18-patch Linux integration series. It requires coordinated
  kernel API, zram/f2fs caller, and pre-boot decompressor changes; copying standalone
  v1.11.1 files is not a safe upgrade.
- No LZ4 production source was changed. The kernel remains on its existing implementation
  until a complete Linux 5.10 adaptation and regression suite are available.


## Follow-up review — LZ4 v1.10.0 candidate

- Added `docs/bringup/LZ4_V1.10.0_KERNEL_BACKPORT_REVIEW_2026-12-17.md`
  in commit `9a03c152378fd8fa273e68a9786f0e72657f307f`; README index updated in
  `201b2724322ce7e0006cbb48d16be67e4902f483`.
- The requested release URL resolves to the official upstream `v1.10.0` tag.
- Compared its upstream public headers against the Linux 5.10 kernel LZ4 API.
  Upstream uses opaque stream types in its normal API, while the kernel exposes
  concrete kernel stream layouts and work-memory sizing. The boot decompressor
  also has a separate freestanding build path.
- A direct replacement of kernel LZ4 sources/headers is rejected. A controlled
  Linux 5.10 API-preserving port experiment is the next valid route.
- No production LZ4 code has changed; no performance or boot improvement is
  claimed. Existing call-site inventory remains reconnaissance only.
- Kernel Build #340 (`49935678282`) remains in progress at the last check;
  patch validation #108 passed. This documentation-only LZ4 review does not
  alter the build's source inputs.
