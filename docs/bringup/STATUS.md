# SynThink 5.10 bring-up status — beryllium

Updated: 2026-12-15 (latest CI diagnosis)

## Objective

Build a Linux 5.10 kernel for POCO F1 (Qualcomm SDM845 / beryllium) intended to boot with the Android 13 ArrowOS ROM environment whose existing kernel baseline is Linux 4.9. The exact ROM image and vendor contents must be audited before asserting compatibility.

## Kernel source and device

- Kernel source: https://github.com/pundiramit/linux
- Source ref: `beryllium-android-5.10`
- Last observed source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Defconfig: `arch/arm64/configs/beryllium_defconfig`
- Device tree: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`
- The source defconfig includes Qualcomm, Android, MSM DRM, SDM845 GPU clock, EXT4, EXT4 security, F2FS, device mapper, dm-verity, dm-crypt, filesystem encryption, filesystem verity, SELinux, Binder, Ashmem, ION, USB gadget/configfs, Type-C, sound, Bluetooth and Qualcomm IPC options.
- The device tree identifies Xiaomi Pocophone F1 / beryllium.

## ArrowOS 13 ROM audit — first pass successful

Release: https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13

Asset: `source-romarrow13.zip`
- Size: 1,166,800,305 bytes
- SHA-256: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`
- ZIP integrity check: passed
- Audit run: https://github.com/synarwars/SynThink-5.10/actions/runs/49656927482
- Artifact: `ArrowOS13-beryllium-ROM-audit`

Extracted boot facts:
- `boot.img` magic: ANDROID!
- Android boot header version: 1
- Page size: 4096 bytes
- Embedded kernel version: `4.9.337-Etude-Op.13-No.2-g7c7048d2`
- Kernel and ramdisk are gzip compressed.
- Ramdisk contains `fstab.qcom`.
- `vbmeta.img` is present and starts with `AVB0`.
- No top-level `dtbo.img`, `vendor_boot.img` or `payload.bin` found in the archive's nine entries.
- The compressed kernel has 17 appended FDT/DTB blobs; five contain Beryllium board markers with labels including P2 v2.1, P1 v2.1, MP v2.1, P0 v2 and P0 v2.1. The second-pass audit script now extracts each appended DTB with offset, size and hash.

Ramdisk fstab findings:
- `/system`, `/system_ext`, `/vendor`: EXT4, first-stage mounts.
- `/data`: EXT4 or F2FS, `fileencryption=ice`, quota.
- `/cache`: EXT4 or F2FS.
- `/mnt/vendor/persist` and `/vendor/dsp`: EXT4.
- `/vendor/firmware_mnt` and `/vendor/bt_firmware`: VFAT.
- ZRAM: configured with 3 GiB size and 512 MiB backing device in the ROM fstab.

These are ROM baseline facts, not proof that the new kernel supports every path. The Linux 5.10 build must preserve the matching filesystems, block/crypto/ICE paths, Qualcomm storage, DTB variants, firmware and vendor driver support. The vendor partition's actual module contents still need separate inspection.

## Build failure diagnosis and remediation

### Run #31

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49656162543

Toolchain install and source checkout passed. Build failed at `HOSTCC scripts/basic/fixdep` with segmentation fault / exit 139.

### Run after host compiler override

Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49656910469

The native GCC smoke test and source checkout passed, but Kbuild passed the Clang-only option `--rtlib=compiler-rt` to GCC. Exact failure:
`gcc: error: unrecognized command-line option '--rtlib=compiler-rt'`.

Root cause confirmed directly in the Linux 5.10 source Makefile:
- If `LLVM` is non-empty, Kbuild adds `-fuse-ld=lld --rtlib=compiler-rt` to `KBUILD_HOSTLDFLAGS`.
- Overriding `HOSTCC=gcc` alone is insufficient because those host linker flags remain active.

### Latest correction committed

- Remove `LLVM=1` entirely.
- Set target tools individually: `CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump READELF=llvm-readelf STRIP=llvm-strip LLVM_IAS=1`.
- Set host tools explicitly: `HOSTCC=gcc HOSTCXX=g++ HOSTLD=ld HOSTAR=ar`.
- Keep AArch64 and ARM32 cross prefixes explicit.
- Validate the complete target LLVM tool set before invoking Kbuild.
- Keep `V=1` enabled to expose exact compiler commands if another failure occurs.

This fix is committed but still requires a fresh Actions result. No successful vmlinux/modules/DTB build is claimed yet.

## Current staged gates

1. Build infrastructure: confirm native GCC smoke test, target Clang/LLD, explicit LLVM tools and no Clang-only host flags.
2. Kernel structure: compile `vmlinux`, modules and all DTBs; verify config and outputs.
3. DTB compatibility: compare all five ArrowOS Beryllium board variants against Linux 5.10 board IDs, regulators, panel, touch, storage and peripheral nodes.
4. ROM/vendor audit: inspect vendor modules, firmware, fstab, encryption/ICE, AVB descriptors and system/vendor partition details.
5. Boot packaging: determine boot header, ramdisk preservation, appended DTB handling, boot partition path, recovery and AVB behavior.
6. Device test: boot with a recoverable backup and validate storage/mount, encryption, display, touch, radio, Wi-Fi, Bluetooth, audio, USB and sensors.


## Latest CI diagnosis and corrections — 2026-12-15

### Kernel build run 49658173028

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49658173028
- Source checkout, host dependencies, Neutron Clang installation, configuration, and module enablement passed.
- Compilation reached the final `vmlinux` link. It failed with `R_AARCH64_CONDBR19 out of range` and `R_AARCH64_ADR_PREL_LO21 out of range`, both referencing `hyp_panic`.
- This matches the upstream arm64 KVM/LTO relocation issue addressed by upstream commit `dbaee836d60a8e1b03e7d53a37893235662ba124`.
- Backport added at `.github/patches/arm64-kvm-hyp-panic-range.patch`, applied after source checkout and checked with `git diff --check`.
- The patch changes the short conditional branch into a conditional skip plus unconditional branch, and changes `adr` to `adr_l`. It does not disable KVM or globally disable LTO.
- Verification is pending in the new build Actions run. Do not mark the kernel build gate complete until `vmlinux`, modules and DTBs are present and the verification step passes.

### ArrowOS vendor reconstruction audit

- Failed run: https://github.com/synarwars/SynThink-5.10/actions/runs/49658849096
- ROM checksum, boot image parsing, ramdisk/fstab extraction and appended DTB extraction passed.
- Vendor reconstruction stopped at `erase 167582:228864`: this range extends beyond the new image block count in the transfer-list header.
- Updated `tools/rom-audit/sdat2img.py`: `new` and `zero` ranges remain strictly bounded; `erase` ranges are clipped to the reconstructed image and any tail beyond it is counted as skipped. This avoids extending/corrupting the new image with old-partition tail erasures.
- Corrected audit run: https://github.com/synarwars/SynThink-5.10/actions/runs/49660608708 (in progress at this update). Vendor module inventory and vermagic are not yet verified.

### Device-tree compatibility warning

The ROM boot image contains five Beryllium DTB variants: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1. The current Linux 5.10 DTS board ID (`69 0`) maps to MP v2.1 only. Do not assume this single DTB selection covers every POCO F1 board revision. Confirm the actual device board ID and preserve the variant-specific P0 v2 differences before packaging.

### Current build runs

- New kernel build validation is queued/running after the KVM backport: https://github.com/synarwars/SynThink-5.10/actions
- Corrected ROM/vendor audit: run 49660608708, pending final report.
- `Image.gz` remains deferred.


## Vendor and input/display compatibility findings — 2026-12-15

### Vendor partition reconstruction (audit run 49660808426)

- Corrected ROM audit completed successfully: https://github.com/synarwars/SynThink-5.10/actions/runs/49660808426
- Vendor EXT4 root was readable with `debugfs`; the root contains `lib`, `odm_dlkm` and `vendor_dlkm` directories.
- The transfer-list header reports 173,278 blocks, while the highest `new` range reaches 262,144 blocks. The reconstruction preserves the declared new-data ranges and reports this 88,866-block discrepancy rather than truncating data. Reconstructed image size is 1 GiB; this mismatch remains a forensic item to validate against filesystem geometry and transfer-list semantics.
- The successful follow-up audit (run 49661363551) inspected `/lib`, `/vendor_dlkm` and `/odm_dlkm`, recursively extracted the latter trees, and found zero `.ko`, `.ko.xz`, `.ko.gz` or `.ko.zst` files in the vendor image. `e2fsck -fn` completed with exit 0 and reported a clean EXT4 filesystem (257,987 filesystem blocks; 168,084 blocks used). Both DLKM directories contain only `etc` in the reconstructed vendor filesystem; no `lib/modules` or `modules.load` path was found. This suggests the ROM's kernel drivers are built into its Linux 4.9 boot kernel or delivered elsewhere, but does not prove that every runtime driver is built-in. The ROM ZIP has no separate vendor_dlkm partition entry. The transfer-list header reports 173,278 blocks, but the reconstructed data spans 262,144 blocks; the resulting filesystem geometry and clean e2fsck check support the 1 GiB image size. Preserve this header-vs-range discrepancy in the audit report rather than silently normalizing it.

### Touchscreen and display compatibility

- The five Beryllium DTBs extracted from ArrowOS contain both active I2C nodes: `/soc/i2c@a98000/novatek@62` (`compatible = "novatek,NVT-ts"`, status `ok`) and `/soc/i2c@a98000/focaltech@38` (`compatible = "focaltech,focal"`).
- The Linux 5.10 defconfig enables `CONFIG_TOUCHSCREEN_NT36XXX=y`, but the current driver OF table only matches `novatek,nt36525`; the ROM uses `novatek,NVT-ts`. The driver source includes NT36525 and NT36672A chip handling, but matching the compatible string alone is not enough: reset GPIO and regulator property names must also be reconciled before using this driver with the ROM DTB.
- The current defconfig does not enable the vendor FocalTech driver. The in-tree generic EDT FT5x06 driver only matches its supported EDT/FT6236 compatibles, not `focaltech,focal`. Do not alias this compatible to the generic driver without confirming the actual controller and protocol. A proper Beryllium FocalTech driver port and its suspend/resume, IRQ, firmware and power paths need to be reviewed.
- A Beryllium Linux 4.9 reference tree contains the matching vendor driver sources at [`focaltech_touch`](https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/input/touchscreen/focaltech_touch) and [`nt36xxx`](https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/input/touchscreen/nt36xxx). These are candidate port references, not yet integrated or validated on Linux 5.10.
- The defconfig enables the Tianma FHD NT36672A DRM panel driver. The ROM DTB includes a Tianma FHD NT36672A video panel node plus other panel descriptions. The selected panel node and panel-specific power/reset sequencing must be compared against the actual device panel before boot.

### ZRAM / memory baseline gap

- ArrowOS `fstab.qcom` configures a 3 GiB ZRAM swap device (with a 512 MiB backing device).
- The current `beryllium_defconfig` does not explicitly enable `CONFIG_ZRAM` or `CONFIG_ZSMALLOC`. `CONFIG_CRYPTO_LZ4=y` is present, but that alone does not provide the `/dev/zram*` block device.
- After the current KVM-link validation completes, the next base-config correction is to enable `ZSMALLOC`, `ZRAM` and `SWAP`, verify the symbols after `olddefconfig`, then rebuild before proceeding to device feature ports.
- Do not add scheduler/LMK/MGLRU performance tweaks before this baseline is bootable and its memory-pressure behavior can be tested. A no-stutter claim requires runtime measurements, not just config flags.

### Memory-pressure and stutter features

- The defconfig already enables PSI, cgroups/memcg, CPU frequency and idle frameworks, Energy Model, thermal/devfreq support, F2FS compression and scheduler statistics.
- The defconfig currently lacks ZRAM/ZSMALLOC despite the ROM fstab requiring ZRAM; this is the next base-config correction after the current link test.
- The selected 5.10 source `mm/Kconfig` does not expose an MGLRU (`LRU_GEN`) option, and this source does not contain the older Android lowmemorykiller driver path. MGLRU and Simple LMK therefore require deliberate backports/ports, not just toggling defconfig symbols.
- These performance features are staged after a clean base build and hardware boot. No tuning can guarantee zero stutter without runtime tests under memory pressure, thermal load and sustained I/O.

### Root implementation status

- Magisk is principally applied to the boot/ramdisk userspace path; it still depends on a working boot image and intact init/SELinux flow.
- KernelSU is not currently enabled or integrated in the source defconfig/build framework. It requires an explicit, source-compatible integration (or a compatible module path) and a separate build/runtime test. Do not advertise KernelSU support yet.
- `CONFIG_MODULES=y` is enabled by the build script for future vendor/out-of-tree module support. That does not make Linux 4.9 vendor modules ABI-compatible with Linux 5.10.


## Build verification update — 2026-12-15

### Build run 49661218037 (run number 50)

- The build step completed successfully. The build log confirms the final `vmlinux` link, module modpost/finalization, and the message `Kernel core, modules and beryllium DTB verified`.
- The workflow failed only in its separate verification step. Inspecting the downloaded `kernel.config` showed `CONFIG_ZSMALLOC` was not set; the ROM-required ZRAM block device therefore was not enabled. This was not a compiler or linker failure.
- The final verification step was also too opaque: a sequence of bare `grep` commands did not identify which requirement failed. It has been rewritten to report each missing config and each missing output explicitly, verify the module inventory count and checksums, and validate the device-tree strings using fixed-string matching.

### ZRAM correction and new validation

- Updated `.github/scripts/build-beryllium.sh` to enable and require `CONFIG_SWAP=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_ZRAM=y` and `CONFIG_ZRAM_WRITEBACK=y` after `olddefconfig`.
- Added explicit dependency checks for `CONFIG_BLOCK`, `CONFIG_SYSFS` and `CONFIG_CRYPTO`.
- Rationale: ArrowOS fstab configures a 3 GiB zram device with a 512 MiB backing store. The audited Android 13 `fstab.qcom` explicitly sets `zram_backingdev_size=512M`. Android 13 `fs_mgr` creates `/data/per_boot/zram_swap`, attaches a loop device and writes its path to `/sys/block/zram0/backing_dev`; that sysfs interface is provided by `CONFIG_ZRAM_WRITEBACK`.
- Reworked `.github/workflows/build-5.10.yml` verification. It now checks Android, Qualcomm, display, EXT4/F2FS/VFAT, dm-crypt/verity, fscrypt inline crypto, OverlayFS, ZRAM writeback, DTB identity, output files, module count and SHA256SUMS with explicit diagnostics.
- The first two validation attempts (runs 49663857273 and 49663896722) were cancelled by subsequent pushes while queued; neither produced a compile result. A fresh validation run 49664054592 (run number 57) was created but was cancelled before a job started. The latest build-script commit `84f94e3e95fce93aeb4dae59553cd691777a5642` adds resolved-config diagnostics and requires ZRAM writeback; the workflow verification commit is `3292ef897b69c6fdba3b44dc09ed61c76b848d42`. GitHub has not returned a new Actions run for the latest build-script commit yet. The new ZRAM config has therefore not been CI-verified. No claim of ZRAM build success.

### Next source integration order

A detailed subsystem-by-subsystem acceptance matrix, including ArrowOS fstab requirements, board/panel variants, touchscreen driver binding mismatches, root strategy and pre-packaging gates, is maintained in [`COMPATIBILITY-MATRIX.md`](COMPATIBILITY-MATRIX.md).

1. Finish and verify the ZRAM baseline before touching optional performance features.
2. Port the accepted upstream Beryllium touchscreen support in a controlled series: shared QUP/GPI-DMA and pinctrl prerequisites, then Novatek NT36672A for Tianma and FocalTech FT8719 for EBBG. Do not enable both touch drivers indiscriminately on one panel revision; use the matching DTB/panel variant.
3. Validate display panel selection, regulators, reset GPIO, DSI lane/timing and backlight against the physical panel variant.
4. Integrate a KernelSU version compatible with non-GKI kernels only after selecting and pinning the appropriate legacy implementation; current KernelSU documentation marks the old non-GKI integration guide as archived. Magisk remains a boot/ramdisk integration and is not a kernel config option.
5. Add performance work (MGLRU/LMK or alternatives) only after a successful boot and memory-pressure measurements.


## Latest verification workflow repair — 2026-12-15

### Exact Run #43 result

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49661218037
- Job: `Build Linux 5.10 for beryllium`, job ID `152960031819`.
- Step 6, "Configure and compile kernel core, modules and beryllium DTB", completed successfully.
- The build log reached the successful end message: `Kernel core, modules and beryllium DTB verified. Image.gz remains deferred.`
- Step 7 failed specifically at `test -s out/dist/modules.list`. The file existed but was empty. An empty list is valid if no drivers are configured as modules; the separate numeric `modules.count` is the authoritative count.
- This means the kernel core/linker/DTB compilation gate passed, but the entire workflow was not green. It is not a boot test.

### Workflow correction committed

- Rewrote `.github/workflows/build-5.10.yml` to use a single, correctly indented verification step and one diagnostic artifact upload step.
- Verification now checks all required Android/Qualcomm/storage/encryption/ZRAM config options, the `vmlinux`, DTB and config outputs, existence (not non-emptiness) of `modules.list`, numeric `modules.count`, consistency between count and inventory, and SHA256 checksums.
- Diagnostic collection copies zero-byte `modules.list` files too, preserving the distinction between an empty inventory and a missing file.
- Build script now independently validates module inventory/count and runs `sha256sum -c` before reporting its compile gate as successful.
- Workflow repair commit: https://github.com/synarwars/SynThink-5.10/commit/a27d9682584d86f11e829b3c2367c71637211f28
- Build script verification commit: https://github.com/synarwars/SynThink-5.10/commit/49c364f52ade693f1e614b0e68515cacdf168488
- The first Actions runs for these commits were cancelled before a job was provisioned; a fresh non-cancelled run is still required. Do not call the repaired workflow verified until its job reaches completion.

### Root support planning

- KernelSU's official docs distinguish GKI support from manually integrating it into a custom/non-GKI kernel. This POCO F1 source is a device-specific non-GKI tree, so the integration must be performed and tested in source; Android 13 alone does not make it GKI-compatible.
- Magisk modifies the boot/ramdisk userspace path, while KernelSU adds a kernel-side root interface. KernelSU documentation notes that KernelSU root access can coexist with Magisk's root path, but KernelSU's module mounting and Magisk's magic-mount module system can conflict. The intended combination must be specified and tested; do not promise all module systems work together.
- References: https://kernelsu.org/guide/faq.html and https://kernelsu.org/guide/installation.html.

### Next engineering gates

1. Obtain one non-cancelled green build with ZRAM/ZSMALLOC/SWAP, required storage/encryption options, DTB, inventory and checksums.
2. Audit the selected board variant and compare DTB nodes/properties to the Linux 5.10 DTS.
3. Port FocalTech and Novatek drivers from Beryllium references with correct compatibles, regulators, reset GPIOs, IRQ, firmware and PM callbacks; compile and inspect module/built-in status.
4. Validate Tianma panel/DSI, GPU, camera, audio, sensors, Wi-Fi, Bluetooth, modem, USB and storage paths.
5. Integrate KernelSU and preserve Magisk ramdisk compatibility as separate test gates.
6. Only after these pass, package the boot image; `Image.gz` remains deferred per project instruction.


## Follow-up work — 2026-12-15

### Build verification follow-up

- Build run #43 (`49661218037`) reached and completed the full `vmlinux`, `modules` and `dtbs` build. The build script logged: `Kernel core, modules and beryllium DTB verified. Image.gz remains deferred.`
- The job's only failure was the verification step's `test -s out/dist/modules.list`. The empty inventory is not itself a build error: this config currently links selected drivers built-in and produced no loadable `.ko` files. Workflow now checks that the inventory exists, validates a numeric module count and compares it with the number of lines.
- The next push-triggered build is required to prove the corrected check and the ZRAM baseline together. Do not treat build #43's overall red status as a successful verification gate.

### ZRAM baseline refinement

- The build script explicitly enables `CONFIG_SWAP=y`, `CONFIG_ZSMALLOC=y` and `CONFIG_ZRAM=y`; ZRAM is built-in to avoid dependence on early vendor module loading.
- `CONFIG_ZRAM_WRITEBACK` is now explicitly disabled. The ROM fstab's `zram`/backing-device entries do not, by themselves, prove that Android init configures the Linux ZRAM writeback interface. Enabling writeback without a verified backing-device setup risks a nonfunctional or unsafe memory path.
- Linux 5.10's ZRAM Kconfig selects LZO compression. The kernel's LZ4 crypto support is not proof that ZRAM is using LZ4 as its default compressor. Keep the baseline simple until runtime measurements justify a compressor change.

### Next ROM audit stage: system partition

- Extended `audit-arrowos-rom.yml` to reconstruct `system.new.dat.br` into an EXT4 image using the existing transfer-list parser.
- New checks: filesystem integrity via `e2fsck -fn`, system root inventory, and targeted listing/extraction of `/etc/init`, `/etc/vintf`, `/etc/selinux`, `/etc/security`, `/etc/permissions`, `/build.prop` and `/bin/init`.
- The goal is to map Android init services, VINTF expectations and SELinux policy requirements before adding kernel-only features. The new system audit has not yet completed in Actions.

### Touchscreen driver compatibility — source review

- The selected Linux 5.10 DTS currently has `compatible = "novatek,nt36525"` and an explicit TODO that the panel/controller may need `novatek,nt36672A`; the driver OF match table currently contains only `novatek,nt36525`.
- A separate Beryllium reference DTS describes Novatek `novatek,NVT-ts` with `vddio-supply`, `lab-supply`, `ibb-supply`, `reset-tddi`, `reset-gpio`, `irq-gpio`, pinctrl states and firmware names `novatek_nt36672_e10_hw01.fw` / `hw02.fw`. The FocalTech reference node uses `compatible = "focaltech,fts"`, GPIO 32 reset, GPIO 31 IRQ and the same power rails.
- These are candidate reference properties only. The ArrowOS ROM's extracted DTB strings and the exact selected panel variant must be reconciled before modifying the live DTS or adding OF aliases. Do not make both touchscreen nodes active by assumption; confirm which controller is present on the actual panel and how the ROM DTS handles alternate variants.
- FocalTech reference driver has regulator, pinctrl, IRQ and suspend/resume paths; porting it requires checking all callbacks and firmware handling on Linux 5.10, not just compiling a copied directory.

### Current gate

- Build #43: compile stage passed, final verification failed on empty module-list handling.
- ZRAM baseline: code updated, not yet proven by a fresh CI run.
- System partition audit: workflow extended, not yet run to completion.
- Touchscreen, display, KernelSU/Magisk, storage and SELinux runtime compatibility remain unverified.
- `Image.gz` and flashable packaging remain deferred.

## Recheck and CI correction — 2026-12-15

### Confirmed result from run 49661218037

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49661218037
- The build/compile step (step 6) completed successfully. The log shows final LD vmlinux, module modpost/finalization, and the explicit success line: Kernel core, modules and beryllium DTB verified. Image.gz remains deferred.
- The overall job failed at step 7 because the then-current workflow ran test -s out/dist/modules.list. The file existed but was empty because no selected target was built as a loadable module. This is not a compiler failure; newer verification checks file existence and validates numeric module count separately.
- The run #43 artifact included vmlinux, kernel config, and the 87,814-byte Beryllium DTB. This is compile evidence only, not a boot image or evidence of a successful device boot.

### Current ZRAM verification policy

- Build script enables CONFIG_SWAP=y, CONFIG_ZSMALLOC=y, and CONFIG_ZRAM=y.
- CONFIG_ZRAM_WRITEBACK remains deliberately disabled until ArrowOS init/fstab backing-device semantics and a suitable backing partition are proven.
- CI correction commit 7c784c0f9003201eaed5595af9058c1f0447b4cd removed CONFIG_ZRAM_WRITEBACK=y from required options and instead verifies the symbol is explicitly disabled.
- Earlier push-triggered attempts were cancelled before a full verification job completed. A fresh non-cancelled run for the latest correction is still required.

### Immediate next engineering gates

1. Obtain a non-cancelled green CI run with ZRAM, ZSMALLOC and SWAP enabled, writeback disabled, DTB identity and checksum checks passing.
2. Resolve Beryllium board variants: current DTS board ID selects MP v2.1 only; ROM contains P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1.
3. Port exact Beryllium touchscreen drivers after mapping physical panel: Novatek compatible novatek,NVT-ts; FocalTech compatible focaltech,focal. Match regulators, reset GPIO, IRQ, firmware and suspend/resume; do not alias compatibles without checking chip/protocol.
4. Audit display/DSI, GPU, storage, Android init/SELinux/Binder. Linux 4.9 vendor modules cannot be reused as Linux 5.10 modules without rebuilding against the 5.10 ABI.
5. Integrate a pinned legacy/non-GKI KernelSU implementation separately. Magisk compatibility is a boot/ramdisk/init/SELinux test, not a kernel config toggle.
6. After first physical boot, add MGLRU/LMK or alternative memory tuning and run memory-pressure, thermal and I/O tests.

### Current truth status

- Kernel compile gate passed in run 49661218037 for vmlinux, modules target and DTB.
- End-to-end CI verification is not yet confirmed green after modules-list and ZRAM policy corrections.
- ROM vendor EXT4 audit passed; no vendor kernel module files were found in inspected vendor/DLKM paths.
- Physical POCO F1 boot on ArrowOS 13 has not been tested.
- Image.gz and flashable packaging remain deferred.


## CI re-check and correction — 2026-12-15 (latest)

### Exact diagnosis of build run 49661218037

- The `Configure and compile kernel core, modules and beryllium DTB` step completed successfully. The log reaches the final `LD vmlinux`, creates `System.map`, runs module post-processing, and prints `Kernel core, modules and beryllium DTB verified. Image.gz remains deferred.`
- The job then failed in the following verification step at `test -s out/dist/modules.list`. The file existed but was empty because this configuration produced no loadable `.ko` files. Empty is valid when the selected drivers are built-in; the check must be `test -f`, with the numeric module count cross-checked separately.
- The current workflow already uses `test -f` and validates `modules.count` against the line count. This is a correction relative to the failed run's older workflow revision.
- A further mismatch was found in the current workflow: it required `CONFIG_ZRAM_WRITEBACK=y`, while the build script intentionally disables `CONFIG_ZRAM_WRITEBACK` pending proof of a valid backing partition and init sequence. Removed this contradictory requirement and corrected the job summary in commit `7674a81fc8baddea049d232be123864bc4851207`.
- The Linux 5.10 ZRAM documentation confirms writeback requires configuring `/sys/block/zramX/backing_dev` before setting the ZRAM disk size, and warns about flash wear. Therefore writeback remains disabled until the ROM's 512 MiB backing-device semantics and init sequence are proven. Reference: https://kernel.org/doc/html/v5.10/admin-guide/blockdev/zram.html.
- The latest workflow run triggered by the correction must complete green before calling the baseline CI-verified. Earlier subsequent run 49664139637 was cancelled, not passed.

### Build baseline state

- KVM relocation patch: applied in the build workflow; full `vmlinux` link was reached successfully in run 49661218037.
- `vmlinux`, modules target, and Beryllium DTB: compile stage passed in that run.
- Final CI verification: failed in that run due to the obsolete empty-module-list check; current workflow now allows an empty inventory and checks consistency.
- ZRAM baseline: `CONFIG_SWAP=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_ZRAM=y`; `CONFIG_ZRAM_WRITEBACK` intentionally disabled.
- `Image.gz`: still deferred.

### Next kernel bring-up stages (not yet integrated)

1. Obtain a fresh, non-cancelled green CI run for the current workflow and validate the generated `.config`, ELF architecture, DTB header/size, inventory and checksums.
2. Validate actual ROM `/system` init/VINTF/SELinux extraction and compare early mount requirements against kernel config and device tree.
3. Reconcile Beryllium board revisions and DTB selection, including P0-specific differences; do not ship only the MP DTB as universal.
4. Port the matching Beryllium FocalTech and Novatek drivers with correct OF compatible strings, regulator/GPIO/pinctrl/IRQ/firmware and suspend/resume behavior. The current ROM DTB uses `focaltech,focal` and `novatek,NVT-ts`; existing 5.10 driver match tables are not yet aligned.
5. Validate Tianma panel/DSI, GPU, storage/ICE, USB, audio, Wi-Fi/BT, modem, camera and sensors.
6. Integrate KernelSU for this non-GKI 5.10 tree, while separately verifying Magisk's boot/ramdisk and SELinux behavior. Neither root solution is yet proven on-device.
7. Only after successful boot and hardware tests, evaluate MGLRU/LMK and performance tuning. Do not claim stutter-free behavior without device measurements.


## Latest continuation — 2026-12-15 22:32 UTC

### Build verification and queue state

- Run #43 (`49661218037`) compiled and linked `vmlinux`, the modules target and the Beryllium DTB. Its final job failed because the workflow used `test -s` on a valid empty `modules.list`; inventory verification now checks file existence and reconciles it with numeric `modules.count`.
- Runs #44–#53 were cancelled by newer pushes while workflow/script fixes were being made. These are not successful builds and must not be counted as passing gates.
- Run #54 (`49664002371`) is the first non-cancelled build candidate with `cancel-in-progress: false`; it was installing the pinned toolchain when last inspected: https://github.com/synarwars/SynThink-5.10/actions/runs/49664002371
- Run #58 (`49664078856`) failed before any job was created after an invalid workflow edit; YAML indentation was corrected in subsequent commits. Run #64 (`49664160313`) was queued to validate the corrected workflow: https://github.com/synarwars/SynThink-5.10/actions/runs/49664160313
- The workflow now checks AArch64 ELF architecture and DTB FDT header/total size. These format checks do not prove a device boot.

### ZRAM decision

- Build script enables `CONFIG_SWAP=y`, `CONFIG_ZSMALLOC=y`, and `CONFIG_ZRAM=y`.
- Keep `CONFIG_ZRAM_WRITEBACK` disabled for now. The ROM's 512 MiB fstab/backing-size notation does not by itself prove which actual block device Android init assigns to `/sys/block/zram0/backing_dev`.
- Build verification now requires writeback to remain unset until the system/init audit identifies a valid backing-device path. This avoids enabling an optional facility without a working userspace configuration.
- Kernel documentation says userspace must configure `/sys/block/zramX/backing_dev`; a size parameter alone does not set it. Reference: https://cateee.net/lkddb/web-lkddb/ZRAM_WRITEBACK.html.

### System partition audit and next integration

- Audit run #14 (`49664120324`) is reconstructing the ArrowOS system EXT4 image and inspecting `/etc/init`, VINTF, SELinux and security metadata. Do not claim a result until it completes and its `e2fsck` and extracted-file reports are reviewed.
- Upstream POCO F1 touch support is variant-specific: Novatek NT36672A for Tianma; FocalTech FT8719 for EBBG. Shared QUPv3/GPI-DMA and pinctrl prerequisites are required. Keep the two touch implementations tied to their respective panel variants rather than enabling both indiscriminately.
- Magisk remains a ramdisk/init/SELinux compatibility gate. KernelSU needs a pinned legacy non-GKI integration compatible with this exact 5.10 tree; neither root path is runtime-tested yet.

### Current truthful status

- ROM archive/vendor audit: successful; system image/init audit: still running.
- Kernel compilation: one prior compile stage succeeded, but no complete green workflow with the corrected config/integrity gates yet.
- ZRAM core: configured for the next build; writeback deliberately deferred.
- Touch/display, storage/encryption runtime, Magisk, KernelSU and physical boot remain unverified.
- `Image.gz` and flashable packaging remain deferred.


## Recheck #54 and system partition audit — 2026-12-15 22:40 UTC

### Build run #54 — failed before compilation

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49664002371
- Host compiler, toolchain installation, source checkout and Kconfig generation passed.
- The build script stopped before compiling because `CONFIG_ZRAM_WRITEBACK=y` was not retained by `olddefconfig`; the exact log is `ERROR: required kernel option is not enabled: CONFIG_ZRAM_WRITEBACK=y`.
- This is a configuration dependency/pruning failure, not a compiler or linker failure. The run produced no `vmlinux`, modules or DTB outputs.
- Added explicit `scripts/config --state` logging for `MODULES`, `SWAP`, `BLOCK`, `SYSFS`, `MMU`, `CRYPTO`, `ZSMALLOC`, `ZRAM` and `ZRAM_WRITEBACK` immediately after `olddefconfig`. The next build must show the resolved states so the missing dependency can be corrected based on evidence.
- ArrowOS Android 13 `fs_mgr` creates `/data/per_boot/zram_swap`, attaches a loop device and writes its path to `/sys/block/zram0/backing_dev`. Keep `CONFIG_ZRAM_WRITEBACK=y` if Kconfig dependencies allow it; enabling the interface does not itself start writeback. Actual writeback policy remains userspace-controlled and must be tested for eMMC wear and foreground I/O impact.

### System partition audit — run #14 successful

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49664120324
- System partition reconstruction completed; `e2fsck -fn` returned exit 0. Filesystem reports 3,589/193,536 files and 385,266/774,003 blocks used.
- Reconstructed image is 3 GiB. The transfer-list header declares 393,672 blocks while `new` ranges extend to 786,432 blocks (delta 392,760). The image filesystem is internally clean, but this header/range discrepancy remains documented for forensic validation.
- The system root contains `init`, `system_dlkm`, `vendor_dlkm`, `odm_dlkm`, `system_ext`, and `vendor` directories. The prior vendor partition scan found no kernel modules, but system-side DLKM paths have not yet been recursively audited; do not yet conclude that all drivers are built-in.
- Boot-critical metadata extraction found Android init service definitions (`lmkd.rc`, `surfaceflinger.rc`, `vold.rc`, `wifi.rc`, etc.), VINTF compatibility matrices/manifests, and SELinux policy/context files. These confirm that boot validation must include Android init, vendor interfaces and SELinux policy compatibility, not just kernel compilation.
- Android 13 ROM provides `lmkd` as a userspace service. Preserve PSI/memcg support and validate LMKD behavior before considering any kernel LMK replacement; do not introduce legacy Simple LMK in a way that conflicts with Android's userspace LMKD.

### Next framework stage

1. Resolve and verify the ZRAM Kconfig dependency states from the next Actions log; do not bypass the check or mark ZRAM ready prematurely.
2. Extend the ROM audit to recursively inspect `/system/system_dlkm`, `/system/vendor_dlkm`, `/system/odm_dlkm` (and any root-level DLKM trees), including `.ko`, compressed modules, `modules.load`, `modules.dep`, `modules.alias`, vermagic and firmware dependencies.
3. Compare the full system/vendor VINTF and init requirements against enabled kernel features and available 4.9 vendor drivers.
4. Only after the base config passes, continue the NVT/FTS, panel, storage/ICE, KernelSU and boot/ramdisk compatibility work. `Image.gz` remains deferred.

No physical-device boot or runtime tests have been performed. Build success, if achieved, remains compile-level evidence only.


## System partition audit results — 2026-12-15

- Audit run #14 (`49664120324`) completed all stages, including reconstruction of the Android system EXT4 image and extraction/inventory of init, VINTF and SELinux metadata.
- System filesystem check completed with `e2fsck_exit=0`: 3,589/193,536 files and 385,266/774,003 blocks used. This validates the reconstructed EXT4 filesystem structure, not Android boot compatibility.
- The audit inventoried 91 files under init, VINTF and SELinux paths. The init tree includes `lmkd.rc`, `surfaceflinger.rc`, `vold.rc`, `wifi.rc`, `audioserver.rc` and the usual Android 13 service definitions. VINTF manifests and compatibility matrices and platform SELinux CIL/context files are present.
- The system partition root includes `system_dlkm` and `vendor_dlkm` mount-point directories. The vendor partition audit found no modules, but this does not exclude modules under system-side DLKM paths. A follow-up audit now recursively inventories `system_dlkm`, `vendor_dlkm`, legacy module paths, vermagic and firmware paths.
- The first system image reconstruction reports transfer-list header 393,672 blocks but reconstructs a 786,432-block (3 GiB) image from the declared `new` ranges; `e2fsck` reports a clean filesystem geometry. Keep the header/range discrepancy documented and do not silently normalize it.
- Android 13 `lmkd.rc` is present, so memory management must be evaluated as Android userspace LMKD + PSI/memcg integration first. Do not blindly add legacy Simple LMK as a competing kernel killer. Confirm the actual service config and kernel pressure interfaces before choosing any LMK port.
- New audit workflow consolidates system DLKM/module and firmware inspection and captures init references to LMKD, PSI, ZRAM, loop, swap and writeback. That follow-up audit is not yet complete.


## Actions recheck — 2026-12-15 22:45 UTC

- Build #54 (49664002371) failed at Kconfig validation: `CONFIG_ZRAM_WRITEBACK=y` was pruned by `olddefconfig`. No compile occurred in that run. The build framework now logs all dependency states after `olddefconfig`, continues compiling the required ZRAM/ZSMALLOC baseline to preserve diagnostics, and retains a strict post-build writeback check with state output. This does not count as a pass.
- Build #87 (49664730709) was cancelled during host dependency installation; no source build was attempted.
- Build #96 (49664935638) is queued/pending; it will provide the first full Kconfig-state and compile diagnostic after the above correction.
- Audit #20 (49664875869) is queued/pending; it adds module load metadata checks to the system DLKM audit.
- Successful audit #14 (49664120324) reconstructed system EXT4 and passed `e2fsck -fn`; system init/VINTF/SELinux files were extracted. Current expanded audit tooling also checks system-side module inventories, vermagic, firmware and module-load metadata. No device boot or runtime feature validation is claimed.

## Explicitly deferred

- `Image.gz` generation and flashable ZIP packaging.
- Optional feature ports until the base kernel structure and boot path are verified.

## Truth status

The ROM audit's first pass is successful. The host-tool and KVM linker blockers are resolved: build run 49661218037 compiled and linked vmlinux, modules and the Beryllium DTB successfully. Its final verification failed because the generated config still had CONFIG_ZSMALLOC disabled (and therefore ZRAM was unavailable). The build framework enables ZSMALLOC and ZRAM as built-ins. ZRAM_WRITEBACK is deliberately disabled pending inspection of Android init and confirmation of a valid backing block device. The verification workflow has explicit per-option diagnostics. Build #54 (run 49664002371) was in progress at the last check; build #64 (run 49664160313) was queued. Verification was subsequently aligned with the safe writeback-disabled configuration; the corresponding Actions result is pending. No physical-device boot has been tested. Do not flash an unverified image.


## Build #43 diagnosis and next baseline — 2026-12-15

### Build run 49661218037

- Actions: https://github.com/synarwars/SynThink-5.10/actions/runs/49661218037
- Source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- The build step completed successfully. Its log explicitly reports `Kernel core, modules and beryllium DTB verified. Image.gz remains deferred.` The diagnostic artifact contains a non-empty `vmlinux` build log, kernel config and the 87,814-byte Beryllium DTB.
- The overall job failed only in the next verification step because `out/dist/modules.list` was zero bytes. The build script correctly created the inventory, but the workflow incorrectly used `test -s` (non-empty) instead of `test -f` (exists). This is a valid empty inventory when no selected drivers are configured as loadable modules; it must not be silently presented as a missing file.
- Fix committed: workflow now verifies that `modules.list` exists, checks a numeric `modules.count`, and copies both into diagnostics. The build script always writes `modules.count` and includes the inventory in SHA256SUMS.

### ZRAM baseline correction

- ArrowOS fstab requests ZRAM swap; the audited ROM configuration therefore needs the kernel's ZRAM block device, not merely `CONFIG_SWAP` or an LZ4 decompressor.
- Build script now explicitly enables and verifies `CONFIG_SWAP=y`, `CONFIG_ZSMALLOC=y`, and `CONFIG_ZRAM=y`. ZRAM is built-in to avoid relying on a vendor module loader during early boot.
- Linux 5.10 ZRAM Kconfig requires `BLOCK`, `SYSFS`, `ZSMALLOC`, and `CRYPTO`; `CONFIG_ZRAM_WRITEBACK=y` is required for the fstab's 512 MiB backing-device setup to attach successfully. Enabling the interface does not itself start writeback; runtime userspace still controls whether pages are written back. On this device's eMMC storage, leave automatic/per-process writeback disabled unless explicitly tested with a conservative write budget.
- The updated build is triggered by the build script/workflow commits. Do not mark this baseline complete until the new Actions run passes the config, DTB and artifact checks.

### Current scope and boot gate

- `vmlinux`, modules target and Beryllium DTB compiled in run #43; this is compile validation only, not a device boot test.
- `Image.gz` remains deliberately deferred.
- Next after the clean baseline: inspect the resulting DTB against all five ArrowOS Beryllium board variants, then port and validate FocalTech and Novatek touchscreen drivers and their DT properties; validate the Tianma panel/DSI path; then integrate and test KernelSU and Magisk boot/ramdisk compatibility. Keep storage/encryption, Binder/ashmem, SELinux and rootfs/init checks as boot-critical gates.
- Performance claims (no stutter) require runtime tests on device, including memory pressure, thermal throttling and sustained storage I/O. Do not claim zero stutter from a successful compile.


## Recheck and active validation — 2026-12-15 22:33 UTC

### Build #43 artifact review (run 49661218037)

- Confirmed from the actual job log and downloaded diagnostic artifact: `vmlinux` linked successfully, the modules target completed, and `sdm845-xiaomi-beryllium.dtb` was generated (87,814 bytes in the artifact).
- The final verification step failed on `test -s out/dist/modules.list`. The inventory file was present but zero bytes; this is valid when the selected configuration has no loadable `.ko` modules. The verifier was corrected to test file existence, validate `modules.count`, and compare count vs inventory.
- Important timeline correction: the #43 artifact's config did not contain `CONFIG_ZSMALLOC` or `CONFIG_ZRAM`; those options were added to the later build script. Thus #43 proves the earlier core compile only, not the later ZRAM-enabled baseline.

### Current baseline changes

- Build script now enables `CONFIG_MODULES`, `CONFIG_SWAP`, `CONFIG_ZSMALLOC`, and `CONFIG_ZRAM`; it explicitly keeps `CONFIG_ZRAM_WRITEBACK` disabled until the ROM init/backing-device setup is proven.
- It also verifies required Android/Qualcomm, EXT4/F2FS/VFAT, dm-verity/AVB, dm-crypt/default-key, fscrypt/inline-crypt, UFS, Binder/Ashmem, SELinux, USB/Type-C, panel, thermal/CPU frequency, PSI/memcg and Qualcomm interconnect/support options before building.
- `build-5.10.yml` now adds ELF machine validation (`AArch64`) and FDT magic/totalsize validation after the build. The first attempt at adding the heredoc had malformed YAML and produced a no-job failure; indentation was fixed in commit `439652936dd8e7d861452278f43e0ca1694768af`. Run #62 was cancelled by later pushes before job provisioning; do not treat it as validation.

### Active Actions runs at this update

- Build run #54: https://github.com/synarwars/SynThink-5.10/actions/runs/49664002371 — in progress at tool check, using the ZRAM baseline with writeback removed.
- Build run #64: https://github.com/synarwars/SynThink-5.10/actions/runs/49664160313 — pending behind the current Actions queue; contains the expanded ROM-critical configuration checks and corrected workflow verification.
- System/vendor ROM audit #14: https://github.com/synarwars/SynThink-5.10/actions/runs/49664120324 — boot image/DTB inventory passed; vendor reconstruction was running; system EXT4/init/security inspection is queued next.

### Touchscreen source references

- Upstream Linux mailing-list patch series adds POCO F1 touchscreen DT support for both Novatek NT36672A (Tianma) and FocalTech FT8719 (EBBG), including shared QUPv3/GPI-DMA/pinctrl prerequisites. See https://lists.openwall.net/linux-kernel/2024/10/08/111.
- The separate Novatek driver patch explicitly adds NT36672A chip handling, DT support and regulator support: https://lists.openwall.net/linux-kernel/2024/05/24/683.
- These are better-defined hardware references than a compatible-string-only alias. They still require careful backport to this 5.10 branch and reconciliation with the ArrowOS ROM's actual board/panel variant. Keep both controllers mutually exclusive in the final board-specific DTS unless actual hardware confirms otherwise.

### Current truth status

- Kernel core/linker and one Beryllium DTB compile: proven in #43.
- ZRAM-enabled core build and full expanded configuration verification: not yet proven; #54/#64 are the validation gates.
- ROM vendor EXT4 is clean; no vendor `.ko` files found in the prior audit. System EXT4/init/VINTF/SELinux metadata audit #14: completed; EXT4 e2fsck exit 0 and 91 init/security/VINTF files were inventoried.
- No boot image has been assembled; `Image.gz` remains deferred. No physical-device boot, touchscreen, display, storage, root, or runtime-stutter test has been performed. Do not flash an unverified kernel.


### Confirmed ArrowOS ZRAM backing-device contract

- Exact ROM fstab entry: `/dev/block/zram0 none swap defaults zramsize=3221225472,max_comp_streams=8,zram_backingdev_size=512M`.
- Android 13 `fs_mgr` source (`android13-qpr3-s8-release`) implements `PrepareZramBackingDevice()`: creates `/data/per_boot/zram_swap`, allocates/attaches a loop device, then writes the loop path to `/sys/block/zram0/backing_dev`. The kernel's ZRAM writeback support exposes that backing-device interface.
- Kernel source Kconfig describes `CONFIG_ZRAM_WRITEBACK` as optional support for writing idle/incompressible zram pages to backing storage. Merely enabling the kernel option does not initiate writeback; userspace must explicitly request it.
- Decision: keep `CONFIG_ZRAM_WRITEBACK=y` for compatibility with the ROM fstab setup, but do not enable automatic writeback policy. Runtime writes on eMMC must remain disabled until measured and bounded to protect flash endurance and foreground I/O latency.
- References: Android 13 fs_mgr implementation: https://android.googlesource.com/platform/system/core/%2B/refs/heads/android13-qpr3-s8-release/fs_mgr/fs_mgr.cpp ; Linux 5.10 ZRAM Kconfig: https://android.googlesource.com/kernel/common/+/f0dfe8feacd3b0d00193a971710f673396d49bba/drivers/block/zram/Kconfig ; Linux ZRAM docs: https://kernel.org/doc/html/v5.10/admin-guide/blockdev/zram.html .


## eMMC, loop and ZRAM backing prerequisites — 2026-12-15

- The ArrowOS fstab uses `/dev/block/zram0` with `zramsize=3221225472`, `max_comp_streams=8` and `zram_backingdev_size=512M`.
- Android 13 fs_mgr's `PrepareZramBackingDevice()` creates `/data/per_boot/zram_swap`, attaches a loop device, then writes its path to `/sys/block/zram0/backing_dev`. This confirms that the kernel needs both `CONFIG_BLK_DEV_LOOP=y` and `CONFIG_ZRAM_WRITEBACK=y` for the full fstab backing-device path.
- The POCO F1 Beryllium defconfig enables `CONFIG_MMC`, `CONFIG_MMC_SDHCI`, `CONFIG_MMC_SDHCI_PLTFM` and `CONFIG_MMC_SDHCI_MSM`. This is the actual SDHCI/eMMC host path used by the device. The source defconfig also has UFS drivers, but their presence is not proof that the device uses UFS.
- The build script and CI now explicitly gate loop and SDHCI/eMMC options in addition to ZRAM, ZSMALLOC, compression backends and storage/encryption options.
- Writeback capability is compiled in for ROM compatibility; no automatic writeback policy is enabled. Because Beryllium uses eMMC, runtime writeback must be measured and bounded before enabling it to avoid flash wear and latency spikes.
- Android 13 fs_mgr reference: https://android.googlesource.com/platform/system/core/%2B/refs/heads/android13-qpr3-s8-release/fs_mgr/fs_mgr.cpp .



## ZRAM backing-device contract confirmed — 2026-12-15 22:35 UTC

- The actual ArrowOS boot ramdisk audit log records `/dev/block/zram0` with `zramsize=3221225472,max_comp_streams=8,zram_backingdev_size=512M`.
- Android 13 `system/core/fs_mgr/fs_mgr.cpp` implements `zram_backingdev_size` by creating `/data/per_boot/zram_swap`, allocating a loop device, setting loop block size/direct-I/O and writing that loop device to `/sys/block/zram0/backing_dev`. This is the reason the kernel must expose ZRAM writeback and loop support. Reference: https://android.googlesource.com/platform/system/core/%2B/refs/heads/android13-qpr3-s8-release/fs_mgr/fs_mgr.cpp.
- The Beryllium defconfig already has `CONFIG_BLK_DEV_LOOP=y`, `CONFIG_MMC=y`, `CONFIG_MMC_SDHCI=y`, `CONFIG_MMC_SDHCI_PLTFM=y`, and `CONFIG_MMC_SDHCI_MSM=y`; these provide the loop and SDHCI/eMMC path needed by this ROM. `CONFIG_CRYPTO_LZ4=y` is already present; ZRAM's Kconfig selects LZO, while the crypto LZ4 option is a separate backend capability.
- Current build framework therefore correctly enables `CONFIG_ZRAM_WRITEBACK=y` as interface support, while leaving runtime writeback policy to Android fs_mgr/userspace. This does not automatically start swapping pages to backing storage by itself.
- Build run #54 (`49664002371`) failed because its commit's script removed the enable operation but still required `CONFIG_ZRAM_WRITEBACK=y`. Later commits re-aligned the script and workflow; runs #73–#80 are validating the corrected configuration. None is yet a completed green kernel build at this update.

## System partition audit #14 — 2026-12-15

- Audit run: https://github.com/synarwars/SynThink-5.10/actions/runs/49664120324 — all workflow steps completed successfully.
- Reconstructed system EXT4 image: 3 GiB; `e2fsck -fn` exit 0. Vendor EXT4 also remains clean (previous audit).
- System root includes `/system_dlkm`, `/vendor_dlkm` and `/odm_dlkm` mount points. The previous vendor image audit found no vendor `.ko` files; system DLKM module contents need a direct recursive module scan before concluding the full ROM has no loadable modules.
- Android userspace contains `lmkd.rc` and `llkd.rc`, plus VINTF manifests/matrices and platform SELinux CIL/file contexts. This confirms userspace LMKD is present; it argues against blindly adding Simple LMK as a replacement before checking how the ROM's LMKD communicates with kernel memory pressure and whether a kernel LMK path already exists.
- Audit #15 now captures the actual `init.rc`, `lmkd.rc`, `llkd.rc`, VINTF manifest, device compatibility matrix and selected SELinux policy files, plus system/vendor/odm DLKM directory listings. It is running: https://github.com/synarwars/SynThink-5.10/actions/runs/49664569765.


## Current baseline extension — MMC encryption and touch prerequisites — 2026-12-15

- The ArrowOS `/data` fstab entries use `fileencryption=ice`. The 5.10 Beryllium tree's `sdhci-msm.c` exposes its MMC crypto-engine hooks under `CONFIG_MMC_CRYPTO`; the defconfig had `CONFIG_BLK_INLINE_ENCRYPTION=y` but did not explicitly enable `CONFIG_MMC_CRYPTO`.
- Build script now enables and verifies `CONFIG_MMC_CRYPTO=y`, `CONFIG_MMC_BLOCK=y`, and the Qualcomm SDHCI/eMMC path (`MMC`, `MMC_SDHCI`, `MMC_SDHCI_PLTFM`, `MMC_SDHCI_MSM`). This is required to preserve the ROM's encrypted userdata path; generic fscrypt flags alone do not prove the MMC inline crypto hook is enabled.
- The script/CI also gates `CONFIG_BLK_DEV_LOOP=y` for Android 13 fs_mgr's `/data/per_boot/zram_swap` loop-backed file, plus ZRAM/ZSMALLOC/writeback interface and compression backends.
- Touchscreen/display prerequisite checks now include I2C/QUP, QCOM GPI DMA, SDM845 pinctrl, QCOM LAB/IBB regulator support, Novatek NT36XXX, and the Tianma NT36672A panel. These are configuration gates only; actual touch/panel driver compatible strings, power sequencing and board-specific DTS selection still need source integration and hardware validation.
- Build validation after these additions: run #95 (Actions ID `49664914337`) is queued/pending. No result is claimed yet.
- Source references: `drivers/mmc/core/Kconfig` (`MMC_CRYPTO` depends on `BLK_INLINE_ENCRYPTION`) and `drivers/mmc/host/sdhci-msm.c` (Qualcomm SDHCI crypto hooks) in https://github.com/pundiramit/linux/tree/beryllium-android-5.10 .


## System/init/LMKD findings — audit #15 — 2026-12-15

- Audit #15 completed successfully: https://github.com/synarwars/SynThink-5.10/actions/runs/49664569765. Its artifact includes the actual init, VINTF and selected SELinux policy files, plus system/vendor/odm DLKM path inventories.
- System EXT4 reconstruction is 3 GiB and `e2fsck -fn` exits 0. Transfer-list header reports 393,672 blocks while declared `new` ranges span 786,432 blocks; reconstructed filesystem geometry is consistent with the 3 GiB image. Keep the discrepancy recorded in the audit; do not silently normalize it.
- `/system_dlkm` is empty and `/system_dlkm/lib/modules` does not exist. Vendor and ODM DLKM trees expose only `etc` entries; no `.ko` modules were found in the vendor audit. This strengthens the conclusion that this ROM carries its device drivers in the 4.9 boot kernel rather than loadable vendor modules. The 5.10 kernel therefore needs the relevant device drivers built-in or supplied by an explicitly tested replacement path.
- ArrowOS `lmkd.rc` starts `/system/bin/lmkd` as a core service and exposes PSI/swap/low-memory/thrashing controls (`psi_partial_stall_ms`, `psi_complete_stall_ms`, `swap_free_low_percentage`, `thrashing_limit`, `swap_util_max`, etc.). `llkd.rc` also configures hung-task watchdog sysctls. `CONFIG_PSI=y`, `CONFIG_CGROUPS=y` and `CONFIG_MEMCG=y` are therefore boot/runtime requirements, not merely optional performance flags.
- Do not blindly add Simple LMK as a replacement: Android userspace LMKD is already present and tuned around PSI. Any kernel-side LMK would need a clear coexistence design and proof it does not double-kill or conflict with LMKD. Keep MGLRU/LMK optimization after first boot and measure it.
- VINTF device compatibility matrix declares kernel sepolicy version 30 and framework sepolicy versions 28.0 through 33.0. Kernel SELinux must remain enabled and the final boot path must preserve policy loading; compile-time `CONFIG_SECURITY_SELINUX=y` alone does not prove successful policy load.
- The actual boot fstab confirms `/dev/block/zram0` with 3 GiB size, 8 compression streams and 512 MiB backing file. Android 13 fs_mgr source creates `/data/per_boot/zram_swap`, attaches a loop device and writes it to `zram0/backing_dev`; thus the corrected kernel baseline must include ZRAM writeback interface plus loop support. Keep runtime policy under Android userspace, not forced by kernel defaults.


## Root integration constraints — 2026-12-15

- This 5.10 device-specific tree is non-GKI; Linux version 5.10 alone does not make it a GKI kernel. Current KernelSU documentation says official support has dropped non-GKI integration; the archived non-GKI guide identifies v0.9.5 as the last version for manual non-GKI source integration. Reference: https://kernelsu.org/guide/how-to-integrate-for-non-gki.html.
- If KernelSU is requested, evaluate the archived v0.9.5 source integration only after a known-good bootable kernel exists. The integration path must be tested for working kprobes/hooks and safe mode behavior; do not add an unverified root patch into the first boot baseline.
- KernelSU's current FAQ says its module mount system conflicts with Magisk magic mount; `su`-only KernelSU can coexist with Magisk's ramdisk-based root path, but KernelSU modules and Magisk modules should not be assumed to coexist. Reference: https://kernelsu.org/guide/faq.html.
- Magisk remains a separate boot/ramdisk patch and depends on preserving the ROM's init, fstab, AVB and SELinux flow. Root validation is a post-boot test gate, not a compile-time config check.
