# SynThink 5.10 — Boot compatibility and subsystem gate matrix

Date: 2026-12-16
Target: POCO F1 (Beryllium), Linux 5.10.3 kernel with Arrosos13 Android 13 userspace/vendor baseline based on Linux 4.9.337.
Build artifact policy: `Image.gz` deliberately deferred.

This is an acceptance ledger, not a claim that every subsystem is implemented. A successful compile or source audit does not prove runtime functionality.

## Status legend

- **PASS (static/build):** only the exact static or compile gate listed has passed.
- **BLOCKED:** a known contract/dependency gap prevents safe enablement.
- **PENDING DEVICE:** source/build may exist, but physical probe/function has not been tested.
- **NOT TESTED:** no valid device/runtime evidence is available.

## Current verified baseline

| Area | Current evidence | Status |
|---|---|---|
| Full source checkout | Source Audit #617 validates pinned source trees and manifests | PASS (static) |
| Kernel compile | Build #219 compiles `vmlinux` and Beryllium DTB | PASS (build only) |
| Beryllium DTB | Generated DTB structural audit completed; no FTS-compatible node found | PASS (audit), FTS BLOCKED |
| NVT E10 | Generic NT36xxx path differs from vendor E10 OF/power/firmware/gesture contract | BLOCKED |
| FT8719 / FT5452 | No selected FTS node in generated DTB; vendor protocol/firmware/power not integrated | BLOCKED |
| BakaSU | v4.2.0-rc3 Manual Hook source preparation passes Source Audit #617 | PASS (static only); runtime NOT TESTED |
| Magisk | Boot ramdisk/install/runtime path not tested | NOT TESTED |
| LZ4 | v1.11.1 userspace CLI audit exists; kernel in-tree codec remains separate | PENDING kernel audit/device |
| Physical boot | No exact POCO F1 + Arrosos13 boot evidence | NOT TESTED |

## Subsystem gates

| Subsystem | Compatibility contract to close | Minimum acceptance evidence | Current state |
|---|---|---|---|
| Boot chain / vendor 4.9 | Exact boot image header, appended DTB/DTBO selection, cmdline, fstab, first-stage init, kernel modules, vendor ABI and rollback | Boot exact ROM build, mount /data and /system, reach Android userspace, collect early boot logs | BLOCKED / NOT TESTED |
| Device tree / reserved memory | Actual live FDT, board revision, XBL/TZ/QSEE/modem/ADSP/CDSP/RMTFS/splash/ramoops/CMA ownership | Compare bootloader-selected FDT and memory map; validate no overlaps and correct reserved-memory nodes | BLOCKED |
| Touch NVT | `novatek,NVT-ts`, I2C SE14 address 0x62, GPIO31 IRQ, GPIO32 reset, vddio/LAB/IBB, E10 firmware revision and gesture protocol | Dedicated 5.10-native driver, managed resources, packet validation, balanced IRQ wake, probe + touch + repeated suspend/wake tests | BLOCKED; priority 100% |
| Touch FT8719 | Exact EBBG panel variant, `focaltech,ft8719`, GPIO/rail contract, vendor firmware/pramboot and gesture implementation | Separate mutually exclusive DTS variant, driver build, firmware validation, touch + suspend/wake hardware tests | BLOCKED; priority 60% |
| Touch FT5452 | Exact panel/board match, `focaltech,ft5452`, controller capabilities and vendor firmware/gesture protocol | Separate compatible path, packet/coordinate validation, touch + suspend/wake hardware tests | BLOCKED; priority 40% |
| DT2W / DT2S | DT2W controller wake gesture; DT2S Android input/display policy; no direct DSI blanking or unsafe panel rail control in touch driver | Verify wake event delivery, screen state transition, suspend current and repeated cycles | NOT TESTED |
| GPU / KGSL | Adreno 630 KGSL, GMU/HFI, AOSS/QMP ownership, clocks, regulators, OPP/devfreq, firmware/PAS/MDT, SMMU and DMA-BUF | Resolve provider dependency graph, compile driver, load firmware, GPU render/stress, suspend/resume and thermal tests | BLOCKED |
| Graphics ABI / ION | Exact legacy ION ioctl values/layouts, allocation/import flags, secure heap and SCM assignment; DMA-BUF compatibility | Compare ROM gralloc/HWC userspace ABI and run allocation/import/render tests | BLOCKED |
| Display / DPU / SDE / DSI | One coherent display ownership model, panel bridge/DSI, DPU resources, backlight, DRM/HWC ABI and notifier lifecycle | Panel init, modeset, brightness, blank/unblank, rotation and sustained UI tests | BLOCKED |
| CPU / scheduler | CPU topology, cpufreq policy, OPP/regulators, idle states, scheduler tunables and thermal constraints | Frequency transitions, load/latency benchmark, frame-time and stutter measurements | PENDING DEVICE |
| Memory management | CMA/reserved memory, DMA heaps, reclaim, memcg, PSI, swap/zRAM, low-memory policy and page allocator behavior | Stress allocation, memory pressure, reclaim/OOM, app switching and long-run tests | PENDING DEVICE |
| LZ4 / zRAM | Kernel in-tree LZ4 API/codec must remain compatible with kernel zram and existing images; userspace LZ4 release is not a drop-in kernel update | Kernel codec self-tests, zram compress/decompress interoperability, swap stress and regression | PENDING kernel audit |
| Thermal / TSENS | Sensor calibration, thermal zones, trips, cooling maps, CPU/GPU throttling, PMIC thermal and charger interactions | Validate sensor readings, trip response, throttle/recovery and sustained thermal stress | BLOCKED |
| Charging / battery | PMIC charger, gauge, USB input current, thermal limits, battery properties and vendor power-supply ABI | Charge/discharge, current limits, temperature, battery reporting and suspend charging tests | BLOCKED |
| USB / Type-C / transfer | DWC3, QMP PHY, PMIC Type-C/role-switch, OTG, gadget, host and UFS/USB data paths | Host/device enumeration, MTP/ADB, OTG storage, reconnect, role swap and charging tests | BLOCKED |
| Camera / ISP | Sensor drivers, CCI, CSIPHY/CSID, ISP/ICP, firmware, clocks, regulators, GPIO and camera HAL ABI | Rear/front camera open, preview, capture, video, flash/focus and repeated camera lifecycle tests | BLOCKED |
| Audio / media | Codec, DSP/ADSP, routing, mixer controls, audio HAL and media accelerators | Speaker, earpiece, mic, headset, BT audio, call, recording and media playback | PENDING |
| Sensors | Sensor hub/SSC, IIO/input, accelerometer, gyro, proximity, light, compass and calibration | Sensor enumeration, accuracy, wake events and suspend behavior | PENDING |
| Root BakaSU | BakaSU v4.2.0-rc3 Manual Hook, init/service, manager signature and policy | Manager detects kernel, su grant/revoke, modules, reboot and SELinux audit on device | PASS (source prep); runtime NOT TESTED |
| Root Magisk | Boot ramdisk patching, init ordering, sepolicy, vbmeta/AVB and module compatibility | Install/restore exact boot image, root grant, module lifecycle and OTA/recovery rollback | NOT TESTED |
| Stability / stutter | IRQ/workqueue lock ordering, memory pressure, thermal throttling, storage latency and frame pacing | Boot loops, 24h soak, repeated sleep/wake, app/game frame-time and logcat/dmesg regression | NOT TESTED |

## Required safety rules

1. Do not enable NVT and FTS nodes simultaneously where GPIO31/GPIO32 or power rails are shared. Determine actual LCD/touch variant first.
2. Do not flash touch firmware until exact controller revision, project ID, checksum, provenance and rollback are verified. Keep automatic firmware update disabled during initial driver bring-up.
3. Do not stub QMP, IOMMU/SMMU, secure memory/SCM, clocks, regulators, firmware loading or thermal callbacks merely to obtain a successful link.
4. Do not replace Linux 5.10's kernel LZ4 codec with userspace LZ4 sources without a kernel API/ABI and zram interoperability review.
5. Treat BakaSU Manual Hook source integration, Magisk ramdisk integration, and runtime root operation as separate gates.
6. Preserve the last known-good build artifacts and a reversible stock boot/recovery route. No Image.gz until boot-critical source and DTB gates are closed.
7. Report every result with its exact commit SHA, workflow run, artifact checksum and test scope.

## Next work package

**WP-NVT-1 — NVT E10 driver port** remains the next implementation target. Before writing production code, fetch and diff the exact Beryllium 4.9.337 vendor driver + DTS against the pinned Linux 5.10 tree. Implement the NVT path in isolation, keep firmware flashing disabled, then add compile/static gates. After NVT passes those gates, begin the separate FT8719 and FT5452 ports. In parallel, continue KGSL/ION/SDE and reserved-memory provider mapping; these are major boot/runtime blockers for the ROM's graphics stack.

## Acceptance labels

- SOURCE PASS: source pins and static checks pass.
- BUILD PASS: specified objects and DTB compile.
- DRIVER PASS: driver and exact binding/resources/firmware contracts compile and pass static checks.
- SUBSYSTEM PASS: the actual hardware probes and functions under the stated tests.
- BOOT PASS: the exact handset and exact ROM build boots into Android and passes core hardware tests.

At this checkpoint: SOURCE PASS and BUILD PASS (vmlinux + DTB only); NVT/FTS, graphics, reserved-memory and several hardware providers BLOCKED; BakaSU runtime, Magisk runtime and physical boot NOT TESTED. Image.gz deferred.


## Latest source audit and 4.19 NVT donor review — 2026-12-16

- Source Audit #622 [49734680851](https://github.com/synarwars/SynThink-5.10/actions/runs/49734680851) completed SUCCESS on framework HEAD `68bee99eff98dc1224d988918da93e5bdec16d2f`. Full pinned submodule checkout, source completeness, BakaSU Manual Hook preparation, GPU/Android ABI source audit, AnyKernel3 and manifest/script checks all passed.
- GPU source-audit artifact: `16969314880`, SHA-256 `e9d9606fd26be2d3a021e3f73a7de16ab3a77f221e7cd5741f77e7ef9e684604`.
- A separate 4.19 donor audit is now recorded in `docs/NVT_4_19_DONOR_AUDIT.md`. That generic NT36xxx donor is not a direct E10 port: global singleton state; legacy GPIO request/free; no target vddio/LAB/IBB sequence; `WAKEUP_GESTURE=0`; generic auto firmware `novatek_ts_fw.bin`; and no Beryllium-specific DTS in the donor's qcom DTS directory.
- The donor's generic firmware auto-update is unsafe to copy. Keep all firmware flashing disabled pending exact E10 revision/project/checksum/provenance and rollback.
- Build #219 remains the latest kernel compile evidence (vmlinux + Beryllium DTB only); it predates the docs-only changes. No new kernel source code was changed in this continuation.

Acceptance remains: SOURCE PASS through #622; BUILD PASS through #219 only; NVT E10 / FTS BLOCKED; root runtime NOT TESTED; physical boot NOT TESTED; Image.gz DEFERRED.
