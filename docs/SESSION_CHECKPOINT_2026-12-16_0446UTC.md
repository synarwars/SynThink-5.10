# SynThink 5.10 — continuation checkpoint (2026-12-16 04:46 UTC)

Branch: `work/full-source-bootstrap`
Current framework HEAD at checkpoint: `44c61a0a2fb62541b1114895276b7632473eda2a`
Pinned kernel source: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`
Target: POCO F1 / Beryllium, Linux 5.10.3, Arrosos13 Android 13 vendor baseline Linux 4.9.337.
`Image.gz`, boot repacking and flashing remain deferred.

## Latest CI state at checkpoint

- Build #213: [run 49720825559](https://github.com/synarwars/SynThink-5.10/actions/runs/49720825559) — IN PROGRESS on this exact HEAD. Checkout is running; compile has not started.
- Source Audit #578: [run 49720825576](https://github.com/synarwars/SynThink-5.10/actions/runs/49720825576) — IN PROGRESS on this exact HEAD.
- Build #210: [run 49720309344](https://github.com/synarwars/SynThink-5.10/actions/runs/49720309344) — FAILED before compilation. Toolchain setup and LLD normalization passed; KVM patch applied; the build stopped because `patches/touchscreen/0002-nt36xxx-beryllium-nt36672a-optional-supplies.patch` was malformed at line 152 (exit 128). This was a patch-format failure, not a compiler or kernel-source compile failure.
- The subsequent framework commits replaced the malformed NVT diff with `tools/apply_nvt_beryllium_patch.py` (strict source-context applicator). Commit `44c61a0` removes the malformed patch. Build #213 is the first compile attempt after that correction; its outcome must be read from CI before declaring the issue fixed.
- LZ4 audit #9: [run 49720802707](https://github.com/synarwars/SynThink-5.10/actions/runs/49720802707) — SUCCESS on preceding commit `24f1777ee39bb6449d9ea582b2c1cc63cba1234c`. It validates upstream v1.11.1 host CLI/tooling and round-trip only. It does not replace kernel `lib/lz4` or validate boot decompression.

## Completed / evidence-backed

- [x] Pin Linux 5.10.3 source and build framework; Beryllium build pipeline and diagnostics artifact workflow exist.
- [x] Neutron Clang/LLD setup and numeric LLD parser normalization pass in Build #210.
- [x] KVM short-range hyp relocation patch applied successfully in Build #210 before the NVT patch failure.
- [x] Beryllium XBL reservation patch application and checks passed in Build #210 before the NVT patch failure.
- [x] Generic EDT FT5452/FT8719 match-data patch and assertions exist in the build script; this is compile capability only, not Xiaomi vendor FTS.
- [x] BakaSU v4.2.0-rc3 exact source pin and Manual Hook preparation are part of the build pipeline; runtime root/manager operation is not device-tested.
- [x] LZ4 v1.11.1 upstream host CLI audit has successful runs; kernel-adapted codec remains unchanged.
- [x] Touch priority is recorded as NVT 100%, FT8719 60%, FT5452 40% (engineering priority, not market share).
- [x] Detailed Stage I touchscreen audit documents ROM-vs-target DT binding, GPIO, regulator and gesture gaps.

## Touchscreen gate — still BLOCKED

- NVT target generic driver currently has a different OF compatible from the ROM vendor FDT (`novatek,nt36525` vs `novatek,NVT-ts`); target DTS candidate uses NT36672A. This requires exact handset FDT/chip-ID confirmation, not an alias guess.
- Target DTS and driver reset/regulator contracts require reconciliation with the actual board. Vendor NVT power rails include vddio/LAB/IBB; generic target path expects vdd/vio. The strict applicator must not be treated as proof of runtime rail correctness.
- Current NVT generic path has no verified gesture packet parser/IRQ-wake path; defined wake command alone is not DT2W.
- Generic EDT FT5452/FT8719 matching is not the Beryllium Xiaomi vendor FTS driver. It lacks vendor firmware/pramboot flow, multi-rail sequencing, charger integration and display notifier.
- FT8719 donor path is the first FTS alternative; FT5452 remains optional until physical ID evidence.
- DT2S must be handled by Android input/display policy, not by cutting panel rails in the touch driver.
- Do not enable multiple controller variants simultaneously; donor NVT and FT8719 configurations are alternative panel paths sharing reset/IRQ resources.
- No production FTS node, auto firmware flashing, DT2W/DT2S or dual-controller runtime support is accepted yet.

## Remaining framework / hardware work

1. **Immediate:** await Build #213 and Source Audit #578; inspect every job and log. If #213 fails, fix only the first verified blocker and rerun.
2. **Boot compatibility:** reconcile selected Arrosos13 FDT/DTBO, boot chain, UFS/QMP PHY, first-stage ext4/fstab, XBL/TZ/modem/ADSP/CDSP/RMTFS/splash/ramoops/CMA ownership. Generated DTB compile is not boot proof.
3. **GPU/display:** major blocker remains KGSL A630/GMU, SDE/DRM ownership, ION vendor ABI, SMMU, QMP mailbox, clock provider, secure buffers, ZAP firmware/MDT/PAS and HWC/gralloc compatibility. Do not stub secure-memory, clocks, mailbox, IOMMU or firmware.
4. **CPU/memory/thermal:** validate cpufreq/devfreq, TSENS calibration, PMIC thermal/cooling maps, PSI/memcg/LMK/reclaim/zRAM and latency. Tune stutter only after correctness and device measurements.
5. **Camera/media:** trace sensor, CCI/CSIPHY/CSID/ISP/ICP, firmware and vendor interfaces.
6. **USB/charging:** close DWC3 host/device/dual-role, QMP PHY, Type-C/role-switch, gadget, battery gauge, PMIC charger and transfer.
7. **Root:** verify BakaSU Manual Hook compile and runtime manager/su/module behavior; test Magisk separately through its ramdisk integration. SUSFS remains a separate manual backport and is not enabled.
8. **Touch:** identify physical panel/touch IC, then implement and test NVT first, FT8719 second, FT5452 third, with separate mutually exclusive DT selections.
9. **Final acceptance:** compile vmlinux+DTB, inspect symbols/config/DTB/reserved memory, then controlled device boot with original boot/recovery preserved. Test UFS/ext4, display/GPU, touch, camera, USB/charging, thermal, root, suspend/resume and logs. Only then proceed to Image.gz.

## BakaSU and LZ4 integration notes

- BakaSU upstream documents Manual Hook as the compatible path for non-GKI kernels; Tracepoint Syscall Redirect is GKI2-only. Keep `CONFIG_KSU=y` and Manual Hook. Do not claim runtime support from config alone.
- LZ4 v1.11.1 is appropriate for separate host tooling. Upstream v1.11.1 fixes legacy `LZ4_resetStreamHC()` dirty-state behavior and other CLI/test issues. Do not overwrite Linux 5.10's kernel-adapted `lib/lz4` with userspace source.
- No claim of physical boot, Android userspace start, panel gesture, hardware feature or runtime root success is made in this checkpoint.
