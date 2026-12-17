# Autonomous SynThinkV1 continuation

This repository has a standalone GitHub Actions runner at `.github/workflows/autonomous-completion.yml`.

## What it does

- Runs every six hours (and can be started manually from GitHub Actions).
- Calls the single KGSL-enabled Linux 5.10 build pipeline.
- Revalidates the pinned Neutron Clang and Linux source, LZ4 v1.10.0 API audit, SSR/PIL staging, RebaseExp KGSL source port, Beryllium DTB/memory/touch audits, compiler/link, and AnyKernel3 packaging checks.
- Retains build diagnostics/artifacts when a run fails and does not cancel an in-progress continuation run.

## What it cannot safely do

The runner is an autonomous CI/build-and-audit action, not an autonomous kernel engineer. It cannot safely infer missing Qualcomm SMMU domain-attribute semantics or invent the SCM secure-monitor service implementation. Those need reviewed source changes against the pinned Linux 5.10 ARM-SMMU/io-pgtable provider and the Beryllium Qualcomm reference.

## Current blocker and order of work

1. Port Qualcomm SMMU fault-reason flags and domain attributes into the actual provider, not just the KGSL caller.
2. Port the KGSL SMMU aperture SCM service with the correct service/command ABI, return handling and secure-world availability checks.
3. Close ARM-LPAE io-pgtable quirks and Kconfig/header dependencies; compile/link SMMU and KGSL.
4. Re-run DTB generation and validate actual board IDs, root compatible chain, panel wiring and firmware.
5. Verify NVT, FT5452 and FT8719 controller binding on each panel; keep DT2W opt-in. DT2S remains Android display policy.
6. Close display/DSI, camera/ISP/VIDC, USB gadget/MTP/host, PMIC/charging, thermal, CPU/devfreq, memory/reclaim/zram/LZ4, suspend/resume and module closure.
7. Verify Magisk and BakaSU/ReSukiSU hooks at boot/runtime; source-level hook checks are not runtime certification.
8. Build exactly one SynThinkV1 Beryllium AnyKernel3 ZIP, validate its contents and SHA-256, then test recovery install and physical boot on the intended Linux 4.9.337 ROM.

A green CI build and ZIP audit still do not prove physical boot. Never flash an unverified candidate without a known-good boot image and recovery backup.
