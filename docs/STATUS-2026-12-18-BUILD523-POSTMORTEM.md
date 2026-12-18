# SynThinkV1 build continuation — 2026-12-18

## Verified run #523

- Workflow: https://github.com/synarwars/SynThink-5.10/actions/runs/50190179610
- Source commit: `6c19343b536ae92e3776d855a657c9be339fa70d`
- Result: **FAIL**, but the kernel compile and most output validation steps passed.
- Passed: toolchain/source checkout, LZ4 v1.10.0 fetch/API audit, SSR/PIL donor staging, stable Linux 5.10 kernel compile, modules, DTB outputs, kernel config and checksum checks, six board identity checks.
- Kernel outputs: ARM64 `vmlinux`, `Image`, `Image.gz`; six Beryllium DTBs; 709 built-in drivers; 3 loadable SSR/PIL modules.
- Recovery packaging reached ZIP creation and `unzip -t` reported no archive corruption. The packaging step then failed its own hard-coded assertion because the installer resolves the boot block dynamically rather than containing the literal `block=/dev/block/bootdevice/by-name/boot;`.
- More importantly, audit of the generated archive exposed a genuine packaging defect: the installer expects `Image.gz` and selects one of six standalone DTB files at recovery runtime, but the old packaging command put only a concatenated `Image.gz-dtb` in the ZIP. That ZIP is **not a valid candidate for flashing**. The experimental KGSL build was skipped because the stable packaging step failed.

## Corrective change committed

- Commit: `48536ccc03f813b35131a666f7220aa1a301fdc6`
- Workflow now packages the raw `Image.gz` plus all six DTBs referenced by the installer.
- Workflow validates each embedded payload byte-for-byte, validates ZIP integrity, checks installer dump/write calls, and writes the ZIP SHA256.
- Removed the incorrect fixed boot-path assertion.
- Build #524 was automatically queued from this workflow change:
  https://github.com/synarwars/SynThink-5.10/actions/runs/50192308950

## Remaining release blockers

1. **KGSL / Adreno 630:** stable lane is fail-closed with `CONFIG_QCOM_KGSL=n`; experimental RebaseExp lane has not passed a complete build. SMMU/IOMMU, io-pgtable and SCM aperture provider integration remains unresolved.
2. **Linux 4.9 ROM boot:** compatibility remains unproven until the package is flashed and boots on the exact POCO F1 ROM/vendor build. CI compile is not a boot test.
3. **DTB correctness:** board identity matrix passes, but identity does not prove correct board-specific memory reservations, PMIC, regulators, pinctrl, clocks, GPIO/IRQ, display/touch, camera or peripherals. Golden ROM FDT comparison remains required.
4. **FTS/NVT:** driver/match/wake code is staged; exact panel/controller, firmware, reset, IRQ, regulator and gesture behavior require physical validation. DT2S also depends on Android display policy.
5. **Root:** BakaSU/ReSukiSU Manual Hook is staged but manager/su/SELinux/module/suspend/reboot tests remain. Magisk boot/ramdisk preservation needs device verification.
6. **CPU/devfreq, thermal, memory/ZRAM, camera/ISP/VIDC, USB/MTP/host, charging/PMIC, storage and suspend/resume:** static/build coverage is not equivalent to runtime validation.

## Release rule

Do not flash the old #523 ZIP. Treat #524 output as a candidate only after its build, package contents, ZIP checksum and installer checks pass. Even then, mark it CI/package-validated only; physical boot and subsystem tests remain separate release gates.
