# SynThink 5.10 — next-stage audit
Updated: 2026-12-15

## Goal
Bring up the device-specific Linux 5.10 kernel on POCO F1 (beryllium) with the ArrowOS 13 ROM environment currently using Linux 4.9.337. Compilation alone is not proof of boot compatibility. Keep Image.gz and flashable packaging deferred.

## Verified CI result: Run #43
- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49661218037
- Job: 152960031819.
- Compile step completed successfully and emitted vmlinux, the modules target, and the Beryllium DTB.
- The workflow failed in its following verification step because it used `test -s out/dist/modules.list`. The inventory file existed but was empty; an empty inventory is valid when no driver is configured as a loadable module.
- This is a post-build workflow verification failure, not a compiler or linker failure. The full workflow is not green.

## Workflow fixes committed
- `.github/workflows/build-5.10.yml` was rewritten to remove malformed duplicate YAML fragments and to use a single verification step and a single artifact upload.
- The verification accepts a zero-byte `modules.list` only if the file exists and its separate numeric `modules.count` matches its line count.
- CI now verifies `vmlinux`, Beryllium DTB, kernel config, required Android/Qualcomm/storage/encryption/ZRAM symbols, and SHA256SUMS.
- `.github/scripts/build-beryllium.sh` now self-checks the inventory, count and checksums.
- Workflow concurrency no longer cancels an in-progress build merely because another commit is pushed.
- The push-triggered runs associated with the workflow repair were reported as cancelled before a job was provisioned. The corrected workflow has therefore not yet been validated by a non-cancelled run. A new successful run is still required.

## ZRAM backing-device requirement

- The exact extracted ArrowOS fstab entry is `/dev/block/zram0 none swap defaults zramsize=3221225472,max_comp_streams=8,zram_backingdev_size=512M`.
- Android 13 QPR3 fs_mgr parses this flag, creates `/data/per_boot/zram_swap`, attaches a loop device and writes its path to `/sys/block/zram0/backing_dev`.
- Linux 5.10 requires `CONFIG_ZRAM_WRITEBACK=y` for the backing_dev sysfs interface. The build script and CI now enable and require ZRAM_WRITEBACK together with ZRAM, ZSMALLOC and SWAP.
- Enabling the interface does not itself force writeback of pages; Android userspace controls that policy. No automatic writeback tuning is added until runtime I/O and flash-wear measurements are available.
- Detailed audit and references: [ZRAM-WRITEBACK-AUDIT.md](ZRAM-WRITEBACK-AUDIT.md).


## Latest aligned-config build result — Run #102

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49665048132
- Compile step 6 completed successfully: final `LD vmlinux`, modules target and Beryllium DTB were built. The build script's own SHA256 checks all returned `OK`.
- The uploaded artifact confirms `vmlinux` build gate passed, DTB size 87,814 bytes, `modules.count=0` (valid empty inventory; all selected drivers are built-in), and independent SHA256 recomputation matched the config, DTB, modules.list and modules.count.
- Step 7 failed only because CI required `CONFIG_MMC_CRYPTO=y`.
- Inspection of the exact Linux 5.10 source Kconfig confirmed that this source tree has no `MMC_CRYPTO` symbol in `drivers/mmc/core/Kconfig`, `drivers/mmc/Kconfig` or `drivers/mmc/host/Kconfig`. It is not the correct crypto option for this UFS device.
- Removed the nonexistent `MMC_CRYPTO` enable/check from the build script and workflow. The correct UFS inline-crypto path remains `CONFIG_SCSI_UFS_CRYPTO`, `CONFIG_BLK_INLINE_ENCRYPTION`, `CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK`, and `CONFIG_FS_ENCRYPTION_INLINE_CRYPT`.
- The corrected workflow needs another non-cancelled run to confirm that the complete CI gate is green. The previous run's successful compile is not a physical boot test.


## Follow-up build and patch-format correction — Run #135

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49667274231
- Toolchain setup and source checkout passed.
- Build stopped before Kconfig/compilation because the two-file NT36672A unified patch was malformed: its second file section lacked the required `+++ b/...` header. The first driver hunk applied, then `patch` rejected the DTS section.
- Corrected `patches/beryllium/0001-nt36xxx-add-nt36672a-compatible.patch` with complete `---`/`+++` headers for both files.
- New build Run #150 is queued to verify the patch and continue compilation: https://github.com/synarwars/SynThink-5.10/actions/runs/49668265610.
- This was a patch packaging error, not a kernel source compile error. Do not count Run #135 as a successful build.

## ROM audit parser follow-up

- Audit Run #40 failed because a root-property parser update changed one call site to pass a property key before the decoder signature was updated.
- Updated `tools/rom-audit/audit_boot_images.py` to decode numeric DTB properties (board IDs, MSM IDs, GPIOs, phandles and interrupt cells) as big-endian cells rather than misreading them as strings.
- The audit tool also extracts embedded IKCONFIG payloads when present, allowing direct comparison of the actual 4.9 kernel config rather than relying only on the reference source defconfig.
- A new audit run is queued after this parser correction; wait for its JSON report before treating the decoded board IDs/config as fully automated audit output.


## Build Run #150 — shell/Python heredoc failure

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49668265610
- Patch-format preflight, host dependencies, toolchain and source checkout all passed.
- The build stopped before Kconfig because an earlier revision of `.github/scripts/build-beryllium.sh` omitted the closing `PY` marker for a Python heredoc. Two shell `grep` checks were consequently parsed as Python and raised `SyntaxError`.
- The current main-branch script uses the reviewed unified patch flow and has no malformed heredoc. CI now runs `bash -n .github/scripts/build-beryllium.sh` in the preflight step before toolchain setup.
- New Run #157 is testing this correction: https://github.com/synarwars/SynThink-5.10/actions/runs/49668790538. Wait for its patch application, compile and post-build checks before calling the workflow green.


## Dual boot-image and embedded-config audit — Run #47

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49668381504 — <badge color="success">successful audit</badge>.
- Both `boot.img` and `boot-4.9-gua.img` were parsed; their ramdisk `fstab.qcom` contents match.
- Primary `boot.img`: Linux 4.9.337 Etude, 17 appended DTBs including five Beryllium variants.
- Alternate `boot-4.9-gua.img`: Linux 4.9.337-SynThink, five Beryllium DTBs (P2 v2.1, P1 v2.1, P0 v2, MP v2.1, P0 v2.1).
- The audit extracted embedded IKCONFIG files from both images. The primary ROM config has `CONFIG_KSU=y`, `CONFIG_SCHED_TUNE=y`, `CONFIG_CGROUP_SCHEDTUNE=y`, `CONFIG_SPECTRA_CAMERA=y`, FTS/NVT, FPC/Goodix, QPNP FG/SMB2/haptics, and ZRAM writeback. The GUA config differs: KSU and ZRAM writeback are unset there.
- This confirms the stock ROM's Android scheduler ABI, camera, touch, fingerprint, power and root features are not all present in the current 5.10 generated config. The exact delta is documented in `EMBEDDED-4.9-CONFIG-AUDIT.md`.
- Corrected FDT decoder now reports numeric board/MSM IDs and exact touch-node GPIO/supply/firmware properties. Artifact SHA256: `279de0222f2058d67d48d1493b8ca703580c9b2f7d1a6869307e9b5af95d68e0`.


## Source config audit
The source branch `pundiramit/linux:beryllium-android-5.10` defconfig has these relevant options enabled:
- UFS: `CONFIG_SCSI_UFSHCD=y`, `CONFIG_SCSI_UFS_QCOM=y`, UFS platform and crypto support.
- Android: Binder IPC, BinderFS, Ashmem and SELinux.
- Storage/security: EXT4, F2FS, FS encryption and inline crypto, dm-crypt, dm-default-key, dm-verity and AVB verity.
- Platform: Qualcomm LLCC, RPMH, GENI SE, SMEM, SMP2P.
- Display/input: MSM DRM, Tianma FHD NT36672A panel, input evdev and Novatek NT36XXX.
- Connectivity/power: DWC3, USB configfs, Type-C, thermal, CPU frequency, PSI, cgroups and memcg.

These are defconfig-level checks, not runtime proof that every device path works.

## Critical Novatek mismatch
Direct comparison of `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts` and `drivers/input/touchscreen/nt36xxx.c` found:
- DTS uses `compatible = "novatek,nt36525"`, with an inline TODO saying the real panel controller may be NT36672A.
- DTS uses `vdd-supply` and singular `reset-gpio`.
- Driver requests both `vdd` and `vio` regulators and obtains reset via GPIO descriptor consumer name `reset` (DT convention: `reset-gpios`).
- OF table matches only `novatek,nt36525`, while its I2C ID table contains `NVT-ts`.
- The current pair is not proven to probe. Do not simply add aliases or invent a VIO supply. Decode the actual ROM DTB regulator/reset properties and identify the real controller and board revision before editing DTS/driver.

## Touch/display/board work remaining
- ROM DTBs contain five Beryllium board variants: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1. Current 5.10 DTS board ID selects MP v2.1 only. P0 v2 differs in SoC-compatible/workaround properties; do not duplicate a DTB blindly.
- ROM DTB node `/soc/i2c@a98000/novatek@62` uses `compatible = "novatek,NVT-ts"`, `vddio-supply`, `lab-supply`, `ibb-supply`, custom `novatek,reset-gpio` and `novatek,irq-gpio`, plus firmware names `novatek_nt36672_e10_hw01.fw` and `...hw02.fw`. The in-tree 5.10 driver instead matches `novatek,nt36525`, requests `vdd` + `vio`, and gets a generic `reset-gpios` descriptor. It is not a compatible drop-in; port the vendor Novatek implementation and firmware/property handling.
- ROM DTB node `/soc/i2c@a98000/focaltech@38` uses `compatible = "focaltech,focal"`, `vddio-supply`, `lab-supply`, `ibb-supply`, `focaltech,reset-gpio`, `focaltech,irq-gpio`, `focaltech,max-touch-number`, `focaltech,display-coords`, and project name `e10`. The in-tree generic EDT FT5x06 driver is not a substitute; port the Beryllium vendor driver and preserve these power/IRQ/config semantics.
- Reference Beryllium 4.9 drivers are available in https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/input/touchscreen/focaltech_touch and https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/input/touchscreen/nt36xxx.
- ROM DTBs contain legacy MDSS definitions for both Tianma FHD RM69299 command mode and Tianma FHD NT36672A video mode, with different reset sequences. The current 5.10 DTS selects a DRM Tianma NT36672A panel; do not assume it is the active physical panel until the selected ROM panel and actual device panel ID are established. DSI timing, reset, regulators and backlight sequencing still need validation.

## Root and performance gates
- KernelSU can be integrated manually into a custom/non-GKI kernel, but this source tree has not yet been integrated or tested. See https://kernelsu.org/guide/faq.html.
- Magisk compatibility depends on preserving the ROM boot/ramdisk init and SELinux path. KernelSU root-only and Magisk can coexist in some setups, but their module mounting systems can conflict; test them separately and together before claiming combined module compatibility.
- The current source tree does not expose MGLRU and does not contain the older Android LMK path. MGLRU/Simple LMK require explicit backports/ports.
- No-stutter claims require physical-device tests for memory pressure, sustained I/O, thermal throttling and scheduling. A successful compile cannot prove them.

## Required order
1. Obtain a non-cancelled green build on the repaired workflow and verify artifacts.
2. Decode exact ROM DTB properties and compare all five board variants.
3. Port FocalTech and Novatek drivers with matching compatible strings, regulators, reset GPIO, IRQ, firmware and suspend/resume handling.
4. Validate Tianma panel/DSI, GPU, UFS, audio, camera, sensors, Wi-Fi, Bluetooth, modem and USB.
5. Integrate KernelSU and preserve/test Magisk ramdisk compatibility.
6. Only after these gates pass, proceed to boot image packaging. Image.gz remains deferred.


## 2026-12-16: latest source/workflow consistency audit

- Found and fixed a real contradiction: the build script enabled and required `CONFIG_ZRAM_WRITEBACK=y`, while the workflow verification required writeback to be disabled.
- Commit: `df99f264668f69096f9e9d56077c76f467a12c42`.
- New policy: keep `CONFIG_SWAP=y`, `CONFIG_ZSMALLOC=y`, and `CONFIG_ZRAM=y`; keep `CONFIG_ZRAM_WRITEBACK` unset until the actual backing block device and Android init setup are proven. ZRAM swap itself does not require writeback.
- Build #78 (run ID `49664479255`) was at host dependency installation when checked. It is not a compile result.
- Next gate: wait for the post-fix Actions run, inspect every job step and build log, and only then proceed to the source/ROM device-tree and touchscreen driver ports. Do not generate `Image.gz` or a flashable ZIP yet.


## Build #155 verified; source-port blockers refined

- Build #155 (run `49668538969`) completed successfully. Its raw job log confirms the AArch64 `vmlinux`, current MP v2.1 DTB, resolved required config symbols and SHA256 checks. The modules target completed with zero loadable `.ko` files; all selected drivers were built in.
- This supersedes the historical note above that no corrected non-cancelled run had verified the current build gate.
- A pinned Beryllium Linux 4.9.337 source reference was added: Aozora branch `v10`, commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`. It contains the vendor-era KGSL/Adreno A6xx, MSM camera_v2, VIDC and FocalTech FT8719 trees. Use it to map exact legacy HAL ABI and hardware behavior.
- Akedore NEO Linux 5.4.302 remains pinned at `435c610eeec8938f69134a63e7723fdb9c8fe6ed` as an intermediate API reference.
- The current 5.10 source lacks KGSL, MSM VIDC and the legacy camera_v2 tree. This is now an explicit port blocker, not something that can be solved by enabling DRM_MSM or generic CAMSS alone.
- Next implementation stage: extract exact 4.9 driver dependencies and device-tree contracts from Aozora/ROM; map them against the 5.10 APIs; begin with one isolated driver family at a time. Do not enable incomplete camera/GPU paths or claim Android HAL support until their build and runtime contracts pass.


## Build #157 closed successfully; next framework begins

Updated: 2026-12-15 UTC

- Build #157 (run ID `49668790538`) is now **completed / success**, not queued or in progress. Its full job log confirms every step completed, including configure/compile, output checks, FDT header validation, SHA256 verification and artifact upload.
- Exact kernel source revision recorded in the job: `8675b51ec28a3feafed4e230dd9f62f11b3d8903` on `beryllium-android-5.10`.
- The verified output is AArch64 `vmlinux` and one MP v2.1 DTB (87,818 bytes). The modules target completed with zero .ko files. This means the current config builds its selected drivers in-kernel; it does not mean all ROM-required drivers are present.
- Run #157's green result supersedes the prior notes that asked to wait for its completion. The older failed/cancelled runs remain historical and should not be counted as current blockers.
- ROM audit #48 (run ID `49669703894`) also completed successfully and uploaded artifact `16940603745`. Its system_ext scan found zero graphics binaries in the searched paths. Keep the KGSL requirement grounded in the vendor-side ROM audit and vendor ueventd contracts; do not infer that the ROM uses DRM from an empty system_ext scan.
- The consolidated implementation and test state is in [SYSTEM_BRINGUP_MATRIX.md](SYSTEM_BRINGUP_MATRIX.md).

### Next implementation order (do not skip gates)

1. Capture the five ArrowOS golden Beryllium FDTs and their semantic properties/hashes in an auditable artifact.
2. Port the v2/v2.1 SoC, board, PMIC and pinctrl differences to the selected upstream-style 5.10 source; only then add and compile five board-specific DTB targets.
3. Port the correct panel + touchscreen pair (Tianma/EBBG plus NVT/FTS) from the exact 4.9 reference, preserving regulators, GPIOs, firmware and suspend/resume.
4. Start the KGSL/A6xx port as a separately reviewable driver family; DRM_MSM is not a replacement for the vendor KGSL ioctl ABI.
5. Port camera_v2/Spectra and IPA/RMNET only after the required interconnect, clocks, IOMMU, firmware and device-tree dependencies are mapped.
6. Integrate BakaSU v4.2.0-rc3 using Manual Hook for this non-GKI tree; do not choose Tracepoint based only on Linux 5.10 version. Keep SUSFS separate and off until its non-GKI backport is independently reviewed.
7. Validate Magisk ramdisk preservation and then physical boot/runtime behavior; keep Image.gz and packaging deferred.

No physical boot or subsystem runtime success is claimed by Build #157.


## Latest verified checkpoint — Build #165 (2026-12-15)

Run [#165](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226) is **SUCCESS**. It proves the current pinned 5.10 source can produce an AArch64 `vmlinux` and the MP v2.1 Beryllium DTB with the current resolved config. The FDT validator now passes and reports board ID `(69,0)` and MSM ID `(321,131073)`. Artifact: [diagnostics #16942089491](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226/artifacts/16942089491).

It does not prove that the user's physical board is MP v2.1, that the reserved-memory map matches the actual bootloader/ROM handoff, that vendor KGSL/SDE/ION interfaces work, or that the kernel boots ArrowOS. The run's zero loadable modules is consistent with a built-in-driver configuration, but the driver coverage audit remains independent.

## Next engineering stage: boot-contract and board-revision gate

Do this before optional tuning, root integration or broad feature backports:

1. Identify the physical POCO F1 board ID/revision from a trusted stock DTB/boot image or device-side read-only data. The compiled DTB currently targets MP v2.1 only; do not flash it to P0/P1/P2 boards without matching evidence.
2. Compare every reserved-memory node/range, size, alignment, no-map/reusable flag and phandle in the chosen stock 4.9 DTB against the generated 5.10 DTB. A parser success or matching board-id tuple is not enough.
3. Compare the bootloader-provided FDT/DTB placement and appended-DTB selection behavior. Preserve Android boot header v1, ramdisk and ext4 first-stage mount expectations; no boot-image packaging yet.
4. Complete the legacy ION ioctl and KGSL vendor call-site inventory. The audited ROM has 32-bit and 64-bit vendor graphics libraries; the previously measured ION ioctl layout/number differences and sparse KGSL ioctl references remain blockers. No fake ioctl success paths.
5. Resolve the SDE/MDSS versus DRM/DPU ownership boundary. A display panel driver compiling is not equivalent to the ROM's HWC/SurfaceFlinger graphics stack working.
6. Keep NVT/NT36672A and FTS/FT8719 as separate panel-specific paths. The current build gate proves only the NT36XXX/Tianma config path; FocalTech EBBG support is still a real driver + DTS + panel sequencing port.
7. Only after these checks, start a dedicated compile-only BakaSU Manual Hook variant. The official v4.2.0-rc3 release remains pinned; do not enable root in the baseline config before the upstream checker and isolated build pass.

## Explicit no-go gates

- No Image.gz, boot.img, AnyKernel ZIP or flashing before board/DTB/reserved-memory and vendor ABI gates are reviewed.
- No Linux 4.9 .ko modules may be assumed loadable in Linux 5.10.
- No KGSL/ION compatibility stubs that report success without real memory ownership, cache synchronization, fence and lifetime semantics.
- No "no stutter" performance claim before LMK/reclaim, PSI, zram, CPUFreq, GPU and thermal runtime tests.
- No camera/USB charging support claim until the matching vendor-era driver stack and userspace contract are implemented and tested.
- No Magisk/BakaSU runtime support claim from build-time config alone.

## Actions result distinction

The separate staging branch's older Run #166 failed after linking `vmlinux` only because that workflow revision still required `Image.gz`. The corrected staging branch now removes all Image.gz build/assert/artifact references and is manual-dispatch only; it awaits a new manual validation. Main Build #165 is independently green and already defers Image.gz.


---

## Current live checkpoint — Build #289 (2026-12-16)

The latest full workflow is green: [Build #289](https://github.com/synarwars/SynThink-5.10/actions/runs/49805189936), framework SHA `f2bb091f20f5037b3fa907c7d7fddc717c50d813`. All 12 steps passed, including kernel configure/compile, resolved config/output checks, SHA256 verification and diagnostics artifact upload.

Verified outputs:
- AArch64 `vmlinux`.
- One MP v2.1 Beryllium DTB (87,848 bytes).
- Resolved kernel config, module inventory/count and checksums.
- Zero loadable `.ko` files (the selected drivers are built-in).
- `Image.gz` remains deferred.

Artifact `SynThink-5.10-beryllium-build-diagnostics` is 159,916,335 bytes; SHA-256 `ab40d145e96ced96d709042653da1fadd1c076c928cb980bedfbf81416ec657d`; expiry 2026-12-30.

### Warning gate

Build #289 is successful but not warning-free. The full warning audit is recorded in [BUILD_289_WARNING_AUDIT.md](BUILD_289_WARNING_AUDIT.md). Priority items include Clang default-initialization diagnostics in BPF/io_uring/verity code and an alignment diagnostic in `block/blk-mq.c`. Host OpenSSL deprecations and configuration-dependent unused-variable diagnostics are separate lower-priority groups. Do not suppress warnings globally.

### Revised next stages

1. **Warning review:** deduplicate and inspect high-risk initialization/alignment diagnostics from the archived log; verify whether the original KVM CLIDR warning is actually gone.
2. **Board DTB matrix:** current build still emits MP v2.1 only. Port real board-specific P0 v2, P0 v2.1, P1 v2.1 and P2 v2.1 hardware differences; do not create identity-only clones. Compile and semantically compare all five against ROM golden DTBs.
3. **Touch/display:** current generic driver patches are not a full vendor port. The actual ROM contracts use `novatek,NVT-ts` and `focaltech,focal`; preserve vddio/LAB/IBB, reset and IRQ polarity, pinctrl, firmware selection, ESD and panel-specific sequencing. FT5452/FT8719 IDs are present; FT5452 gesture is not implemented; FT8719/NVT DT2W remain source candidates pending device validation. DT2S must be implemented at the correct Android/input layer if required.
4. **Remaining vendor stack:** SDM845 Adreno 630 KGSL/GMU, camera_v2, audio/DSP, USB/charging/PMIC, UFS/ICE, connectivity and sensors.
5. **Root:** BakaSU Manual Hook compilation is not a runtime test. Separately validate BakaSU and Magisk on the target ROM, preserving SELinux and boot-image semantics.
6. **LZ4:** no wholesale replacement yet. Compare kernel API/call-sites and backport only compatible upstream fixes with compression, decompression, ZRAM and early-boot regression coverage.
7. Keep `Image.gz` and flashable packaging deferred until structural compatibility gates are complete.

**Release/boot gate remains closed:** no physical POCO F1 boot or runtime stability test is recorded. Linux 5.10 cannot load arbitrary Linux 4.9 vendor modules; the project must port the required vendor ABI and device-tree/boot contracts.
