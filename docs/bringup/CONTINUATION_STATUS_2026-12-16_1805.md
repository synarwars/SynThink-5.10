# SynThink-5.10 continuation status and engineering ledger

Updated: 2026-12-16 18:05 UTC  
Repository: https://github.com/synarwars/SynThink-5.10  
Target: POCO F1 (beryllium), ArrowOS 13 userspace/vendor built around Linux 4.9.337; kernel target Linux 5.10.

## Evidence-backed build baseline

- Current repository `main` at start of this update: `f3f043d29a42a869170fcd35d130d104ebb45ace`.
- Latest completed kernel build: [Build #311](https://github.com/synarwars/SynThink-5.10/actions/runs/49842839718), framework commit `84a13b6ec7b7d22a6c44b5cf9c06a553202e06df`, exact external Linux source commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Build #311 completed all build, output/config, FDT identity, checksum and artifact-upload steps.
- Latest compatibility patch application check: [run #87](https://github.com/synarwars/SynThink-5.10/actions/runs/49852915511), commit `8795db9604e949369c2cf3c62aa662a3c1f5ae05`, successful. It validates patch application and static source contracts, not hardware behavior.
- CI diagnostic artifact: [artifact #17020883006](https://github.com/synarwars/SynThink-5.10/actions/runs/49842839718/artifacts/17020883006), ZIP SHA-256 `2af5fe84454c5afab63b2e8687ab295ca48db4ceef383db8ee17ec0c6e6ba102`.
- Raw ARM64 `Image`: 60,293,632 bytes, SHA-256 `cdeb4863ed7864aa669d1dd99ae23a010bba8ff215534b02d0a0d96ac0545a6d`.
- Compiled MP v2.1 DTB: 87,880 bytes, SHA-256 `319bc69f6299ec3a7f58dcd8c59ef26676ae6da18358d216c7d3f9dfc0beb0eb`.
- Resolved kernel config: 177,667 bytes, SHA-256 `fce03eed526e985231ffbdb1ed0a7543614298f0de65c5a66f8765b240613583`.
- 707 built-in inventory entries; zero loadable `.ko` modules. This is a fully built-in configuration, not a claim that every vendor driver exists.
- `Image.gz` was not built, as requested.

## What Build #311 actually verifies

- ARM64 Linux 5.10.3 `vmlinux` and uncompressed `Image` compile/link.
- One Beryllium MP v2.1 DTB compiles and has expected FDT/board identity.
- Resolved config includes ZRAM/ZSMALLOC/SWAP and ZRAM writeback interface, UFS/ICE, Android Binder/BinderFS/Ashmem/SELinux, PSI/memcg/cgroups/cpusets/UCLAMP, Qualcomm TSENS and PM8998 SPMI ADC/temp alarm, Qualcomm DWC3 glue, DRM/MSM and CPUFreq HW.
- The build applies the pinned BakaSU v4.2.0-rc3 source commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`, selects Manual Hook, and compiles the BakaSU kernel subtree. The manual hook call-site transformation is staged and BakaSU Kbuild hook checks pass during build.
- NVT and EDT touchscreen source files are compiled. CI static checks confirm FT5452/FT8719 compatible entries, IOVCC regulator path, NVT wake gesture markers and FT8719 gesture markers.
- Built-in inventory explicitly includes NT36xxx, EDT FT5x06, Qualcomm SPMI temp alarm, SPMI ADC5 and DWC3 Qualcomm glue.

These are compile/config/static checks only. There is no physical-device boot or hardware runtime test.

## User boot-image references — retained as metadata

The repository records the two previously supplied binary inputs in [BOOT_IMAGE_INPUTS](../bringup/BOOT_IMAGE_INPUTS_2026-12-16.md) and [BOOT_IMAGE_COMPARISON](../bringup/BOOT_IMAGE_COMPARISON_2026-12-16.md). Do not publish the private binaries to this public repository.

| Input | Size | SHA-256 |
|---|---:|---|
| Stock `boot.img` | 67,092,480 bytes | `40aa0fc9aa015793eddc6153b32794bdc88004ea3b2507cfe40971d68c7c8682` |
| Working `boot-working.img` | 67,108,864 bytes | `bd84ae7f6386f6cfc18e47e00372d9398cfd71b9227c536a950e04ebfcddc2df` |

The working image is Linux 4.9.337 and carries five Beryllium FDT variants: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1. The current Linux 5.10 build emits only MP v2.1. The five ROM golden FDT hashes and identity tuples are documented, but their extracted binary blobs and the two original boot image binaries are not mounted in the present local runtime. Do not claim they are present in the local directory or rebuild them from their hashes.

## Subsystem implementation status

| Area | Current source/build evidence | Remaining gap / release gate |
|---|---|---|
| Beryllium DTBs | One MP v2.1 target builds | Port five real board wrappers and revision-specific semantics; never relabel one DTB as five |
| Root — BakaSU | v4.2.0-rc3 pinned and compiled; Manual Hook static checks pass | Manager detection, root grant/revoke, SELinux, reboot, suspend/resume on device |
| Root — Magisk | Android ramdisk prerequisites exist; boot image v1 metadata recorded | Verified unpack/repack, preserve working ramdisk, AVB/vbmeta and Magisk runtime |
| NVT | NT36672A compatible correction and vendor-style DT2W patch compile | Vendor rails/IRQ/reset naming, firmware availability, probe/ESD/resume and actual wake test |
| FTS FT8719 | EDT match data, optional IOVCC and FT8719-specific DT2W path compile | Full EBBG panel/controller/power/firmware validation and physical wake test |
| FTS FT5452 | Five-contact match data compiles | No FT5452 DT2W implementation; November 2026 RFC requires a careful 5.10 backport |
| DT2S | Not a kernel feature in this work | Android input/display policy or userspace gesture service must consume a suitable event |
| Display/panels | Tianma NT36672A panel target present | Other ROM panel alternatives (Tianma RM69299, EBBG FT8716, EBBG FT8719), DSI timing, backlight, regulators and selection not ported |
| GPU | DRM/MSM A6xx/GMU source present | Legacy vendor KGSL ABI is absent; DRM/MSM is not a KGSL substitute. Adreno 630 acceleration remains blocked |
| Camera/video | No complete vendor camera stack in current 5.10 build | camera_v2, VIDC, ISP/CSIPHY/CCI, firmware and userspace ABI port |
| CPU | CPUFreq HW, scheduler/cgroups/UCLAMP config gates | Validate OPPs, cpuidle, vendor schedtune compatibility, DVFS and stability |
| Memory/stutter | PSI, memcg, cgroups, cpusets, UCLAMP, ZRAM, BFQ and writeback interface | MGLRU absent; LMKD policy, schedtune and runtime latency/pressure tests |
| Thermal | TSENS + PM8998 SPMI ADC/temp alarm drivers built-in | GPU cooling, charger thermal paths, trip maps and real thermal soak |
| USB/data | DWC3 Qualcomm glue, configfs and Type-C config built | Device role/OTG/data transfer and suspend/resume validation |
| Charging/battery | PMIC ADC/thermal only | QPNP FG Gen3, SMB2, SMB1355 slave charger, QNOVO, USB-PD PHY and battery-data port absent |
| UFS/encryption | UFS/ICE, dm-crypt, dm-verity, FBE config gates pass | Real encrypted /data mount and boot-chain validation |
| LZ4 | Existing Linux 5.10 fork compiles | Upstream v1.11.1 not integrated; complete kernel vendoring/API adaptation and regression tests required |

## LZ4 v1.11.1 decision

The user-requested upstream release is pinned as `lz4/lz4 v1.11.1`, tag commit `aa4647f`. A kernel-specific upstream vendoring series (v3/v4) is available as a technical reference. It is not safe to replace `lib/lz4` with the userspace repository or cherry-pick the newer linux-next series wholesale into this 5.10.3 base. The import changes kernel wrappers/API, boot decompressor, ZRAM/F2FS workspace sizing and tests. The existing production build remains on its current kernel LZ4 until an isolated 5.10-compatible backport passes boot decompression, ZRAM/F2FS, malformed-input, dirty HC reset and ARM64 tests. No LZ4 upgrade is claimed.

## Important build warning debt

The Build #311 log contains approximately 312 Clang warning lines across roughly 80 distinct warning forms. The most frequent is `-Wdefault-const-init-var-unsafe` (197 occurrences, `include/net/ip6_fib.h` field `f6i->expires`). The build also reports host glibc 2.35 below the toolchain's stated 2.43 minimum and OpenSSL 3 deprecated API warnings in host tools. These did not fail the build but must be triaged; do not globally suppress them.

## Work order before release

1. Obtain/restore the two recorded boot image binaries and extracted golden FDT blobs into the private working directory, verify their recorded SHA-256 before use.
2. Port all five Beryllium board DTS wrappers and compare complete FDT semantics (reserved memory, XBL/QSEE/modem/ADSP/camera/GPU, splash, ramoops, CMA, regulators, pinctrl, touch and panel).
3. Port the actual 4.9 vendor driver contracts: KGSL/GMU first, display/panel and touchscreen power/firmware, camera_v2/VIDC, charger/fuel-gauge/SMB2/SMB1355/QNOVO/USB-PD, thermal and scheduler ABI.
4. Complete the FT5452 gesture design only after confirming controller/firmware; implement DT2S in Android userspace, not as a fake kernel wake function.
5. Backport LZ4 v1.11.1 using the kernel vendoring series as a guide, with 5.10 API adaptation and complete regression coverage.
6. Complete BakaSU and Magisk runtime/ramdisk/AVB validation independently.
7. Review stable 5.10.y changes individually; current merge audit reports 63 conflicts, so no bulk merge.
8. Run fresh current-HEAD build, static/source audits, boot image unpack/repack round trip, and physical Beryllium tests (boot, encrypted storage, display/touch, GPU, camera, USB/OTG/data, charging, thermal, suspend/resume, root and long soak).
9. Only after all source work and final audit pass, create `Image.gz` and one guarded TWRP/OrangeFox All-in-One ZIP.

## Packaging policy

No `Image.gz`, Android `boot.img` or flashable ZIP is produced by this checkpoint. The current raw `Image` is not release-ready. Never claim bug-free or all-features-supported without physical tests.


## LZ4 inventory pipeline validation update — 2026-12-16 17:45 UTC

- Patch-check #88 (run `49862557910`) passed after the new inventory script was added.
- Patch-check #89 (run `49862571746`) passed after the build script began generating the inventory.
- The inventory script also passed a local shell syntax check and a minimal Git-repository fixture test, including the excluded `lib/lz4` implementation path and external ZRAM call-site capture.
- Full build #312 (`49862557862`), #313 (`49862571724`) and #314 (`49862588807`) were still in progress at this checkpoint. #314 is the relevant run that includes the final build script and workflow artifact verification. Do not claim the inventory is archived until #314 or a later run passes and its artifact is inspected.
