# SynThink-5.10 — live progress and audit ledger

Last verified: 2026-12-16 (Build #205 baseline PASS; full-source audit run 49715527219 PASS on 5793246; KGSL Stages C–E source audits recorded; BakaSU Manual Hook source/Kbuild checks PASS; LZ4 v1.11.1 host CLI PASS)
Working branch: `work/full-source-bootstrap`
Repository: https://github.com/synarwars/SynThink-5.10
Target: POCO F1 / Beryllium, pinned Linux 5.10.3 source, boot goal: Arrosos13 and compatible ROMs whose existing vendor/userspace baseline is Linux 4.9.
Packaging constraint: do not build/package `Image.gz` yet.

## Repository and CI checkpoint

- Branch HEAD before Stage E documentation: `5793246b2b0883f95bdcd78bb137182091b7ef79` (`work/full-source-bootstrap`). Stage E audit documentation is committed after that checkpoint; see commit ledger below.
- Main branch is separate; do not merge or rewrite it during this bring-up.
- Kernel source pin: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- Beryllium donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed`.
- Linux 4.9 ROM donor: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.
- Latest checked full-source audit: run [49715527219](https://github.com/synarwars/SynThink-5.10/actions/runs/49715527219) on commit `5793246b2b0883f95bdcd78bb137182091b7ef79` — SUCCESS. Job `153146197410`; all validation steps passed, including pinned source completeness, BakaSU Manual Hook preparation, GPU/Android ABI audit, AnyKernel3 template and build manifest checks.
- This is a source/framework audit pass only. It is NOT a successful kernel compile, boot, or hardware test.
- The previous audit workflow now includes a specific KGSL clock-retention provider API gap in its report title; this remains an open implementation dependency.
- New commits add `docs/LZ4_COMPATIBILITY_PLAN.md` and `.github/workflows/lz4-compat-audit.yml`; upstream LZ4 v1.11.1 is pinned separately for host CLI tooling. Dedicated run 49684821092 passed all 10 steps.

## Completed / verified source-level work

- [x] Full source framework and pinned submodule structure are present in the repository.
- [x] Source manifest, build scripts, toolchain references and AnyKernel3 template have passed the latest source-audit workflow.
- [x] Arrosos13 ROM release and Beryllium firmware inventory work is recorded in `roms/` and `docs/`.
- [x] ROM 4.9 KGSL UAPI comparison: 55 common ioctl numbers and 50 common ioctl structure sizes matched in the compiled 64-bit probes. This does not prove 32-bit compat or semantic behavior.
- [x] A630 KGSL/SDE donor inventory and Kbuild suitability comparison completed. The 5.4 Beryllium donor is the hardware-specific candidate; the 5.10.251 donor is reference-only for selected API patterns.
- [x] KGSL Stage B provider audit identified missing clock-regmap callback/registry support, QMP mailbox packet/controller, secure-buffer assignment, ION ABI and IOMMU integration requirements. No fake stubs were accepted.
- [x] Touchscreen source audit distinguished NVT NT36xxx, FocalTech FT8719 and unrelated STMFTS. Exact panel/controller revision still requires physical or known-good stock evidence.
- [x] BakaSU v4.2.0-rc3 exact release source pinned as `third_party/BakaSU`; Manual Hook preparation, resolved defconfig and release Kbuild dry-run checks PASS in run 49688261779. Full compile, manager handshake and device root behavior remain pending.
- [x] Latest CI source audit 49685567711 confirms the pinned source and framework checkout is intact (commit fffde5f).
- [x] LZ4 v1.11.1 upstream release commit pinned: `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`; dedicated CLI build/round-trip workflow added.
- [x] Kernel in-tree LZ4 implementation deliberately left unchanged; userspace LZ4 source is not a drop-in replacement for kernel-adapted LZ4.
- [x] Qualcomm clock-retention provider gap re-audited against exact Linux 5.10.3 target and Beryllium 5.4 donor; exact `clk_regmap` registry, ops callback, branch2 CBCR bit behavior and non-GPU call sites documented in `docs/KGSL_CLOCK_RETENTION_PROVIDER_AUDIT.md`.

## Open blockers — do not mark as working

| Area | Status | Next proof required |
|---|---|---|
| First clean kernel build | NOT PROVEN | Run reproducible compile on pinned source/config; resolve toolchain/fixdep and config failures. |
| Linux 5.10 on Linux 4.9 ROM | NOT PROVEN | Exact DTB/FDT, bootargs, reserved memory, vendor ABI, first-stage ext4 mount and runtime boot logs. |
| KGSL / Adreno 630 | BLOCKED | Complete clock retention provider, AOP QMP transport, secure memory policy, ION/DMA-BUF and SMMU closure; then isolated compile. |
| Display / DSI / SDE | NOT STARTED | Choose a single GPU/display ownership model and verify panel timing, notifier, HWC and ROM display ABI. |
| NVT touch | PARTIAL | Resolve ROM compatible, firmware, GPIO naming and controller ID; compile and probe. |
| FocalTech FTS FT8719 | NOT PORTED | Port exact 4.9 vendor driver with reviewed notifier compatibility and matching panel DTS. |
| Memory / LMK / zRAM / MGLRU | NOT STARTED | Preserve boot baseline first; audit Android reclaim and PSI/LMK userspace contracts before tuning. |
| CPUFreq / idle / thermal | NOT VERIFIED | SDM845 OPP, regulator, cooling maps, thermal sensors and sustained-load safety audit. |
| USB / transfer / OTG / charging | NOT VERIFIED | DWC3/QMP PHY, role switch, Type-C, PMIC charger/fuel gauge and power-supply ABI. |
| Camera | NOT STARTED | Camera sensor/CCI/CSIPHY/CSID/VFE/ISP, firmware, IOMMU and vendor ABI inventory. |
| Audio / modem / sensors | NOT STARTED | WCD/ADSP/GLINK/remoteproc and board sensor stack audit. |
| BakaSU / ReSukiSU | SOURCE PREP + KBUILD AUDIT PASS; COMPILE PENDING | Resolve pinned Manual Hook config, run release checker, compile built-in objects and test on device. |
| Magisk | NOT TESTED | Separate ramdisk/boot integration and on-device test; do not infer from BakaSU compile. |
| Kernel modules | BLOCKED | Decide built-in/module split; verify module list, vermagic, symbols and load path. |
| LZ4 v1.11.1 | PASS (host CLI) | Run 49684821092 passed exact tag, build and round-trip; kernel codec replacement deliberately deferred. |
| Physical boot / recovery | NOT TESTED | Board revision, partition geometry, backup and tested rollback route before flashing. |

## BakaSU v4.2.0-rc3 — pinned Manual Hook integration stage

- Upstream: https://github.com/Baka-SU/BakaSU
- Requested release: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- Release is prerelease and provides manager APK assets; APK presence is not kernel-side integration.
- Upstream states older non-GKI kernels need manual integration. For this custom non-GKI target, use `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`; leave Tracepoint hook and SUSFS out of the initial integration.
- `third_party/BakaSU` is pinned to `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`; `tools/prepare_bakasu.py` performs exact source checks, creates the Kbuild symlink, wires Kconfig/Kbuild, inserts mandatory hook calls and selects built-in Manual Hook.
- Hook preparation covers execveat pre/post, faccessat/faccessat2, native and compat stat hooks, and reboot. LSM setuid/initrc plus input handler are enabled through the release Kconfig options; no duplicate manual input hook is added.
- The script checks `CONFIG_KALLSYMS_ALL=y`, `CONFIG_COMPAT=y`, and rejects incompatible legacy hook markers. The source-audit workflow resolves and checks the resulting config. No full compile or root behavior is claimed yet.
- The upstream `setup.sh` remains intentionally unused because it clones/pulls moving state.
- Detailed records: `docs/BAKASU_INTEGRATION_AUDIT.md` and `docs/BAKASU_MANUAL_HOOK_SOURCE_AUDIT.md`.

## LZ4 v1.11.1 update

- Upstream release v1.11.1 is pinned at immutable commit `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`.
- A separate workflow builds the upstream CLI and verifies byte-identical compression/decompression round-trip.
- The Linux 5.10.3 in-tree kernel LZ4 files remain kernel-adapted (`linux/lz4.h`, kernel types, unaligned helpers and decompressor interfaces); they are not replaced by upstream userspace `lib/lz4.c`/`lib/lz4hc.c`.
- LZ4 CLI tooling is not yet wired into the kernel build because the current staging build target is `vmlinux dtbs` and `Image.gz`/initramfs packaging is intentionally deferred.
- Dedicated audit: `docs/LZ4_COMPATIBILITY_PLAN.md`; workflow: `.github/workflows/lz4-compat-audit.yml`.

## Latest dependency audits — 2026-12-16

- QMP/AOP: the pinned Arrosos/Linux 4.9 `sdm845.dtsi` explicitly defines `qmp_aop` (`qcom,qmp-mbox`) at shared memory `0x0c300000/0x100000`, IRQ register `0x1799000c/4`, GIC SPI 389, mask 1. The pinned Linux 5.10.3 target has no `qmp_aop` node and no `MSM_QMP` mailbox controller; its `QCOM_AOSS_QMP` is a different provider. See `docs/KGSL_QMP_MAILBOX_AUDIT.md`.
- Secure memory: donor `secure_buffer.c` requires SG-table batching and `qcom_scm_assign_mem_regions()`. Target only exposes single-contiguous-region `qcom_scm_assign_mem()` with a VMID bitmask. They are not API-compatible; no wrapper/stub is approved. See `docs/SECURE_BUFFER_SCM_COMPATIBILITY_AUDIT.md`.
- Neither QMP controller nor secure-buffer implementation has been imported. KGSL remains blocked; no secure allocation is marked supported.

## Immediate next framework: Qualcomm clock-retention provider — dependency-gated

- Focused audit: `docs/KGSL_CLOCK_RETENTION_PROVIDER_AUDIT.md`.
- Target base has no public `qcom_clk_set_flags()` API or `clk_regmap_ops` dispatch. The donor exposes those APIs for GPU, UFS, DWC3, SDHCI and Venus consumers.
- The target's stock SDM845 GPUCC currently declares only two `clk_branch2_ops` branch clocks (`gpu_cc_cx_gmu_clk` at CBCR 0x1098 and `gpu_cc_cxo_clk` at 0x109c); its driver is not the donor's full KGSL-era GPUCC implementation.
- The donor's global `clk_regmap_list` is unprotected and has no devm list-node removal. Do not copy it as-is; registry lookup needs synchronization and teardown ordering before any API is introduced.
- Decision: do not add an unused global provider API before importing a real consumer. First close KGSL/A630, USB/UFS/SDHCI/Venus caller selection and SDM845 clock-ID mapping; then implement only the exact required provider callbacks and test them. No provider code patch is claimed.

## Qualcomm provider dependency review (2026-12-16)

The latest provider review compared the pinned target and Beryllium 5.4 donor:
- Target `clk_regmap` lacks the donor's `clk_regmap_ops.set_flags`, registry/identity validation and associated registration fields.
- Target `clk_branch2_ops` lacks the donor's `clk_branch2_set_flags` callback used to control peripheral-off, retain-peripheral and retain-memory CBCR bits.
- Adding only `include/linux/clk/qcom.h` or a no-op `qcom_clk_set_flags()` would compile around the interface but would not implement the required GPU power-retention behavior.
- Before implementation, identify which donor consumers will actually be ported into the target and map each requested clock to the SDM845 GPUCC/GCC provider. The target's existing GPUCC is much smaller than the donor's and must not be treated as equivalent.
- The donor's simple list registry is not lifetime-safe for direct reuse: it has no lock and no devm unregister action. Any future implementation must serialize membership/lookup and remove entries before clock storage becomes invalid.
- Once concrete consumers are selected, implement a minimal call-site-driven provider patch with focused build/static checks. Keep the patch isolated and revertible.
- `qcom_clk_dump()` is diagnostic and can be deferred unless an active required call site proves otherwise.
- No clock provider source changes are claimed in this checkpoint.

## Required evidence before advancing to image packaging

1. Clean, reproducible full kernel compile succeeds on the pinned source and config.
2. All required Kconfig/Kbuild dependencies are closed; no unresolved symbols or fake-success hardware stubs.
3. Generated DTB and reserved-memory map match the selected Beryllium board revision.
4. Android vendor-facing ABI checks pass, including 32-bit compat where relevant.
5. First-stage ext4 mount and actual Arrosos13 boot are verified on hardware with logs.
6. Display, touch, GPU, thermal, memory, USB/charging and camera are tested individually.
7. Magisk and BakaSU are each tested as separate root paths.
8. Recovery/rollback is verified.

Until those gates pass, keep `Image.gz`, flash ZIP and firmware writes deferred.


## Current checkpoint after dependency audit

- QMP transport: AUDIT COMPLETE; source/DT integration NOT STARTED. ROM 4.9 DTS provides the exact QMP AOP node contract, but target 5.10 lacks the matching controller. The Beryllium 5.4 donor is the device-specific controller candidate; selectively review 5.10.251 receive-buffer bounds fixes before port.
- Secure-buffer: AUDIT COMPLETE; implementation NOT STARTED. The target SCM API is not a substitute for donor scatter-gather assignment. A correct port needs batched SCM region assignment, DMA/cache alignment, VMID permission semantics, page-accessibility tracking and rollback/error handling.
- Next: complete provider/API and memory ownership design, then implement isolated patches with focused compile checks. Do not enable protected KGSL/ION paths before this is closed.


## BakaSU build-workspace integration checkpoint — 2026-12-16

- Source pin: Baka-SU/BakaSU `v4.2.0-rc3` at `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`, tracked as `third_party/BakaSU`.
- Preparation script: `tools/prepare_bakasu.py`. It checks exact kernel/BakaSU pins and release tag, fetches complete BakaSU history for version metadata, links `kernel/drivers/kernelsu`, adds Kconfig/Kbuild wiring, injects mandatory hooks with exact-context/idempotent edits, and sets the defconfig to built-in Manual Hook.
- Mandatory hooks prepared: execveat pre/post, faccessat and faccessat2, newfstatat/fstatat64, newfstat/fstat64 return, and sys_reboot. Automatic LSM setuid/initrc and input-handler hooks remain selected; no duplicate manual input path.
- `CONFIG_KALLSYMS_ALL=y` and `CONFIG_COMPAT=y` are required and checked. Tracepoint and SUSFS remain disabled.
- The source-audit workflow executes this preparation, resolves `beryllium_defconfig`, and invokes BakaSU's own Manual Hook checks in Kbuild dry-run mode; the full build script runs the same preparation before compile.
- Status: integration automation committed; source-audit/defconfig resolution pending. Full kernel compile, manager handshake, su grant, module operations, ARM32 userspace and device boot are NOT YET VERIFIED.

## BakaSU Manual Hook source-audit result — 2026-12-16

- Run [49688261779](https://github.com/synarwars/SynThink-5.10/actions/runs/49688261779) passed on commit `e84f663ffd3e11333f7edd59dc0073d878256cac`.
- Pinned BakaSU submodule and tag verification passed; the preparation script completed exact-context hook insertion and resolved `beryllium_defconfig`.
- Resolved config confirmed built-in `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, automatic setuid/initrc/input hooks, `CONFIG_KALLSYMS_ALL=y`, and `CONFIG_COMPAT=y`; Tracepoint and SUSFS were not enabled.
- The BakaSU release Kbuild was invoked in dry-run mode and its Manual Hook checks passed. This validates source hook presence and Kconfig/Kbuild wiring, not object compilation or kernel linking.
- Earlier failed attempts are recorded: run 49687472955 rejected an ambiguous native/compat `newfstat` selector; run 49687898725 found a shell quoting error in the build script. Both were corrected before 49688261779.
- Next proof: compile `vmlinux` and Beryllium DTB with the pinned Neutron Clang toolchain. The build workflow is now triggered by relevant source/build changes on this branch and deliberately does not generate `Image.gz`.
## ArrowOS 13 partition payload gate — 2026-12-16

- The 34.68 MB `arrowos.zip` evidence bundle contains boot images, vbmeta and transfer-list metadata only; it does not contain system/vendor block payloads. The full release asset `source-romarrow13.zip` (1.166 GB) is available from the `Arrosos13` release and contains `system.new.dat.br`, `system_ext.new.dat.br`, `vendor.new.dat.br` plus transfer lists.
- The boot ramdisk audit records Linux 4.9.337 in both boot candidates and ext4 first-stage declarations for system, system_ext (device node `cust`) and vendor. This is fstab evidence only; actual filesystem superblocks are not yet verified.
- `tools/audit_rom_payloads.py` now ignores old-layout `erase` ranges while enforcing exact total block coverage, bounds, non-overlap and `.new.dat` byte counts. It records `blkid` filesystem type. The release workflow will re-download and reconstruct all three payloads; system ext4, vendor contents/modules and GPU firmware remain pending until that run passes.
## Version selection clarification — 2026-12-16

- Kernel integration uses the immutable BakaSU tag `v4.2.0-rc3`, resolved to commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- The external workflow run [47363854843](https://github.com/Baka-SU/BakaSU/actions/runs/47363854843) is a `Build Manager` workflow on branch `main`, commit `8b98ae9133db451b18069e162fd888742f7d2dd3`. It is not the v4.2.0-rc3 kernel integration source pin and its SUCCESS result is not evidence that our kernel build or BakaSU runtime integration works.
- Do not move the kernel submodule to `main` or infer a kernel source version from that workflow run. Change the pin only after a deliberate compatibility review and new source/build audit.
## 2026-12-16 — full compile and ROM payload audit PASS

- Full compile run [49688813856](https://github.com/synarwars/SynThink-5.10/actions/runs/49688813856) SUCCESS on build commit `4e663d24535d162a5489d92cc3fbb8bc7b9e09ad`: `vmlinux` and `sdm845-xiaomi-beryllium.dtb` compiled; config/DTB verification passed; `Image.gz` was not generated.
- Build artifact [16950791289](https://github.com/synarwars/SynThink-5.10/actions/runs/49688813856) contains `vmlinux`, Beryllium DTB, `.config`, build log and SHA256 manifest. Manual SHA256 comparison matched both binary outputs. The manifest paths were prefixed `dist/` while the artifact flattened that directory; fix the manifest layout in the workflow.
- BakaSU v4.2.0-rc3 is enabled built-in with Manual Hook. Build log confirms KSU objects compiled into `drivers/kernelsu/built-in.a`; `.config` has `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`. Runtime manager handshake and `su` grant remain untested.
- ROM payload audit run [49690696261](https://github.com/synarwars/SynThink-5.10/actions/runs/49690696261) SUCCESS; source audit run [49690696292](https://github.com/synarwars/SynThink-5.10/actions/runs/49690696292) SUCCESS on `675a241a89d7e1b80e5c15661f40a2f271416d0e`.
- Reconstructed `system`, `system_ext` and `vendor` payloads all probe as ext4. Output sizes: system 3 GiB, system_ext 832 MiB, vendor 1 GiB. Transfer-list write counts are 393672, 102716 and 173278 blocks respectively; old-layout erase ranges are ignored.
- Vendor payload contains no conventional `/lib/modules`, `/vendor_dlkm/lib/modules` or `/odm_dlkm/lib/modules` trees in the inspected paths. It does contain 32/64-bit Adreno EGL/GLES/Vulkan, GSL, gralloc and HWC userspace libraries, plus A630 ZAP, GMU and SQE firmware. Exact hashes are in `partition-audit.json` artifact.
- Compiled target DTB has Novatek NT36525/Tianma NT36672A panel data and NVT touchscreen support enabled. FTS/FT8719 is not enabled or identified in this DTB; audit and port remain open.
- Physical boot, display/touch validation, GPU runtime, charging/USB, camera, thermal and root-manager tests remain pending.

## Follow-up validation fixes — 2026-12-16

- Fixed `tools/audit_rom_payloads.py` filesystem-type extraction so `TYPE=ext4` is parsed from `blkid -o export` output (the raw `blkid` evidence was already preserved in the successful ROM audit artifact).
- Fixed both build checksum writers: `.github/scripts/build-beryllium.sh` and `.github/workflows/build-5.10.yml` now generate `SHA256SUMS` from inside `dist/`. This makes the manifest portable when GitHub Actions uploads the contents of `dist/*` as flattened artifact files.
- These are audit/packaging correctness fixes; they do not change kernel code, config, DTB or boot behavior. The full compile result remains run 49688813856; this new checksum layout still requires a fresh build artifact verification.
- Branch updates: parser fix commit `3f6e5373caed75b78a30a1fcfa11531fbfec3d97`; build script checksum fix `483bcf5c4643b69897f4a6be3ff293fa57065485`; workflow checksum fix `c6f84ecfd364e671a6950167e53bdbcc86146b8c`.
- Latest checked branch head before this ledger update was `7ea8f9def2177c83cecce5866cc77f2c2d4c9025`; this section records the subsequent commits in order. Do not treat the docs-only run 49691303356 as a kernel build.
- Next engineering stage remains QMP/AOP mailbox integration. The current QMP audit establishes the ROM 4.9 and Beryllium 5.4 donor node shape, but no controller code or DTS node has been ported. The separate Linux 5.10 AOSS QMP client must not retain a competing handler for the same shared-memory/IRQ resource.
- Boot/runtime acceptance remains open: no physical boot, display/GPU, FTS/NVT hardware probe, camera, USB data/charging, thermal/suspend, Magisk, or BakaSU manager handshake is claimed. `Image.gz` remains deferred.


## Conservative bring-up decision — 2026-12-16

### Source roles (do not conflate)

- Target to build: pinned Linux 5.10.3 Beryllium source.
- ROM/vendor compatibility baseline: Linux 4.9.337 Aozora/vendor source and the Arrosos13 ROM's existing boot/vendor contracts.
- Device-specific donor/reference: Beryllium Linux 5.4.302 (umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed). Use it to compare mature Beryllium drivers and Qualcomm APIs, then adapt only dependency-closed pieces to 5.10. Do not treat 5.4 as the target kernel and do not cherry-pick whole subsystems blindly.

### Touchscreen log evidence correction

The user clarified that the supplied boot log is purely NVT. It contains no FTS audit output because FTS cannot be pressed from boot and no FTS log was captured. NVT observations must be limited to messages actually present; “FTS not touchable from boot” is a user-reported symptom, not proof of a particular FTS probe failure.

Do not use the NVT-only log to claim FTS failed, and do not enable NVT and FTS simultaneously based solely on alternative ROM FDT entries. Keep both paths gated on physical panel/controller identity, exact GPIO/supply/pinctrl mapping and driver compatibility. See docs/TOUCHSCREEN_BACKPORT_PLAN.md and docs/TOUCHSCREEN_PANEL_AUDIT.md.

### Safer build sequence from this checkpoint

1. Preserve the known compiling 5.10 baseline; avoid broad subsystem imports and unrelated config changes while closing one dependency at a time.
2. Keep Image.gz packaging deferred. Continue source, vmlinux and DTB validation only.
3. For QMP/AOP and KGSL, complete the ROM 4.9 + donor 5.4 + target 5.10 client/IRQ/shared-memory ownership map before code changes. Never add a second handler for the same AOP RAM/IRQ without a single-owner design.
4. Keep GPU/KGSL, secure memory, clock-retention and touchscreen patches isolated and revertible. No fake stubs, no-op notifier or speculative firmware auto-update.
5. Run focused static/source checks, Kconfig/Kbuild checks, compile and generated-DTB validation after each patch. Mark physical boot, root-manager behavior, touch and suspend/resume unverified until tested on the actual phone.

This is a process/status update; it does not claim a new kernel build or device boot.


### AOP QMP shared-consumer inventory — 2026-12-16

- Directly inspected the pinned Beryllium 5.4.302 and ROM 4.9.337 SDM845 DTS files plus the 5.4 GMU/QMP source. The qmp_aop provider is shared by debugfs, QDSS AOP clock and remoteproc/PIL consumers (MSS, ADSP, SLPI, SPSS and CDSP); the A6xx GMU is another mailbox client using struct qmp_pkt.
- The 5.4 node contract is message RAM 0x0c300000/0x100000, IRQ register 0x1799000c/4, SPI 389 rising edge, mask 1, descriptor offset 0, one mailbox cell. This is source-level evidence, not proof of runtime firmware ownership on the user's device.
- Safety consequence: no standalone GPU-only QMP import and no parallel AOSS/QMP handler. The next design must preserve all active clients and AOSS QDSS clock, power-domain and cooling semantics under one coherent transport/resource owner.
- No QMP code or DTS change was made. KGSL remains blocked pending a complete target-client mapping and a single-owner design.


### Target AOSS/QMP ownership audit update — 2026-12-16

- Inspected pinned target qcom_aoss.c and sdm845.dtsi. Target AOSS QMP maps 0x0c300000/0x100000, uses &apss_shared mailbox channel 0 for its doorbell, requests GIC SPI 389 with IRQF_ONESHOT, negotiates protocol version 1 and owns message-RAM transactions.
- The same target driver registers QDSS clock, power-domain and cooling services; target DTS references the provider for remoteproc load-state domains and CoreSight clock paths.
- Donor 5.4 msm_qmp.c exposes a distinct mailbox-controller / struct qmp_pkt API. It is not a drop-in replacement for target AOSS string-message protocol. No second IRQ handler, message-RAM owner or speculative adapter is added.
- PASS: source-level ownership map for target AOSS and donor QMP API completed. BLOCKED: compatible GMU packet transport not yet proven against target 5.10; KGSL integration remains gated. NOT TESTED: AOSS/GMU runtime handshake on device.
- Keep Image.gz deferred. Continue target KGSL source inventory and identify whether a compatible packet transport already exists before implementation.


### Latest verification and corrected status — 2026-12-16

- Full kernel build run 49688813856: **SUCCESS** on framework commit 4e663d24535d162a5489d92cc3fbb8bc7b9e09ad. Build log confirms BakaSU v4.2.0-rc3 kernel objects were compiled and archived in drivers/kernelsu/built-in.a; the full vmlinux link completed with --no-undefined and the Beryllium DTB was generated. Image.gz remains deferred. This is compile/DTB evidence only, not physical boot or working root manager.
- Source/framework audit run 49693535111: **SUCCESS** on commit e25cffe84cbd31a718324c895e02e0b618bfcedc. All steps passed: pinned Linux source completeness, BakaSU Manual Hook preparation/checks, GPU/Android ABI audit, AnyKernel3 template, build scripts and source manifest. Artifact: SynThink-5.10-GPU-ABI-source-audit (16952516747).
- Branch head after latest documentation updates: see current work/full-source-bootstrap ref. QMP audit was expanded after the source-audit run; docs-only commits do not imply a new compile.
- BakaSU status is now **source integration + object compile PASS; manager handshake / su grant / module runtime NOT TESTED**. Magisk remains a separate ramdisk/boot-image task and is NOT TESTED.
- LZ4 v1.11.1 remains **host CLI/tooling PASS** at immutable commit aa4647fad575d01a874aaaadcdbe8e6a40e072f5; kernel in-tree lib/lz4 intentionally remains kernel-adapted and unchanged. No claim of kernel codec upgrade or boot decompression test.
- AOSS/QMP correction: target qcom_aoss.c and qcom,sdm845-aoss-qmp already exist and own message RAM, doorbell channel, IRQ, QDSS clock, power domains and cooling. Missing piece is a target-compatible bridge/provider for the donor 5.4 GMU struct qmp_pkt mailbox API. KGSL remains BLOCKED; no second QMP owner added.
- No new kernel compile was launched by the docs-only updates. No physical boot or runtime hardware tests are claimed.


### QMP IRQ/resource conflict proof — 2026-12-16

- Donor 5.4 qmp_mbox requests SPI 389 using IRQF_TRIGGER_RISING | IRQF_SHARED and maps message RAM 0x0c300000/0x100000 plus IRQ register 0x1799000c/4.
- Target 5.10 qcom_aoss maps the same message RAM and requests SPI 389 with IRQF_ONESHOT but without IRQF_SHARED. A naive dual-driver enable is invalid because all handlers on a shared IRQ must request sharing; changing the flag alone would still leave two protocol state machines accessing the same message RAM.
- Target and donor both use an APSS shared mailbox channel for doorbell notification, but that does not resolve the receive IRQ/message-RAM conflict.
- QMP next action is a single-owner migration/adapter design with all AOSS QDSS, power-domain, cooling, remoteproc, CoreSight and GMU client semantics preserved. No driver or DTS enablement has been attempted.


### GPU path distinction audit — 2026-12-16

- Target 5.10 includes DRM/MSM Adreno A6xx (a6xx_gpu.c + a6xx_gmu.c), with PAS/ZAP secure loading, SMMU page-table updates, GMU HFI/OOB control and OPP/devfreq support. This path does not use the donor KGSL GMU qmp_pkt mailbox interface.
- Arrosos13 proprietary 32/64-bit libgsl.so exposes KGSL-specific ioctls; target DRM/MSM is not a drop-in KGSL UAPI replacement. Donor 5.4 KGSL remains a separate backport path with QMP/AOP, SCM/PAS, clock, SMMU and DMA-BUF/ION dependencies.
- PASS: target source path identified and distinguished. BLOCKED: Android vendor KGSL/SDE ABI closure. NOT TESTED: GPU initialization/rendering on device. No GPU source/config/DTS changes made.


### Android 13 memory-management baseline — 2026-12-16

- Target defconfig/build log already confirms PSI, MEMCG, MEMCG_SWAP, Binder/BinderFS, UCLAMP and Energy Model. Legacy staging Android lowmemorykiller driver is absent; keep Android 13 userspace lmkd + PSI/memcg instead of adding duplicate legacy LMK.
- Target defconfig was missing ZSMALLOC and ZRAM although the Beryllium 5.4 donor enables both. Added a minimal build-script config overlay: built-in ZSMALLOC + ZRAM, then olddefconfig and explicit fail-closed assertions for SWAP, PSI, MEMCG, MEMCG_SWAP, ZSMALLOC, ZRAM and CRYPTO_LZ4.
- This is not a runtime tuning policy. It does not select zRAM size, swap priority, swappiness or compression algorithm, and it does not prove reduced stutter. Device-side lmkd/zRAM setup and pressure/latency benchmarks remain pending.
- New full build is required to prove the zRAM objects compile and the config resolves; until its run finishes, mark zRAM build status PENDING. No Image.gz produced.



## Build #187 and memory-management verification — 2026-12-16

- Build [49697748464](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748464) completed **SUCCESS** on commit `187f2596cad3f958ad3ab9606a37bb0172265a17`. Every build step passed, including pinned submodule checkout, toolchain setup, compilation, config/DTB checks and diagnostic artifact upload.
- The successful build produced `vmlinux` (324 MiB) and `sdm845-xiaomi-beryllium.dtb` (86 KiB). `Image.gz` remains deliberately deferred.
- Build #187 resolved `CONFIG_EXT4_FS=y`, `CONFIG_ZRAM=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_CRYPTO_LZ4=y`, `CONFIG_KSU=y` and BakaSU Manual Hook configuration. Build log confirms `mm/zsmalloc.o`, `drivers/block/zram/zcomp.o` and `drivers/block/zram/zram_drv.o` are included in built-in archives, and BakaSU objects are archived before the successful `vmlinux` link.
- This closes the previous zRAM **build-pending** item: kernel zRAM/zsmalloc objects compile and link. It does not configure or activate zRAM at runtime, set swap size/priority, or prove reduced stutter. Android userspace activation and pressure/latency benchmarks remain pending.
- Source Audit [49697748383](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748383) completed **SUCCESS** on the same commit. All steps passed: full source/submodule validation, BakaSU Manual Hook preparation, GPU/Android ABI source audit, AnyKernel3 validation and build-script/manifest checks.
- LZ4 v1.11.1 host CLI audit [49697748381](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748381) also completed **SUCCESS**. The kernel's in-tree LZ4 remains kernel-adapted and unchanged; this is not a kernel codec version upgrade.

## Thermal subsystem — SDM845 TSENS enablement stage

- Source comparison against the pinned Linux 5.10.3 target and Beryllium Linux 4.9 ROM baseline is recorded in [THERMAL_TSENS_AUDIT.md](THERMAL_TSENS_AUDIT.md).
- Target DTS already has the two SDM845 TSENS v2 controllers (13 + 8 sensors) and thermal-zone consumers; target driver source and QCOM_QFPROM dependency exist. Build #187 had `CONFIG_QCOM_QFPROM=y` but no `CONFIG_QCOM_TSENS`.
- Minimal config overlay now enables `QCOM_TSENS` and fails closed unless both `QCOM_QFPROM=y` and `QCOM_TSENS=y` resolve. Commit: `b0871e152d65b404585bda743f01d495f64cad24`; audit documentation commit: `fe3f33af8cbf8a21b5e9d5c9172b06a59b118619`.
- **Pending:** a fresh CI build must prove TSENS objects compile/link and the generated DTB binds. Runtime temperatures, thermal IRQ/trips, cooling behavior, Android thermal HAL visibility and suspend/resume are not tested. No thermal limits or throttling policy have been relaxed.

## Verified checkpoint update — 2026-12-16

- Build #187: [run 49697748464](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748464) SUCCESS on repository commit `187f2596cad3f958ad3ab9606a37bb0172265a17`; `vmlinux` + Beryllium DTB and diagnostic artifact ID `16954341472` uploaded. Image.gz was intentionally deferred.
- Source Audit #467: [run 49697748383](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748383) SUCCESS on the same repository commit; recursive source, BakaSU Manual Hook preparation, GPU/Android ABI audit, AnyKernel3 and manifest/script gates passed.
- LZ4 Audit #8: [run 49697748381](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748381) SUCCESS; upstream v1.11.1 CLI round-trip passed, kernel in-tree LZ4 unchanged.
- The branch subsequently advanced beyond the tested commit. The latest branch comparison showed eight commits ahead of `187f2596...` before the progress-note commit. In particular, `.github/scripts/build-beryllium.sh` now includes the QCOM_TSENS config overlay and fail-closed assertions, as recorded in `docs/THERMAL_TSENS_AUDIT.md`. That newer overlay has NOT yet been verified by a fresh build; do not mark TSENS as working.
- Full current audit and next gates: `docs/PROGRESS_2026-12-16.md` and `docs/BUILD_187_SOURCE_STAGE_AUDIT.md`.

## Current gate summary

| Area | State |
|---|---|
| Pinned Linux 5.10.3 source / recursive submodules | SOURCE AUDIT PASS on 187f2596; newer branch changes need re-audit |
| vmlinux + Beryllium DTB | BUILD PASS on 187f2596; newer branch build-script changes need fresh build |
| Arrosos13 Linux 4.9 boot | NOT TESTED |
| KGSL A630 / SDE / legacy ION | BLOCKED; source/API/provider closure ongoing; no port integrated |
| Reserved memory / bootloader FDT / firmware ownership | BLOCKED |
| TSENS | source and config overlay prepared; fresh build and runtime probe pending |
| USB host/dual-role, Type-C, charging | NOT CLOSED |
| Camera ISP/ICP and firmware | NOT CLOSED |
| NVT / FTS panel-specific operation | NOT VERIFIED |
| BakaSU manager/root grant | kernel Manual Hook prepared; runtime not tested |
| Magisk | NOT TESTED |
| LMK/zRAM/CPU/GPU performance and stutter | config prerequisites only; runtime tuning not accepted |
| Image.gz / boot image / flashable ZIP | DEFERRED |
| Physical POCO F1 boot | NOT TESTED |

Do not promote a config overlay or a source-audit result to subsystem PASS. The next blocking work remains KGSL A630/GMU provider and UAPI closure, with a fresh build/source audit required against the current branch before accepting the TSENS overlay.

## LLD parser CI correction — 2026-12-16

- Build run [49705555480](https://github.com/synarwars/SynThink-5.10/actions/runs/49705555480) failed before kernel configuration/compile. The pinned Neutron LLD 24.0.0 toolchain installed and reported correctly; failure was limited to `git apply --check` for the first version of `0002-kbuild-lld-version-parser-clang-git-suffix.patch`.
- Root cause: incorrect unified-diff hunk start/count in the new patch, not a kernel compiler or source error.
- Corrected patch hunk to match the exact pinned Linux 5.10.3 `scripts/lld-version.sh` context (`@@ -9,9 +9,12 @@`) in commit `b599593ff9f06f059624aec3c516c2365d28ea6c`.
- Added a build-script note to trigger CI on commit `6ac032a12c13554cc74b596d8af8c7ff701331b2`.
- Revalidation build: run [49706197249](https://github.com/synarwars/SynThink-5.10/actions/runs/49706197249), currently in progress at checkout; full-source audit run [49706197318](https://github.com/synarwars/SynThink-5.10/actions/runs/49706197318), queued. No success is claimed until both runs finish.
- LLD expected parser result for Neutron LLD 24.0.0 is `240000`; CI must prove the patch applies, parser emits a numeric 5/6-digit version and the kernel compile passes.
- Prior successful compile checkpoint remains Build #189, run [49700790819](https://github.com/synarwars/SynThink-5.10/actions/runs/49700790819), which produced `vmlinux` and the Beryllium DTB. This does not prove ROM 4.9 boot or hardware operation.

## Current execution state

- [x] Corrected the LLD unified-diff hunk and committed the fix.
- [ ] Verify corrected patch application and parser output in CI.
- [ ] Complete fresh `vmlinux dtbs` build after parser fix.
- [ ] Re-inspect resulting config, DTB, checksums and diagnostic artifact.
- [ ] Update the compatibility matrix from the actual generated outputs.
- [ ] Continue with reserved-memory/DTB contract, KGSL provider closure, panel-specific FTS/NVT, USB/charging, camera and runtime driver dependencies.
- [ ] Keep `Image.gz`, boot repacking and flashable packaging deferred.



## Build #189 DTB and ROM FDT comparison — 2026-12-16

- Build #189 run [49700790819](https://github.com/synarwars/SynThink-5.10/actions/runs/49700790819) generated `vmlinux` and the Beryllium DTB; artifact ZIP, `vmlinux` SHA-256 and DTB SHA-256 verified against the manifest.
- Direct binary FDT comparison against Arrosos13 boot-compatibility artifact `16933861045` confirms both FDTs identify board ID 0x45 / subrevision 0. This is static DTB identity, not a physical board readout.
- Build #189 XBL reservation is `0x85d00000 + 0x200000`, matching the ROM MP v2.1 candidate.
- Current Build #189 reservation comparison: 15 exact start+size matches; 4 ROM regions without exact matches (removed-region, splash, ramoops, ramdump framebuffer); 5 build-only ranges (four split removed-region children and RMTFS). The ROM removed-region ends at 0x8a900000 while kernel split ranges extend to 0x8ab00000; overall memory contract remains BLOCKED.
- Direct compatible diff confirms ROM KGSL/GMU/SDE, vendor IPA, camera CSIPHY/CCI/sensors, MSM VIDC and AOP `qcom,qmp-mbox` are absent or replaced by different mainline bindings in Build #189. Touch differs: ROM NVT + FTS; Build #189 `novatek,nt36525` candidate and no FTS.
- BakaSU symbols `ksu_handle_execveat`, `ksu_handle_faccessat`, `ksu_handle_setuid`, `ksu_handle_sys_read` and initialization symbols are present in Build #189 `vmlinux`. This is link evidence, not runtime root validation.
- Detailed local report: `BUILD_189_DTB_AUDIT.md` and `ROM_DTB_COMPATIBLE_DIFF_BUILD189.md` in the audit notes bundle.

## LLD parser patch retry history — 2026-12-16

- Build #194 `49705555480`: initial hunk offset mismatch.
- Build #195 `49706197249`: corrupt hunk line count.
- Build #197 `49706712428`: hunk started too early.
- Build #198 `49707143574`: hunk still started too early because the source has 12 lines of leading comments before the first represented context line.
- Corrected patch header to `@@ -13,8 +13,12 @@` in commit `7fcf10d9a0759e51aa92c9dd8c25ba8059db28fe`. Exact-source local test passes `git apply --check` and returns LLD version `240000` for Neutron LLD 24.0.0.
- Fresh Build #199 run [49707600489](https://github.com/synarwars/SynThink-5.10/actions/runs/49707600489) and source audit #490 [49707600442](https://github.com/synarwars/SynThink-5.10/actions/runs/49707600442) are the current CI validation pair. Source audit #490 has completed successfully; Build #199 is still running. No LLD CI pass is claimed until Build #199 completes.


## CI revalidation and touchscreen extension — 2026-12-16 03:20 UTC

- Branch head checked: `5aaed1f4a491fa56cd8dd059098a292c73d22996` on `work/full-source-bootstrap`.
- Source Audit #491, run [49708318268](https://github.com/synarwars/SynThink-5.10/actions/runs/49708318268): **PASS**. All 10 workflow steps completed, including pinned source completeness, BakaSU Manual Hook preparation/Kconfig resolution, GPU/Android ABI audit, AnyKernel3 validation and build-script/manifest checks. The artifact confirms the target has DRM/MSM but no KGSL Kconfig, Makefile or UAPI integration. This is source/framework validation only.
- Build #201, run [49708318244](https://github.com/synarwars/SynThink-5.10/actions/runs/49708318244): **IN PROGRESS** at the full `vmlinux + Beryllium DTB` compile stage. Checkout, pinned source validation, host dependencies, Neutron Clang/LLVM installation and toolchain report steps have passed. Current compiler log shows ongoing object compilation and no terminal result yet. Do not mark LLD normalization or build as PASS until the job finishes and its config/DTB/artifact checks pass.
- LLD normalization helper is now exercised by the actual runner far enough to reach kernel compilation; this establishes that the previous patch-application failure is passed in this run. Final parser/config assertion and full build remain pending.
- FTS upstream cross-check: upstream Linux patch series adds `focaltech,ft5452` and `focaltech,ft8719` compatibles to `edt-ft5x06`; the POCO F1 EBBG DTS uses FT8719. This is a generic-driver option distinct from the legacy ROM vendor driver matching `focaltech,focal` / donor-specific `focaltech,fts_ts`. Do not alias those compatible strings or enable FT5452 on Beryllium without chip evidence. References: https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html and https://android.googlesource.com/kernel/common/+/9c39d5ab450f7181775957000f4aff33bfef9f7b/drivers/input/touchscreen/edt-ft5x06.c
- Touchscreen decision: keep FTS optional and disabled in the production baseline until physical panel/controller ID is known. FT8719 is an upstream Beryllium EBBG variant reference; FT5452 is a supported generic driver variant but not currently established as a POCO F1 board population. NVT and FTS are panel alternatives and share board resources in donor DTS; do not bind both blindly.
- No new hardware driver code was merged in this checkpoint. KGSL/AOP/secure memory/ION, display SDE, camera, charging, USB role, thermal and memory/LMK remain open dependency gates. `Image.gz` remains deferred.


## Build #201 completed — 2026-12-16

- Run [49708318244](https://github.com/synarwars/SynThink-5.10/actions/runs/49708318244), commit `5aaed1f4a491fa56cd8dd059098a292c73d22996`: **SUCCESS**. All 12 job steps passed, including full pinned source checkout, toolchain checks, LLD normalization, `vmlinux + sdm845-xiaomi-beryllium.dtb` compile, config/DTB validation and artifact upload.
- LLD parsed as `CONFIG_LLD_VERSION=240000`; the previous patch-application failure is resolved for this build.
- Diagnostic artifact `SynThink-5.10-beryllium-build-diagnostics`, artifact ID `16957729614`, ZIP SHA256 `07a67d77a685bdd79ce62747efa5f52225e29ca92f4ad65fa1413aef821132df`; ZIP CRC verified locally.
- Source commit inside artifact: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`; BakaSU submodule: `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`; AnyKernel3: `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`.
- Artifact SHA256: `vmlinux=3733053efe99dda8a08848bd6fcb1a6ef6519bf665591ea45f34dffcbd0f94dd`; `sdm845-xiaomi-beryllium.dtb=aabfaec7dd6852df1d81393b795a48429edfe2fa7b19b59542a33521d72da540`. Both match the artifact manifest.
- `nm vmlinux` confirms linked BakaSU Manual Hook symbols: `ksu_handle_execveat`, `ksu_handle_execveat_ksud`, `ksu_handle_faccessat`, `ksu_handle_setuid`, `ksu_init_rc_hook`, `ksu_init_symbol_resolver`. This is built-in symbol evidence, not manager handshake, root grant, Magisk compatibility or runtime boot proof.
- Config facts: `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KALLSYMS_ALL=y`, `CONFIG_COMPAT=y`, `CONFIG_NT36XXX=y`, `CONFIG_DRM_MSM=y`, `CONFIG_QCOM_TSENS=y`, `CONFIG_ION=y`, `CONFIG_ZRAM=y`, `CONFIG_PSI=y`, `CONFIG_MEMCG=y`, `CONFIG_USB_DWC3=y`, `CONFIG_USB_ROLE_SWITCH=y`. However `CONFIG_MODULES` is disabled, `CONFIG_USB_DWC3_HOST` and `CONFIG_USB_DWC3_DUAL_ROLE` are disabled, and `CONFIG_TOUCHSCREEN_EDT_FT5X06` is disabled. The built DTB contains `novatek,nt36525` and no FocalTech compatible. These are known scope gaps, not hidden PASS items.
- Build log has non-fatal compiler warnings (including NVT unused `finger_cnt`, USB gadget warnings and general clang 24 diagnostics); no compile error/fatal error/undefined reference was found in the completed log. Warnings need triage before release-quality acceptance.
- Source Audit #491, run [49708318268](https://github.com/synarwars/SynThink-5.10/actions/runs/49708318268): **SUCCESS**. It remains a source/framework audit, distinct from Build #201.
- **Important scope:** this proves a reproducible `vmlinux + DTB` build for the pinned source/config only. It does not prove the kernel boots on Arrosos13 Linux 4.9, that the DTB matches every Beryllium panel, or that any subsystem works on hardware. `Image.gz`, ramdisk integration, packaging and flashing remain deferred.

## Touchscreen DT2W / DT2S investigation — 2026-12-16

- The target generic `nt36xxx.c` defines `NT36XXX_CMD_ENTER_WKUP_GESTURE=0x13`, but the symbol is unused. Its current suspend path disables the IRQ, sends `NT36XXX_CMD_ENTER_SLEEP=0x11`, and asserts reset; it has no wake-gesture reporting or IRQ-wake path. Therefore NVT double-tap-to-wake is **not implemented** by the current target generic driver.
- The generic target FocalTech EDT driver is disabled in config and only matches EDT/FT6236 compatible strings; it does not match the ROM vendor `focaltech,focal` or generic `focaltech,ft8719` / `focaltech,ft5452`.
- Upstream 2024 patch adds FT5452 (5 contacts) and FT8719 (10 contacts) IDs/OF match to `edt-ft5x06`; FT8719 is explicitly documented for POCO F1 EBBG, FT5452 for Shift6mq. This is source support, not wake-gesture support.
- Upstream RFC dated 2026-11 adds a gesture input device and DT event nodes for the EDT driver, but its driver patch sets `has_wake_gestures` only for FT5452. It does not establish FT8719 DT2W. RFC status means it must be reviewed/backported cautiously, not blindly imported.
- The Beryllium 4.9 vendor FTS/NVT drivers have vendor gesture/notifier paths, but the 5.10 target lacks the same Xiaomi DRM notifier API. NVT generic target has no gesture implementation. Do not add a fake wake event or claim DT2W based solely on `wakeup-source`.
- DT2S (double-tap-to-sleep) is normally a display/userspace action that blanks the panel; kernel touchscreen driver alone cannot safely implement it without Android input gesture policy and display/panel power sequencing. Treat it separately from DT2W wake.
- Detailed matrix: `docs/TOUCHSCREEN_GESTURE_DT2W_AUDIT.md`.


## Optional FTS generic driver stage — 2026-12-16 03:35 UTC

- Build #201 is now confirmed **PASS** (run 49708318244, all 12 steps), including `vmlinux` and Beryllium DTB. Artifact and checksum details are recorded above and in `docs/TOUCHSCREEN_GESTURE_DT2W_AUDIT.md`.
- A separate optional patch `patches/touchscreen/0001-edt-ft5452-ft8719-match.patch` adds I2C IDs and OF matches for FT5452 (5 points) and FT8719 (10 points) to generic `edt-ft5x06`, plus the DT binding entries. It reuses the target driver's existing 5-point and 10-point data profiles, matching the upstream 2024 patch's behavior.
- Build script now applies this patch in the disposable kernel workspace, enables `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`, and asserts both compatible strings and Kconfig selection. No FocalTech DTS node is enabled; the current NVT Tianma path remains the active baseline.
- Build #204, run [49711001066](https://github.com/synarwars/SynThink-5.10/actions/runs/49711001066), commit `f395a328152bd591ed359dccc4b275ccf92318d8`: currently installing pinned Neutron Clang after checkout, source pin verification and host dependency setup passed. The FTS patch application and compile have not yet been verified.
- Source Audit #505 was cancelled by a subsequent push while checking out; do not treat it as PASS. Build #204 is the active validation gate.
- The exact Aozora 4.9.337 donor gesture flow is now recorded in `docs/TOUCHSCREEN_GESTURE_DT2W_AUDIT.md`: NVT uses host command 0x13, IRQ wake and separate gesture packet parsing, but also Xiaomi DRM blank/panel-reset hooks. FTS vendor driver uses double-click ID 0x24 and the same family of display-notifier dependencies. These cannot be copied in isolation.


## FTS patch validation retry — 2026-12-16 03:37 UTC

- Build #204, run [49711001066](https://github.com/synarwars/SynThink-5.10/actions/runs/49711001066): **FAIL** before kernel compilation. Exact error: `git apply` reported a corrupt unified diff at line 35 in the new EDT binding patch. This was a patch hunk line-count error, not a C compiler or driver failure.
- Corrected the binding hunk from an incorrect 6/8 count and line offset to the actual target YAML range `@@ -40,5 +40,7 @@`. The driver C hunks retain their verified 6/8 counts.
- Build #205, run [49711439953](https://github.com/synarwars/SynThink-5.10/actions/runs/49711439953), is now running against corrected patch commit `b0676710058051cf1836f528e0b72b927e29ef05`. Patch application, FTS Kconfig selection and compile are pending. Do not mark FTS support PASS until the run completes and the artifact config/symbols are inspected.
- Build #201 remains the last successful baseline build. The optional FTS patch is isolated and does not modify the active Beryllium DTS.


## Verified continuation checkpoint — 2026-12-16 03:46 UTC

Branch and validation scope:
- Working branch: `work/full-source-bootstrap`.
- Latest source-audit head: `a75f0d4f2f2c71d69956ec0f4c4fb35988e58740`.
- Kernel source remains pinned to `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- Build #205: [run 49711439953](https://github.com/synarwars/SynThink-5.10/actions/runs/49711439953), tested code commit `b0676710058051cf1836f528e0b72b927e29ef05`, **SUCCESS**; all 12 job steps passed.
- Source Audit #509: [run 49711488519](https://github.com/synarwars/SynThink-5.10/actions/runs/49711488519), tested current branch head `a75f0d4f2f2c71d69956ec0f4c4fb35988e58740`, **SUCCESS**; all 10 job steps passed.
- Build #205 compiled `vmlinux` and the current Beryllium DTB. The log explicitly says `Image.gz` remains deferred. Artifact ID: `16960217286`.
- Build #205's resolved config includes `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`, and `CONFIG_TOUCHSCREEN_NT36XXX=y`. Build logs show compilation of the EDT FocalTech object, NVT NT36xxx object, and BakaSU built-in objects. This is a compile/config pass, not runtime validation.
- Source Audit #509 re-resolved the pinned BakaSU v4.2.0-rc3 Manual Hook configuration and release Kbuild dry-run successfully. It also confirms the pinned GPU source audit result: no `drivers/gpu/msm`, no `CONFIG_QCOM_KGSL`, no KGSL Kconfig/Makefile entries, and no KGSL UAPI in the pinned target source.

### Corrected FTS patch result
- Build #204 (run `49711001066`) failed before compilation because the EDT binding patch had an invalid unified-diff hunk count.
- The binding hunk was corrected to the target YAML context; Build #205 then passed, compiled `edt-ft5x06.o`, and retained the FT5452/FT8719 Kconfig selection.
- Scope is limited to generic EDT driver I2C/OF match entries and binding compatibles `focaltech,ft5452` / `focaltech,ft8719`. No FocalTech node is enabled in the active Beryllium DTS. The ROM's vendor-compatible `focaltech,focal` is not made equivalent by this patch. FT8719/FT5452 probe, firmware, panel wiring, IRQ/reset/power, suspend/resume and wake gestures remain unverified.
- NVT is still the active Tianma candidate path. Its generic driver does not implement DT2W; DT2S remains a userspace/display-policy path. Do not claim either gesture is working.

### BakaSU and Magisk
- BakaSU v4.2.0-rc3 is now source-prepared, config-resolved and compiled into the successful Build #205 `vmlinux` through Manual Hook. The build log contains compiled `drivers/kernelsu` objects and the pinned version string.
- BakaSU manager handshake, root grants, module install/mount behavior, SELinux behavior and reboot behavior are **not** device-tested.
- Magisk is separate boot-ramdisk integration and remains **not tested**. Do not infer Magisk compatibility from BakaSU.

### LZ4
- Upstream LZ4 v1.11.1 host CLI audit has passed its pinned-tag, build and compression/decompression round-trip checks.
- Kernel-adapted `kernel/lib/lz4` remains unchanged. No userspace LZ4 source was copied over kernel codec files; no handset boot-decompressor test is claimed.

### Next stage — KGSL A630 provider closure (not yet implemented)
1. Keep the successful Build #205 source/config checkpoint intact.
2. Close the real Qualcomm AOP QMP mailbox transport (controller, packet ABI, DT resource/IRQ ownership and channel) before importing GMU code.
3. Design and verify secure GPU memory assignment/VMID permissions, cache maintenance and rollback; `qcom_scm_assign_mem()` is not assumed equivalent to the donor secure-buffer API.
4. Close vendor ION UAPI/heap IDs/CP_PIXEL and 32-bit compat layout, not just generic ION availability.
5. Finish KGSL SMMU context-bank/pagetable/fault handling and firmware MDT/PAS/ZAP ownership against the ROM DTB's reserved-memory map.
6. Only after provider dependencies are closed, prepare a small isolated KGSL A630 compile patch. Do not add fake clock, mailbox, secure-memory, IOMMU or firmware stubs.
7. Keep SDE/DRM display ownership as a separate decision; do not bind competing display stacks to the same hardware.

### Remaining release/boot blockers
- No physical POCO F1 boot test; no bug-free or boot-safe claim.
- ROM 4.9 vendor/HAL ABI and exact bootloader-selected DTB/reserved-memory ownership remain open.
- Only a limited Beryllium DTB configuration is compiled; all board/panel variants are not established.
- KGSL/Adreno 630, SDE/display HAL, camera/media, charger/fuel gauge, full USB role/charging, complete thermal policy, NVT/FTS runtime, DT2W/DT2S, Magisk and hardware root behavior remain open.
- Image.gz, boot-image repacking and flashable packaging remain deferred.


## Continuation checkpoint — 2026-12-16 04:xx UTC

- Latest source audit run [49714573277](https://github.com/synarwars/SynThink-5.10/actions/runs/49714573277) completed **SUCCESS**; all 10 steps passed on branch head `6959a9143acc52e389b45037a17ae232d836dbf2`.
- Kernel build baseline remains Build #205 [49711439953](https://github.com/synarwars/SynThink-5.10/actions/runs/49711439953) **SUCCESS**; do not mistake source-audit success for a new kernel compile.
- Completed additional source-level KGSL Stage C QMP ownership audit against target AOSS and Beryllium 5.4 donor. Confirmed shared AOP message RAM `0x0c300000/0x100000`, shared GIC SPI 389, incompatible IRQ sharing flags, and target AOSS's additional QDSS clock/power-domain/cooling responsibilities. Dual-driver MSM_QMP import is rejected; no target source/DTS modified. Detailed report: `docs/KGSL_STAGE_C_QMP_TRANSPORT_AUDIT.md`.
- Updated `docs/KGSL_QMP_MAILBOX_AUDIT.md` and `docs/KGSL_API_DEPENDENCY_MATRIX.md` with the provider ownership decision.
- Rechecked LZ4 upstream tag ref: `v1.11.1` resolves to `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`. Updated `docs/LZ4_COMPATIBILITY_PLAN.md`; kernel in-tree codec remains unchanged.
- BakaSU v4.2.0-rc3 Manual Hook remains compile-verified, not device/runtime verified. Official integration guidance confirms Manual Hook is the non-GKI-compatible route; keep `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`, but still test manager/root/module behavior on device.
- Still not implemented: KGSL driver/UAPI, GMU bridge/provider, secure-buffer SCM region assignment, legacy MSM ION/heap ABI, 32-bit sparse/compat ioctl gaps, SMMU context-bank mapping, firmware ZAP reserved-memory integration.
- Also pending: ROM 4.9 boot/vendor ABI proof, panel identification, FTS/NVT hardware probe and DT2W/DT2S, SDE/HWC, camera/media, USB/charging, thermal, Magisk ramdisk, physical boot and stability testing.
- `Image.gz` remains deferred.


## KGSL Stage D secure-buffer SCM audit — 2026-12-16

- Completed exact target/donor source comparison: target `qcom_scm_assign_mem()` supports one contiguous region descriptor; donor adds `qcom_scm_assign_mem_regions()` for arrays of SG regions and caller-prepared source/destination descriptors.
- Donor KGSL protected allocation uses `hyp_assign_table()` for `VMID_CP_PIXEL`; secure-buffer batches SG entries, DMA maps descriptor buffers, and tracks inaccessible pages via `SECURE_PAGE_MAGIC`.
- A naïve loop over target `qcom_scm_assign_mem()` is unsafe because partial batch failure can leave mixed ownership. Cache/DMA alignment, source VMID updates, rollback and page accessibility semantics must be preserved.
- New report: `docs/KGSL_STAGE_D_SECURE_BUFFER_AUDIT.md`; existing `docs/SECURE_BUFFER_SCM_COMPATIBILITY_AUDIT.md` updated with exact source blobs and findings.
- No target SCM code, secure-buffer provider, Kconfig/Kbuild or DTS node was modified. Protected KGSL memory remains blocked/unverified.


## Stage E — ION ABI and legacy userspace compatibility (2026-12-16)

- [x] Compared pinned Linux 5.10.3 target ION and Beryllium 5.4 donor.
- [x] Generic `include/uapi/linux/ion.h` is byte-identical (blob SHA `371e44662755322ca39e74c47e8882c6099d241f`).
- [x] Confirmed target lacks Qualcomm `msm_ion.h`, `msm_ion_ids.h`, `CONFIG_ION_LEGACY`, `compat_ion.c/.h`, and `ion_legacy.h`.
- [x] Recorded donor Beryllium legacy heap masks, CP_PIXEL (BIT 19), secure flag (BIT 31), MSM heap types and vendor ioctl IDs.
- [x] Added detailed report `docs/KGSL_STAGE_E_ION_UAPI_AUDIT.md` and updated `docs/KGSL_API_DEPENDENCY_MATRIX.md`.
- [ ] Confirm heap IDs/reserved-memory nodes against the exact Arrosos13 ROM/vendor DT and userspace.
- [ ] Port complete MSM ION + legacy ioctl/compat path; run 32-bit and 64-bit ABI probes.
- [ ] Integrate secure CP_PIXEL only after Stage D SCM/HYP ownership closure.
- [ ] KGSL DMA-BUF import/export, mmap/cache and secure-buffer runtime tests.

Stage E is a **source audit pass only**, not a port or compile pass. No kernel source, Kconfig, Kbuild or DTS was changed. Do not mark ION/KGSL ready.

## Updated commit ledger

- Stage E report: `f7bd1c35bde790fe3490ff93cf0960353c93d415`.
- KGSL API dependency matrix Stage E update: `cf2730cdb5ca21b04a98d8d70a5b9e138605dd5d`.
- Progress ledger update: pending commit immediately after this edit.

## Next framework — Stage F SMMU/IOMMU

Audit the exact donor-vs-target SMMU contract before any KGSL import: context-bank allocation, domain/page-table format, TTBR/ASID, secure vs non-secure domains, fault IRQ/handler ownership, DMA mapping/attachment lifecycle, IOVA aperture, detach/unmap ordering, and GPU address-space integration. Preserve the target arm-smmu-qcom provider and avoid duplicate ownership of the same SMMU hardware. No KGSL source import until this dependency graph is closed.

## Device boot compatibility — explicit release gate

Linux 5.10 on a ROM whose vendor baseline is Linux 4.9 is a **goal, not a proven compatibility property**. Required gates include matching Beryllium DT/FDT and reserved-memory layout, vendor/userspace ioctl ABI, firmware interfaces, module symbol/version policy, first-stage filesystem and bootargs, init/SELinux behavior, and real device logs. Build success or a source-audit pass cannot establish bootability. Physical POCO F1 boot and suspend/resume tests remain NOT TESTED.
