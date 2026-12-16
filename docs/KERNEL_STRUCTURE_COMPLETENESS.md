# Beryllium kernel 5.10 structural completeness plan

Last updated: 2026-12-16

## Objective and non-goals

The objective is a complete, device-correct Linux 5.10 kernel source/configuration/device-tree framework for POCO F1 (Beryllium) running Arrosos13 Android 13 with a Linux 4.9 vendor environment. The first boot target retains the ROM's existing ext4 first-stage mounts.

Image.gz generation, boot-image repacking and flashable packaging are deliberately deferred until the source, device-tree, boot-critical driver and Android vendor ABI gates are understood. This document does not claim a boot pass.

## Pinned source baselines

- Target: pundiramit/linux, commit 8675b51ec28a3feafed4e230dd9f62f11b3d8903 (Linux 5.10.3).
- Device configuration: arch/arm64/configs/beryllium_defconfig.
- Board DTS: arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts.
- Shared SoC DTSI: arch/arm64/boot/dts/qcom/sdm845.dtsi.
- Android 4.9 comparison: Kaiyaa77Ar/aozora_kernel_beryllium, commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66 (Linux 4.9.337).
- Beryllium 5.4 donor: umrsrn1318/akedore-neo, commit 435c610eeec8938f69134a63e7723fdb9c8fe6ed (Linux 5.4.302).
- Same-major API cross-check: arter97/android_kernel_nothing_sm8475, commit 906ca150c6ae88737b629521205fa3c445238c99 (Linux 5.10.251). This is an API reference, not a Beryllium device source.

Do not copy a donor driver wholesale. Compare Kconfig, Makefile/Kbuild, structures, callbacks, clocks, regulators, IOMMU, interconnect, firmware and device-tree bindings against the exact target commit.

## Structural inventory

| Subsystem | Why it matters | Current evidence | Required next gate |
|---|---|---|---|
| ARM64 core, MMU, IRQ, SMP, PSCI | Kernel entry, memory management, CPU bring-up | Full Linux 5.10 source pinned; board DTSI describes eight Kryo385 CPUs and PSCI | Verify all eight CPUs, PSCI, interrupt controller and reserved memory on actual board |
| SDM845 board identity and DTB selection | Bootloader must select a DTB for the physical revision | Build #26 DTB reports board ID 0x45; ROM boot-4.9-gua contains P2/P1/P0/MP/P0 candidates | Read physical board ID; do not ship a single revision-specific DTB until confirmed |
| Reserved memory / firmware carveouts | Secure world, modem, ADSP, WLAN, Venus, CDSP and remote filesystems must not overlap normal RAM | Board DTS deletes and redefines several shared SDM845 carveouts; exact ROM DTB is a different downstream tree | Compare every region address/size/VMID/client-id against the ROM-selected FDT and firmware map |
| UFS / block / device mapper | Required to access system, system_ext and vendor partitions | Defconfig enables UFS core, UFS Qualcomm, block DM, dm-verity; board DTS enables UFS host and PHY | Check exact UFS PHY/clock/reset/regulator/pinctrl dependencies and first-stage device nodes |
| ext4 / fscrypt / AVB / dm-verity | Required for current ROM's first-stage ext4 mount and verified partitions | Build #26 config audit records EXT4, JBD2, DM, dm-crypt and dm-verity built in | Match fstab flags, encryption mode, AVB/verity targets and kernel crypto algorithms to ROM |
| Qualcomm clocks, resets, regulators, pinctrl, GPIO, SPMI/PMIC | Required by UFS, USB, display, sensors, audio and power rails | SDM845 clock/PMIC sources and Beryllium PM8998/PMI8998 DTS references exist | Trace every enabled critical DT node to a matching driver, clock/reset provider and regulator |
| Interconnect, RPMh, mailbox, SCM | Required for SoC bandwidth, power and secure firmware interfaces | Defconfig enables Qualcomm interconnect providers; DTSI has interconnect references | Validate provider registration, RPMh transport, mailbox channels and SCM calls; no placeholder providers |
| IOMMU/SMMU and DMA-BUF | Required for GPU, camera, video and multimedia DMA | Apps SMMU node enabled; target source includes ARM SMMU and DMA-BUF frameworks | Map all device stream IDs, context banks, IOVA domains, heaps and attachment semantics |
| Android core ABI | Binder and shared-memory interfaces are used by Android userspace | Defconfig selects Android, Binder IPC and ashmem | Verify Binder device nodes, binderfs policy, ashmem/ashmem-to-memfd expectations and SELinux policy |
| GPU and display | Required for SurfaceFlinger, composer and hardware acceleration | Target currently selects DRM/MSM; ROM vendor ships Adreno 630 proprietary userspace and downstream KGSL/SDE nodes | Resolve KGSL/SDE versus DRM/DPU userspace contract; audit ION/DMA-BUF and clock/QMP dependencies before enabling |
| Touch and input | Required for user interaction after Android starts | Board DTS has Novatek touchscreen node; defconfig enables EVDEV and NT36XXX family support | Match exact compatible, panel revision, IRQ/reset GPIO, regulators and driver probe path |
| USB / Type-C / charging | Needed for recovery, USB gadget, data and charging functions | Board DTS enables USB controller and PHY nodes; defconfig enables DWC3 | Trace QMP PHY, role switch, extcon/Type-C, charger/PMIC and gadget configuration |
| Thermal / CPUFreq / CPUIdle / battery | Required for safe sustained operation and suspend | Defconfig enables thermal, CPU thermal, CPUFreq and CPUIdle; SoC DTSI has CPU OPP/idle/thermal data | Verify PMIC/battery/skin sensors, trip points, cooling maps and throttling on device before tuning |
| Wi-Fi / Bluetooth / modem / IPA | Needed for connectivity, not required to mount system | Board DTS includes Wi-Fi and WCN3990 BT; vendor firmware mounts include modem, BT and DSP | Match firmware names, subsystem restart, QRTR/SMD/GLINK, IPA and WLAN transport to ROM services |
| Audio / ADSP / codecs | Needed for audio after Android starts | Board DTS defines Q6 audio links and TAS2559; ADSP firmware name present | Verify APR/GLINK, AFE/ASM, codec, machine driver, firmware and sound card registration |
| Camera / video / FastRPC | Needed for camera and media acceleration | SDM845 SoC tree defines camera/CDSP/Venus carveouts; defconfig enables FastRPC | Compare camera/ISP/ICP/CDSP/Venus firmware, IOMMU mappings and vendor HAL interfaces |
| Sensors / haptics / NFC | Device feature completeness | Not yet fully mapped in this pass | Inventory ROM sensor HAL devices, DT nodes, I2C/SPI drivers, IRQs, regulator rails and firmware |
| Modules / firmware delivery | Early boot must not depend on absent modules | Arrosos13 audit found no standard module/DLKM set in the release payload | Keep boot-critical drivers built-in; scan non-standard .ko paths and verify firmware mounts before final decision |

## Latest CI checkpoint — 2026-12-16

- Source/framework audit run [49688261779](https://github.com/synarwars/SynThink-5.10/actions/runs/49688261779) passed on branch `work/full-source-bootstrap`, commit `e84f663ffd3e11333f7edd59dc0073d878256cac`.
- This verifies pinned source completeness, GPU/Android ABI source audit execution, AnyKernel3 template, build scripts and manifest. It also resolves BakaSU Manual Hook config and passes the release Kbuild dry-run checks. It does not compile the complete kernel or prove device boot.
- Qualcomm clock-retention provider is an audited dependency, not an implemented feature. Its implementation is gated on selecting/importing actual consumers and validating target CBCR register layouts; donor's unlocked global registry must not be copied unchanged.

## Current hard blockers

1. **Board revision and DTB selection.** Build #26's board-id 0x45 matches the ROM's MP v2.1 FDT candidate, but the physical handset revision is unknown. A successful compile cannot resolve this.
2. **Reserved-memory map.** The board DTS redefines TrustZone, ADSP, WLAN MSA, modem, Venus, CDSP, MBA, SLPI, SPSS and RMTFS regions. These must match the actual bootloader/firmware/ROM FDT; overlapping carveouts can cause memory corruption or subsystem failures.
3. **Graphics vendor ABI.** Arrosos13 ships proprietary Adreno 630 userspace. Target DRM/MSM is not automatically compatible with the ROM's KGSL/SDE interfaces. Existing KGSL audit found 32-bit compat dispatch gaps and missing platform providers.
4. **Legacy ION ABI.** The new ARM32/ARM64 probe previously failed because architecture asm headers were not in the include path. This is an audit-tool failure, not evidence of ABI compatibility. The include-path correction is committed; the gate must be rerun and compiler diagnostics inspected.
5. **Display SDE dependency closure.** The Beryllium 5.4 donor has a large techpack/display tree. The target's current DRM path lacks that SDE tree; a port requires call-site, Kconfig, Kbuild, clocks, regulators, DSI/PLL, IOMMU and panel dependency closure. Do not copy all files blindly.
6. **Runtime boot-critical driver validation.** Source presence and defconfig selection do not prove successful probe. UFS, PMIC, clocks, regulators, interconnect, SMMU, ext4, dm-verity and Android init must be tested on the exact ROM and physical board.

## Safe integration order

1. Lock the physical board revision and compare the ROM-selected DTB to the pinned Beryllium DTS. Reconcile reserved-memory, regulator, clock, reset, pinctrl and IOMMU maps first.
2. Verify boot-critical storage path: UFS host/PHY, clocks/resets/regulators, block layer, partition discovery, ext4, crypto, dm-verity and first-stage fstab.
3. Verify Android core ABI: Binder, ashmem, SELinux, namespaces/cgroups, procfs/sysfs and init expectations.
4. Resolve platform service providers: RPMh, clocks, resets, interconnect, mailbox, SCM, SMMU and subsystem restart. Never add fake-success stubs.
5. Decide and implement the graphics ABI path: KGSL/SDE compatibility for existing proprietary userspace, or a separately proven userspace migration. Resolve ION/DMA-BUF semantics first.
6. Integrate touch, USB/Type-C, thermal/power, Wi-Fi/BT, audio, camera/video and sensors in isolated stages.
7. Run static audits, config resolution, Kbuild object closure and targeted compile checks after each stage. Only then resume Image.gz and boot-image work.

## Acceptance criteria before Image.gz work resumes

- All hard blockers above have evidence-backed resolutions or are explicitly scoped as non-boot-critical with a recovery-safe first-boot plan.
- Physical board revision and correct DTB selection are known.
- Reserved-memory ranges and critical DT dependencies match the ROM/firmware baseline.
- Boot-critical drivers are built in, not assumed to arrive as Linux 4.9 modules.
- UFS, ext4, crypto and dm-verity configuration matches the actual Arrosos13 fstab/AVB path.
- Android Binder/ashmem interfaces are audited against vendor/userspace expectations.
- KGSL/SDE/DRM decision and legacy memory ABI are resolved before claiming Android graphics readiness.
- Every added driver has Kconfig and Kbuild closure; no unresolved local headers, undefined symbols or fake provider stubs.
- Build #26 remains immutable as the known compile baseline. No flash or system/vendor/firmware writes are part of this stage.

## Evidence status

- Build #26: compile PASS; physical boot NOT TESTED.
- ROM release/partition/boot audit: static audit PASS.
- KGSL/SDE source inventory: static audit PASS, integration BLOCKED.
- ION compiled ABI probe: PASS in KGSL/SDE run #49654887737; legacy ROM-vs-donor layout/ioctl incompatibility confirmed, compatibility implementation still BLOCKED.
- Full structural completeness: IN PROGRESS.


## Android 13 ACK reference gate

The target tree is pinned at Linux 5.10.3. AOSP documents an Android 13 common-kernel branch named android13-5.10; its published 2026-07 maintenance release is Linux 5.10.257. This is a substantial Android-common/LTS delta that must be audited before calling the Android 13 kernel structure complete. Reference: https://source.android.com/docs/core/architecture/kernel/gki-android13-5_10-release-builds and https://source.android.com/docs/core/architecture/kernel/android-common.

Use ACK as a comparison source for Android-specific core changes (Binder, ashmem/memfd compatibility, vendor hooks, cgroups/memcg, PSI/uclamp, security, crypto, fscrypt and device-mapper behavior). Do not blindly replace the current Beryllium source with ACK: the board drivers and Linux 4.9 vendor ABI still require device-specific integration. GKI KMI stability is tied to a specific Android release/kernel branch; it is not a compatibility guarantee for Arrosos13's Linux 4.9 vendor interfaces. The current project is a custom Beryllium kernel, not a certified GKI kernel.

The source audit reads the pinned defconfig, so an omitted option is not automatically proof that Kconfig resolves it to disabled. Before final config acceptance, generate and inspect the resolved .config with the exact target tree and verify the Android-required defaults as well as explicit defconfig entries.

## Updated evidence — 2026-12-15

- KGSL/SDE audit #49654887737: PASS, including compiled ARM32/ARM64 legacy ION UAPI probe, KGSL compat-dispatch gate, Beryllium A630 Kbuild inventory and SDE dependency closure.
- The ION probe confirms material 4.9-versus-5.4 layout/ioctl differences; memory integration remains BLOCKED until vendor call sites and compatibility semantics are mapped.
- Boot compatibility audit #49653499413: PASS as a report-generation/check execution. Reserved-memory comparison output is included in the artifact; range-by-range acceptance remains a manual review gate.
- Build #26 remains the immutable compile baseline; physical boot remains NOT TESTED.


## Build #165 resolved-config evidence — 2026-12-15

Build #165 ([run 49673989226](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226)) compiled the pinned Linux 5.10.3 tree and passed the workflow's config/output/FDT/checksum gates. The job log explicitly confirms the following resolved options as enabled: initramfs/gzip, devtmpfs, tmpfs, seccomp, tracing/kallsyms, DWC3, USB configfs, Type-C, EVDEV, I2C/QUP, QCOM GPI DMA, SDM845 pinctrl, QCOM LABIBB regulator, NT36XXX, Tianma NT36672A panel, thermal, CPUFreq, PSI, cgroups/memcg/cpuset, uclamp, QCOM LLCC/RPMh/GENI/SMEM/SMP2P. The generated DTB passed FDT bounds and MP v2.1 identity checks.

Important limits:
- The successful output contains zero loadable modules. The kernel build is currently built-in-only; this does not establish complete driver coverage.
- NVT NT36XXX and the Tianma panel are confirmed in the generated config. FTS support is not confirmed by this evidence and remains a separate driver/board-variant audit.
- CPUFreq/thermal config presence does not prove all eight cores, TSENS channels, battery sensors, charger, cooling trips or thermal-engine interfaces work.
- DWC3/Type-C config presence does not prove QMP PHY, role switch, USB gadget, data transfer or charging behavior.
- Camera, ISP, Venus, FastRPC, audio/DSP, Wi-Fi/BT and modem still require exact Arrosos13 firmware/service/provider closure.
- No physical boot, display bring-up, suspend/resume or runtime hardware test has occurred.

Next work is tracked in [ARROSOS13_BOOT_CRITICAL_CLOSURE.md](ARROSOS13_BOOT_CRITICAL_CLOSURE.md). Build #26 remains immutable; Image.gz remains deferred.


## Latest compatibility closure checkpoint — 2026-12-15

### Verified

- Main Build #165 passed its complete vmlinux + Beryllium DTB + config/FDT/checksum workflow. It is a compile pass, not a physical boot.
- Staging source audit #348 passed pinned source completeness, GPU/Android ABI inventory, AnyKernel3 template, script syntax and KVM patch dry-run.
- The exact Arrosos13 MP v2.1 FDT candidate has MSM ID 321/0x20001 and board ID 69/0; Build #165 static identity matches. The physical handset's selected DTB is not confirmed.
- The UFS/ext4 first-stage audit records built-in UFS host/QMP PHY/ICE/ext4/dm-verity config and DTS closure. Runtime UFS link, block discovery and ext4 mounts are not tested.
- NVT NT36XXX source and defconfig selection exist; the driver chip table includes NT36672A.

### Candidate patches / pending validation

- Main has an NVT candidate patch adding novatek,nt36672a OF matching and updating the binding schema to accept both NT36525 and NT36672A. It does not match the ROM's separate novatek,NVT-ts compatible string and does not prove hardware ID/firmware behavior.
- Main XBL candidate now follows the upstream Beryllium-specific method: delete the generic xbl_mem node only from the Beryllium DTS and add a 2 MiB xbl-mem@85d00000 reservation. The shared sdm845.dtsi is unchanged.
- A new lightweight main workflow, beryllium-patch-check.yml, fetches the exact pinned Linux 5.10.3 source and applies both patches, verifies binding/DTS entries, and asserts the generic SDM845 DTSI is unchanged. It does not compile a kernel.
- Main build workflow is manual-only and pins source SHA 8675b51ec28a3feafed4e230dd9f62f11b3d8903. Current main build target remains vmlinux + modules + DTBs; Image.gz is deferred.
- Main builds #177–#180 were started before the latest device-specific XBL patch revision. Their results cannot close the revised XBL patch gate. New manual full build is required after the lightweight patch check passes.

### Still blocked

- Actual physical board revision / board ID and bootloader-selected appended DTB.
- Full reserved-memory ownership, including XBL, removed_region, splash, ramoops, ramdump framebuffer and RMTFS.
- FocalTech-compatible ROM node (focaltech,focal): generic EDT-FT5x06 source exists but is not enabled and its binding does not match; STMFTS is a different STMicroelectronics controller.
- ROM vendor KGSL/SDE vs target DRM/DPU and legacy ION ABI.
- Runtime display, GPU, touch, thermal, CPUFreq, camera, USB transfer/charging, audio, Wi-Fi/BT and suspend/resume.
- BakaSU Manual Hook and Magisk integration/testing.
- Physical boot on Arrosos13 Linux 4.9.337 vendor environment.

**No Image.gz, repackaging, flashable ZIP, firmware write, system/vendor write or physical boot has been performed in this checkpoint.**


## Exact 4.9 vendor touchscreen source found — 2026-12-15

- Pinned Aozora v10 donor commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66. It has the exact focaltech,focal driver (FT8719, e10, embedded firmware/pramboot) and novatek,NVT-ts driver, both enabled in its Beryllium defconfig.
- Donor Beryllium P0 DTS includes NVT at I2C 0x62 and FTS at 0x38, both using GPIO 31 IRQ / GPIO 32 reset, and both share the same panel-rail and pinctrl groups. It carries Tianma NT36672A and EBBG FT8719 panel variants; Tianma is the default. These should be treated as alternative hardware/panel paths until actual phone ID is known.
- The target 5.10.3 has a generic NT36xxx driver with NT36672A chip support, but the OF compatible and reset-gpios mismatch are being corrected in the isolated main patch. It does not replace the vendor NVT firmware/gesture path.
- FTS vendor driver is not yet ported. Donor drivers depend on Xiaomi DRM notifier APIs absent from target 5.10.3. The 5.4 donor notifier shim uses another DRM panel notifier API also absent from target.
- NVT vendor driver requires external novatek_nt36672_e10.fw and hardware-version firmware blobs; these were not found in the inspected Arrosos13 vendor firmware listing or supplied firmware package inventory. The actual device firmware partition remains uninspected.
- Added docs/TOUCHSCREEN_BACKPORT_PLAN.md with full source inventory, API gaps and staged integration sequence. No touchscreen vendor source was copied or enabled in 5.10.


## Latest verified CI checkpoint — 2026-12-16

- Main full kernel Build #180 ([run 49677600669](https://github.com/synarwars/SynThink-5.10/actions/runs/49677600669)) completed SUCCESS. It produced vmlinux, Beryllium DTB, resolved config, module inventory and SHA256 manifest; Image.gz was not built.
- Build #180 used an earlier candidate patch set. It predates the latest Beryllium-only XBL override and the NVT reset-gpios correction. Do not use #180 to claim the latest patches are compile-verified.
- Build #180 resolved config confirms CONFIG_MODULES=y, CONFIG_TOUCHSCREEN_NT36XXX=y, CONFIG_DRM_MSM=y, CONFIG_EXT4_FS=y, CONFIG_F2FS_FS=y, CONFIG_KALLSYMS=y and CONFIG_KALLSYMS_ALL=y. modules.count is 0 because no selected option is =m; the ROM audit found no modules.load file and no vendor_dlkm/odm_dlkm modules. This is not a missing-driver failure; selected drivers are built-in. Module unload is not enabled and needs separate review if any external .ko is later required.
- Build #180 log contains warnings but no compile/link errors. No kernel modules were produced.
- Latest patch validation #11 ([run 49679682248](https://github.com/synarwars/SynThink-5.10/actions/runs/49679682248)) completed SUCCESS against exact pinned Linux 5.10.3 commit 8675b51ec28a3feafed4e230dd9f62f11b3d8903. It applied the NVT driver/schema patch and the Beryllium-specific XBL patch, verified the NVT reset-gpios property, and confirmed shared sdm845.dtsi remains unchanged.
- Latest full-source audit #380 ([run 49679428300](https://github.com/synarwars/SynThink-5.10/actions/runs/49679428300)) completed SUCCESS.
- The latest patch set is now patch-application verified, not yet compile-verified. Main full-build workflow is manual-only; next action is a manual full build with the current patch set. Image.gz remains deferred.
- FTS vendor driver is not yet ported. Exact Aozora v10 4.9.337 FTS/NVT sources are pinned in TOUCHSCREEN_BACKPORT_PLAN.md; FTS remains blocked on a real target DRM panel notifier and panel-specific doze integration.
- BakaSU v4.2.0-rc3 Manual Hook source preparation and Kconfig/Kbuild dry-run audit now pass; object compilation and root-manager behavior remain unverified. Magisk remains a separate boot-ramdisk workstream. No physical boot is claimed.


## LZ4 tooling update — 2026-12-16

- Upstream LZ4 CLI v1.11.1 is pinned separately at commit `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`.
- A dedicated workflow builds the exact upstream tag and tests a byte-identical compression/decompression round trip. Run 49684821092 passed all 10 steps, including the exact tag/commit check, CLI build, round-trip and pinned kernel-source presence checks.
- The Linux 5.10.3 kernel-adapted codec under `lib/lz4/` is intentionally unchanged. The upstream userspace library is not a source-compatible replacement for the kernel's LZ4 API, types, and unaligned-access helpers.
- The LZ4 workflow validates host tooling and source presence only. It does not prove kernel LZ4 runtime behavior or device boot.
- The host CLI can be connected to a future initramfs/Image packaging stage if the actual packaging commands require it. Until then it is not added to the current `vmlinux dtbs` compile path.

## BakaSU Manual Hook source checkpoint — 2026-12-16

- BakaSU v4.2.0-rc3 is pinned as a submodule at commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- Source audit run 49688261779 passed the exact source pin, hook preparation, Kconfig resolution and BakaSU Kbuild Manual Hook checks.
- The current build workflow is configured to compile `vmlinux` and the Beryllium DTB only; `Image.gz` and flash packaging remain deferred.
- Root runtime, full kernel link, Magisk ramdisk, physical board revision and boot tests remain open.
## Latest verified build and ROM audit — 2026-12-16

- `vmlinux` + `sdm845-xiaomi-beryllium.dtb` compile: PASS (run 49688813856). BakaSU Manual Hook objects are present in the built-in archive; no `Image.gz` was produced.
- ArrowOS 13 `system`, `system_ext`, `vendor` reconstructed and identified as ext4 (run 49690696261). The boot ramdisk's fstab declarations are now backed by filesystem superblock probes.
- Vendor payload has no conventional kernel module trees at the audited paths; the vendor graphics stack is 32/64-bit Adreno 630 userspace and firmware. NVT is enabled; FTS/FT8719 is still missing from the built DTB.
- Successful compile and ext4 probes do not prove physical device boot. QMP/AOP resource integration, KGSL, secure memory, display, FTS, power/thermal and runtime root remain open.

## Audit-tool and artifact integrity follow-up — 2026-12-16

- ROM audit parser fix: filesystem type is now extracted with the correct single-backslash whitespace regex from `blkid -o export`. The previous successful audit already recorded raw `TYPE=ext4` output for system, system_ext and vendor; this change fixes the structured `filesystem_type` field for future runs.
- Build checksum manifests are now written relative to the artifact directory in both the build script and workflow. A new build is required to verify the flattened artifact with `sha256sum -c`.
- No kernel source, defconfig or DTB behavior changed in this follow-up.
- QMP/AOP remains the next implementation gate: port the Beryllium 5.4 mailbox provider and matching ROM 4.9 DT binding only after reviewing target AOSS resource ownership and all AOP clients. Do not enable overlapping QMP/AOSS IRQ handlers.
- Structural completion and physical boot remain unproven; continue to defer `Image.gz` until boot-critical dependency and DT/memory closure is reviewed.


## Android memory-management closure update — 2026-12-16

- PSI, MEMCG, MEMCG_SWAP, Binder/BinderFS, UCLAMP and Energy Model are present in the pinned target defconfig and were confirmed in the previous successful full-build config.
- ZSMALLOC and ZRAM were absent from that config. The build script now enables them as built-in components and verifies their dependencies/configuration after olddefconfig. A new CI build must pass before marking this addition compile-verified.
- Android 13 process reclamation remains userspace lmkd driven by PSI/memcg. Do not import legacy kernel lowmemorykiller or MGLRU without a separate ABI/dependency audit.
- Runtime zRAM sizing, algorithm selection, swap policy, lmkd integration and stutter measurements remain unverified on the physical phone.
