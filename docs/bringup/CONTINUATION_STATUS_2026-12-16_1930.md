# Continuation status — 2026-12-16 19:30 UTC

Repository: https://github.com/synarwars/SynThink-5.10  
Target: POCO F1 / Beryllium (SDM845), Linux 5.10, intended to run with the user's ROM whose current vendor/kernel baseline is Linux 4.9.337.  
Release target: one guarded TWRP/OrangeFox All-in-One recovery ZIP. `Image.gz` remains deferred.

## 1. Latest verified build and source intake

- Linux build #316: Actions run `49868607279`, job completed successfully.
- Patch validation #90: recorded successful.
- Source intake run #7: Actions run `49878151322`, job completed successfully.
- Build #316 artifact SHA-256: `18cce3e6fd9406399190d470039f1df75ff448babd126d85e66ee730fcd60571`.
- Build #316 outputs: ARM64 `Image`, `vmlinux`, kernel config, one MP v2.1 Beryllium DTB, module inventories and LZ4 caller inventory.
- Build #316 has 0 loadable `.ko` modules and 707 built-in inventory entries. The workflow success proves compilation and its static artifact gates only. It does not prove device boot or runtime subsystem functionality.
- Source intake verified the user-provided `hydra5.4.zip` and `rebaseexp.zip`, pinned Linux 5.10.3 target, Akedore NEO 5.4 donor, Qualcomm Linux 5.10 KGSL donor and Beryllium Linux 4.9.337 hardware reference.

## 2. BakaSU update supplied by the user

Compared `Baka-SU/BakaSU` base `1bb23a222b05` with head `8b98ae9133db`:
- Head is one commit ahead.
- Only changed file: `scripts/ksubot.py` (3 additions, 3 deletions).
- No kernel hook, Kconfig, kernel source, or integration change is included in this compare.
- User-supplied Actions run `47363854843` completed successfully. Its job matrix built manager/ksuinit components and KernelSU LKM targets including Android 12/13 Linux 5.10 variants. This is upstream project CI evidence, not proof of BakaSU root operation on Beryllium.

Decision:
- Keep the current pinned kernel integration at BakaSU v4.2.0-rc3 commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb` for now. The one-commit compare does not change the kernel code.
- Keep non-GKI `CONFIG_KSU_MANUAL_HOOK=y`; Tracepoint GKI2 hook and SUSFS remain disabled.
- Build #316 records successful compile/static checks for the pinned BakaSU subtree and manual-hook call sites. Root grant/revoke, manager detection, SELinux, module behavior, reboot and suspend/resume remain untested on the phone.
- Magisk ramdisk preservation is a separate path and is not runtime-validated. Do not promise simultaneous Magisk/BakaSU module-manager compatibility.

## 3. Touchscreen: actual integration state and blockers

### What is already in the build path

The current `.github/scripts/build-beryllium.sh` applies these patches before Kconfig/build:
- `0003-edt-ft5452-ft8719-compatible.patch`: adds EDT match data, I2C IDs and DT compatibles for FT5452/FT8719.
- `0004-edt-ft5x06-iovcc-regulator.patch`: adds optional IOVCC sequencing while preserving the existing VCC path.
- `0006-edt-ft8719-double-tap-wake.patch`: adds an opt-in FT8719-specific gesture path using the documented vendor register sequence and `wakeup-source`.
- `0001-nt36xxx-add-nt36672a-compatible.patch`: adds the NT36672A match/binding correction.
- `0005-nt36xxx-double-tap-wake.patch`: adds an opt-in NVT wake-gesture path for the NT36672A firmware protocol.

Build #316 compiled the selected EDT and NT36xxx objects as part of the built-in driver set. This is compile evidence only.

### What remains incomplete

- The ROM FDT's FocalTech node uses vendor compatible `focaltech,focal`, not `focaltech,ft8719` or `focaltech,ft5452`. The current generic EDT driver therefore does not bind to that ROM node. The build adds FT5452/FT8719 chip data but does not complete the ROM's vendor FTS binding.
- The ROM's active panel/controller identity is not conclusively established. The five FDTs include Tianma/Novatek and EBBG/FocalTech descriptors; they are not proof that both touch controllers are populated or should be enabled together.
- The current EDT patch covers FT8719 double-tap wake only. FT5452 gesture support is not implemented by the current patch set.
- An upstream FT5452 wake-gesture proposal exists as an RFC. It uses a separate gesture input device and DT event nodes; it is not an accepted stable interface and must be reviewed/adapted rather than blindly applied.
- The rebaseexp 4.9 archive contains a Xiaomi FocalTech MI driver with both FT5452 and FT8719 firmware upgrade units and gesture handling. It is about 8.7k lines and depends on legacy early-suspend, Xiaomi touch interfaces/notifiers and panel hooks. It is a donor reference, not a drop-in 5.10 driver.
- Akedore NEO 5.4 contains another Xiaomi FTS MI driver. It depends on Xiaomi DRM notifier support and its own vendor integration. It also is not a drop-in 5.10 driver.
- The current generic NVT driver asks for `vdd` and `vio` supplies and generic `reset` GPIO. The ROM's NVT node uses vendor `vddio`, `lab`, `ibb`, `novatek,reset-gpio`, `novatek,irq-gpio` and pinctrl conventions. The current compatible/gesture patches do not reconcile all these electrical and firmware contracts.
- NVT gesture support in the build path is an opt-in candidate for a specific NT36672A firmware protocol. It is not yet validated against the exact ROM firmware/config pair, IRQ wake routing or real suspend current.

### Gesture scope

- DT2W requires a verified controller firmware gesture mode, IRQ wake, event reporting and Android input/wakeup behavior. Keep disabled until tested on the actual panel.
- DT2S is normally a System UI/launcher action while the screen is awake; it should not be implemented by synthesizing KEY_POWER in a kernel touchscreen driver without a device-specific requirement and a safe event contract.
- FT5452, FT8719 and NVT gesture protocols are distinct. Do not share register sequences across chips.

## 4. LZ4 v1.11.1

- Upstream tag `v1.11.1` resolves to commit `aa4647f`.
- The standalone release fixes an LZ4HC stream-initialization behavior. It is not a drop-in replacement for Linux kernel `lib/lz4`.
- A kernel-specific series vendors upstream v1.11.1 with glue and consumer changes spanning boot decompression, zram, f2fs, erofs and stream allocation APIs. That series is based on linux-next, not this Linux 5.10.3 tree.
- Keep the existing kernel LZ4 implementation until a 5.10-specific, dependency-complete backport is reviewed and passes boot decompression, zram, f2fs/erofs and malformed-input regression tests. The build currently records all LZ4 call sites for that work.

## 5. Remaining subsystem gates

| Area | Current evidence | Remaining work before release |
|---|---|---|
| Boot/ROM 4.9 compatibility | Boot image, ramdisk, command line and five ROM FDT goldens inventoried | Reconcile all vendor module/HAL ABI requirements, init/fstab, AVB, reserved memory and bootloader board selection |
| DTB | MP v2.1 only is built and identity-checked | Port real SoC/board/pinctrl/reserved-memory deltas and build/semantically compare all five variants |
| GPU | DRM/MSM config/build present | Complete KGSL/Adreno 630 + GMU, firmware, IOMMU/SMMU, ION/DMA-BUF and legacy vendor ioctl ABI |
| Display | One Tianma panel path configured | Complete four ROM panel descriptors and matching panel/touch power sequencing |
| Touch | EDT/NVT compile paths present | Bind correct physical panel/controller, complete FTS vendor contract, NVT power/firmware contract and validate DT2W |
| Camera/video | Not complete | Camera v2, VFE/CSID/CSIPHY/CCI/sensors, VIDC/VENUS/CVP and firmware/HAL interfaces |
| CPU/performance | CPUFreq/CPUIdle/cgroups/UCLAMP config present | Validate OPP/DVFS, thermal throttling, scheduler behavior and frame-time benchmarks |
| Memory/stutter | PSI, memcg, ZRAM/ZSMALLOC, swap and BFQ interfaces compiled | Preserve ROM LMKD behavior; measure reclaim, zram writeback, latency, app reloads and sustained frame pacing |
| Thermal | TSENS and PM8998 ADC/temp-alarm objects built | Validate complete trips, GPU/charger cooling and heat soak on each board variant |
| USB/charging | DWC3 Qualcomm glue and Type-C framework config present | Complete role switching, MTP/ADB/OTG, USB-PD PHY, SMB2, fuel gauge, QNOVO and charge safety |
| Root | BakaSU Manual Hook compile/static gate passed | Runtime root tests; separate Magisk ramdisk round-trip and runtime test |
| Packaging | No flashable archive | Build guarded single AnyKernel3/recovery ZIP with device/partition checks, backup, rollback, uninstall and checksums |
| Device tests | None performed | Physical POCO F1 cold boot, reboot, touch, display, GPU, camera, storage, charging, USB, suspend/resume and long-soak |

## 6. Execution decision

Do not create a cosmetic five-DTB set or map the ROM's `focaltech,focal` node to EDT by compatible string alone. Do not enable both touch controllers on the same panel without hardware evidence. Do not replace kernel LZ4 with standalone userspace sources.

The next safe implementation sequence is:
1. Port the ROM-matched FocalTech MI driver into a 5.10-compatible driver layer, remove/replace early-suspend and Xiaomi-only notifier dependencies, and preserve FT5452/FT8719 firmware handling. Build it disabled until panel identity is resolved.
2. Port the matching Novatek vendor power/reset/firmware behavior and gesture path against the 5.10 PM model; reconcile vddio/LAB/IBB rails and exact firmware names.
3. Port KGSL/Adreno 630 from the pinned Linux 5.10 donor and resolve all 5.10 APIs/dependencies before enabling it.
4. Port camera/ISP/VIDC and SMB2/fuel-gauge/USB-PD as coherent vendor stacks, not isolated files.
5. Port real board-specific DTS content for all five ROM FDT variants and assert semantic parity.
6. Rebuild from clean source; audit warnings, built-in/module inventory, firmware and ABI.
7. Create the one recovery ZIP only after the source/build gates pass; label it test-only until actual device boot and hardware tests pass.

**Release status: NOT FLASH-READY.** Build #316 is a successful diagnostic compile, not a complete hardware kernel. No flashable ZIP is claimed by this checkpoint.
