# Source intake and compatibility checkpoint — 2026-12-16

## Correct source roles

- **Target:** `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`, Linux 5.10.3, Beryllium defconfig.
- **4.9 boot-compatibility reference:** user-supplied `rebaseexp.zip`. Use this to understand the ROM/vendor 4.9 contract and hardware-specific implementation. It is not a drop-in Linux 5.10 source tree.
- **Additional reference:** user-supplied `hydra5.4.zip`. Compare its alternative implementation; do not assume 5.4 ABI/driver code can be copied directly into 5.10.
- **Akedore NEO:** `https://github.com/umrsrn1318/akedore-neo`, commit `435c610eeec8938f69134a63e7723fdb9c8fe6ed`, Linux 5.4.302. This is an additional POCO F1 donor/reference, not proof of compatibility with the target 4.9 ROM. Its README explicitly distinguishes 5.4-vendor ROMs and refuses 4.9 ROM flashing.
- **5.10 Qualcomm driver donor:** `facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`, Linux 5.10.246 selected Qualcomm KGSL, thermal, power, media and GPU trace sources.
- **Beryllium 4.9 device reference:** `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`, Linux 4.9.337 selected KGSL, touch, DTS, power, thermal, USB and camera sources.

## User-provided archives

- `hydra5.4.zip`: SHA-256 `b8304d5120cc5b939c85463638234161bd9f0748a0a30fb7c996906f99dbdc0d`.
- `rebaseexp.zip`: SHA-256 `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`.
- Both archives passed ZIP integrity validation. They are not duplicates: each has 306 paths absent from the other and 306 changed/alternative paths.
- Both include a 105-file `gpu-msm/` KGSL/Adreno source snapshot plus SDM845 device, display/DSI, camera, thermal, USB and touch materials.
- `rebaseexp` includes the FT5452/FT8719 upgrade/rebase touchscreen sources. Treat this as the first device-contract reference, then review API and DTS differences before porting.

## Reproducible intake result

- Workflow: [source intake run #7](https://github.com/synarwars/SynThink-5.10/actions/runs/49878151322) — **success**, all seven job steps completed.
- Artifact ID: `17035454094`; artifact name reported by GitHub: `complete-source-intake-linux-5.10`.
- Artifact SHA-256 digest reported by GitHub: `68259f893b4f3e496aa569faec0c1942f8706c818d72d02917e75b6750066292`.
- The workflow now fetches and pins the Linux 5.10 target, Akedore NEO, the selected Linux 5.10 Qualcomm driver donor and the Beryllium Linux 4.9 reference; it also verifies both user archives and publishes one reproducible source-intake artifact.
- No user re-upload is needed.

## Current build evidence

- Linux 5.10 build #316: [GitHub Actions](https://github.com/synarwars/SynThink-5.10/actions/runs/49868607279) — **success**.
- Build #316 produces an uncompressed ARM64 `Image`, `vmlinux`, one MP v2.1 DTB, configuration and diagnostics. It does **not** produce `Image.gz`, a boot image or a flashable ZIP.
- The previous diagnostic showed zero loadable `.ko` modules and a single built-in inventory. `CONFIG_MODULES=y` alone is not evidence that vendor modules are ABI-compatible.
- A successful compile is not a successful Android boot and does not prove 4.9 vendor ABI compatibility.

## Required integration gates — kept open until evidence exists

1. **ROM/boot contract:** preserve Android boot header v1, ramdisk/init/fstab, AVB/vbmeta handling, cmdline and recovery expectations. The target ROM is Linux 4.9.337; never replace its ramdisk or AVB metadata blindly.
2. **Five board FDT variants:** current build selection covers MP v2.1 only. Port and validate P0 v2, P0 v2.1, P1 v2.1 and P2 v2.1 with real semantic comparisons; do not duplicate MP content under different board IDs.
3. **Display/touch:** resolve the actual panel and touchscreen variant. NT36672A and FT8719 need correct vendor DT property translation, power/reset/IRQ/pinctrl, firmware, suspend/resume and gesture behavior. A compatible string or match-data addition is not a complete driver port.
4. **GPU:** integrate one coherent SDM845 Adreno 630 stack. The existing DRM MSM presence does not replace the vendor KGSL core/GMU interface required by the ROM. Port from the 4.9/rebaseexp and 5.10 Qualcomm donor sources with explicit API review; do not enable conflicting DRM/KGSL paths together.
5. **Camera/media:** port and validate the SDM845 camera_v2/CSIPHY/CSID/VFE and VIDC paths required by the vendor HAL, including sensors, clocks, regulators, firmware and device-tree graph. Generic CAMSS presence is not proof of SDM845 camera compatibility.
6. **Power/thermal/USB/storage:** validate charger/fuel gauge/USB-PD, DWC3/DBM/MTP, UFS, fscrypt/ICE, dm-crypt/verity/AVB, TSENS, cpufreq/devfreq and suspend/resume against the ROM's actual userspace contract.
7. **Root:** validate Magisk ramdisk compatibility separately from BakaSU non-GKI Manual Hook. Do not enable competing root implementations or claim coexistence until syscall/compat hooks, build checks and runtime grant/revoke tests pass. SUSFS remains separate until a compatible non-GKI port is verified.
8. **Performance/stability:** retain the ROM's PSI/memcg/LMKD/ZRAM/BFQ baseline first. Benchmark frame pacing, memory pressure, storage latency, thermal throttling, idle drain and long suspend/resume before adding scheduler/reclaim tweaks.
9. **Release gate:** only after structural checks, all build gates and device tests pass should the project generate `Image.gz`, then exactly one guarded TWRP/OrangeFox All-in-One ZIP. A physical POCO F1 test remains mandatory before calling it bootable or safe to flash.

## Explicitly deferred

- `Image.gz` generation.
- Boot image construction and recovery ZIP packaging.
- Any claim of boot success, zero bugs, full hardware support, or Magisk/BakaSU coexistence without actual device test evidence.
