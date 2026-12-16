# Build #301 verification and next engineering stage — 2026-12-16

## Result

**Full Build #301: PASS** — [GitHub Actions run 49825914214](https://github.com/synarwars/SynThink-5.10/actions/runs/49825914214).  
**Patch validation: PASS** — [run 49825914212](https://github.com/synarwars/SynThink-5.10/actions/runs/49825914212).

The full build ran on framework commit `26cf590a532265c5bd9ac4cefe5c855415cf4f1d`. The external kernel checkout reported source revision `8675b51ec28a3feafed4e230dd9f62f11b3d8903` from the `pundiramit/linux` POCO F1 Linux 5.10 branch. The framework's later commits adding this audit are documentation-only; the source fix commit itself was the one compiled.

All ten substantive build job steps passed:
- pinned Neutron Clang and cross-tool setup;
- exact Linux 5.10 source checkout;
- Beryllium backport patch-format preflight;
- kernel configuration and core compilation;
- modules target and MP v2.1 DTB compilation;
- config, output and SHA-256 verification;
- diagnostics collection and artifact upload.

## Verified outputs

- AArch64 ELF64 `vmlinux`, present in artifact.
- Beryllium MP v2.1 DTB: FDT v17, 87,848 bytes.
- `qcom,board-id = (69, 0)`.
- `qcom,msm-id = (321, 131073)` (hex `0x20001`).
- FDT header, bounds and MP v2.1 identity check passed.
- Config checks passed for Android Binder/Ashmem, SELinux, UFS/ICE, EXT4/F2FS/VFAT, ZRAM/ZSMALLOC/writeback interface, BFQ, DRM MSM, SDM GPUCC 845, DWC3/configfs/Type-C, I2C/QUP/GPI-DMA, NT36xxx, EDT FT5x06, thermal, CPUFreq, PSI/memcg/UCLAMP and BakaSU Manual Hook.
- `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y` and the configured automatic hooks survived the resolved configuration.
- Build log contains BakaSU v4.2.0-rc3 compilation units with version string `BakaSU-v4.2.0-rc3-239e1e88`. This advances BakaSU from a source/patch check to a successful compile gate, but does not prove runtime root grant/revoke or SELinux behavior.
- Loadable module inventory: **0 .ko files**. The modules target ran successfully, but this output does not establish any loadable modules. Selected drivers may be built-in; verify each required driver is actually present in `vmlinux`/built-in tables or add it to the config/port if missing.
- `Image.gz` was not generated, as requested.

Artifact: [SynThink-5.10-beryllium-build-diagnostics](https://github.com/synarwars/SynThink-5.10/actions/runs/49825914214/artifacts/17014041745), 159,912,933 bytes, SHA-256 `3383b0052aaa0bddf7b13fdff7ff125db22ef0681c10c9164320d01f03692812`. Artifact expires 2026-12-30.

## CI verifier correction

The preceding false failure was caused by a literal `\\n` between two Bash `check_tuple` calls in `.github/scripts/verify-beryllium-dtb-matrix.sh`. It concatenated `ncheck_tuple` onto the expected MSM ID. The compiled DTB identity itself was correct. Commit `26cf590a532265c5bd9ac4cefe5c855415cf4f1d` replaces it with a real line break. Build #301 and patch validation both pass after that correction.

## Warnings retained as engineering debt

DTC reports a real DTS issue at `/soc@0/mdss@ae00000/dsi@ae94000/panel@0` in `sdm845-xiaomi-beryllium.dts`:
- `reg_format`: `reg` has invalid length (4 bytes) for inherited `#address-cells = 2`, `#size-cells = 1`;
- `avoid_default_addr_size`: panel node relies on default address/size cell values.

Compilation continued, but this must be resolved against the correct DSI panel binding. Do not silence the warning or blindly add cell properties without confirming the intended panel child addressing.

The CI runner also emits Node.js 20 deprecation notices for checkout/upload-artifact actions. These are workflow maintenance warnings, not kernel compiler failures.

## What is now complete vs not complete

### Complete at compile/configuration level
- Linux 5.10 AArch64 kernel core build and MP v2.1 DTB build.
- Resolved configuration and output/checksum verification.
- BakaSU v4.2.0-rc3 Manual Hook source integration and successful compilation.
- NVT NT36672A compatible/reset-gpios + opt-in DT2W source path compiles.
- EDT FT5452/FT8719 match data, optional IOVCC power sequencing and FT8719-specific DT2W path compile.
- Beryllium XBL reservation patch and KVM CLIDR initialization patch are included in the current build path.
- CI verifier false-negative fixed.

### Still open — boot-critical order
1. **DTS correctness:** fix panel@0 reg/address-cell warnings and re-run dtc/schema validation.
2. **Board coverage:** only MP v2.1 is compiled. Port and build P0 v2, P0 v2.1, P1 v2.1 and P2 v2.1 with real board/pinctrl/PMIC/memory differences; never use identity-only wrappers.
3. **Golden DTB semantics:** compare reserved-memory, XBL, QSEE, modem/ADSP, camera, GPU, secure display, splash, ramoops, CMA, UFS/ICE, regulators, pinctrl and active touch/panel properties against the five ArrowOS ROM DTBs.
4. **Vendor compatibility:** Linux 4.9.337 vendor .ko files cannot be assumed binary-compatible with 5.10. Identify each vendor HAL's required kernel ABI and port/rebuild required drivers.
5. **Touch/display:** verify exact physical panel/controller and firmware. NVT NT36672A and FT8719 DT2W are source paths only. FT5452 DT2W is not established. FT8716 and Tianma RM69299 panel variants still need correct drivers and selection. DT2S belongs at the Android UI/input-policy layer unless a concrete kernel contract is demonstrated.
6. **GPU:** DRM MSM config is not the legacy Adreno 630 KGSL/GMU/ION vendor ABI. Port/validate KGSL, GMU firmware, SMMU, power and cooling.
7. **Camera/media:** camera_v2 VFE/CSID/CSIPHY/CCI/sensors/EEPROM/actuator/flash and VIDC/CVP remain unported/unvalidated.
8. **Thermal/power/charging:** PMIC VADC/temp alarm, fuel gauge, SMB2/QPNP/QNOVO, USB-PD PHY and GPU cooling need porting and tests.
9. **USB/data:** DWC3/configfs/Type-C config does not prove USB-PD, MTP/PTP, ADB, OTG, tethering or sustained transfer.
10. **Memory/stutter:** preserve LMKD + PSI + memcg + ZRAM + BFQ + UCLAMP. Benchmark reclaim, scheduling, app reload, frame-time, I/O and thermal behavior before tuning. No stutter improvement is claimed.
11. **Root:** BakaSU compile gate passed; runtime root grant/revoke, manager, SELinux enforcing, reboot and suspend tests remain. Magisk boot-v1 ramdisk/AVB compatibility is separate and untested.
12. **LZ4:** keep in-tree kernel LZ4. Compare the Linux-mm v1.11.1-based kernel series and selectively backport compatible fixes with boot decompression, zram, f2fs/erofs and malformed-input tests; do not copy userspace LZ4 wholesale.
13. **Other hardware:** audio/DSP, Wi-Fi/BT firmware/calibration, modem/IPA/RMNET, GNSS, fingerprint, sensors and secure-world interfaces remain to be mapped and tested.
14. **Physical acceptance:** no physical POCO F1 boot, Android userspace, encrypted /data, suspend/resume, charging, USB, camera, thermal soak, root or long-run test is recorded.

## Next work sequence

1. Correct the DSI panel DTS cell/reg warning with binding-backed properties and add a CI warning gate for this node.
2. Add a built-in driver presence inventory (not just `modules.count`) so a zero-.ko build cannot be mistaken for complete driver coverage.
3. Implement the five real board DTBs and semantic golden comparison.
4. Work through the display/touch, KGSL, camera, PMIC/charging and USB vendor ABI ports in small independently validated patches.
5. Complete BakaSU runtime and Magisk ramdisk audits independently.
6. Add performance and hardware acceptance tests; keep `Image.gz` and packaging deferred until the source/boot chain is ready.

## Release rule

Build #301 is a successful compile/config/DTB checkpoint, **not a bootable or flash-ready release**. Do not claim bug-free, all-hardware support, or boot success without physical-device validation.
