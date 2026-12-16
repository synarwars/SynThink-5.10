# SynThink 5.10 source manifest

This file is the source-of-truth for the external source trees pinned by this
repository. Update a pin only after reviewing the upstream diff and validating
compatibility with POCO F1 (beryllium).

## Kernel source

- Repository: https://github.com/pundiramit/linux
- Branch at selection: `beryllium-android-5.10`
- Pinned commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Kernel version: Linux 5.10 (verified from the upstream Makefile during CI)
- Defconfig: `arch/arm64/configs/beryllium_defconfig`
- Device tree: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`
- Integration: Git submodule at `kernel/`

## AnyKernel3 source

- Repository: https://github.com/osm0sis/AnyKernel3
- Pinned commit: `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`
- Integration: Git submodule at `packaging/AnyKernel3/`
- Device-specific SynThink notes/template: `packaging/anykernel3/`

The upstream AnyKernel3 source is a template dependency, not an approved
flashable SynThink release. The device installer still requires independent
validation of boot image format, partition path, DTB/DTBO handling, ramdisk
preservation, and recovery behavior on physical beryllium hardware.

## Toolchain

- Distribution: Neutron Clang via Neutron AntMan
- Clang release selector: `06092026`
- Catalogue record: https://github.com/Neutron-Toolchains/clang-build-catalogue/blob/main/06092026-info.txt
- Catalogue Clang version: `24.0.0git`
- LLVM project commit recorded by catalogue: `f42c87ba2c70219b1f4ad1f031a5b6a1ea6603fb`
- AntMan script commit: `0b32c45e3ad83a953b4bc3fd2feb4ad3cc87c1e8`
- Host OS target: Ubuntu 22.04; AntMan glibc compatibility patch is applied by the setup script.
- Cross compiler packages: Ubuntu AArch64 and ARM EABI GCC packages; versions are printed in CI.

## Build contract

- `ARCH=arm64`
- `CC=clang`, `LD=ld.lld`, `LLVM_IAS=1`; host tools use GCC to avoid passing LLVM-only flags to host compilation.
- `CROSS_COMPILE=aarch64-linux-gnu-`
- `CROSS_COMPILE_COMPAT=arm-linux-gnueabi-`
- Historical full-image baseline: Build #26 produced `Image.gz` + DTB (separate, immutable baseline).
- Main build target: `vmlinux modules dtbs`; Image.gz remains deferred. The main build workflow is manual-dispatch only and fetches the exact pinned Linux SHA.
- Work-branch structural staging target: `vmlinux` + Beryllium DTB only; `.github/workflows/build-5.10.yml` supports manual dispatch and a path-filtered push trigger for source/build-script changes. It does not generate or copy Image.gz.
- The main and staging workflows are separate; do not treat a staging run as a full main build.
- Build output is not considered boot-tested until a physical POCO F1 test passes.

## Source checkout

Use recursive submodule checkout:

```sh
git clone --recurse-submodules https://github.com/synarwars/SynThink-5.10.git
git submodule status --recursive
```

The Git submodule entries pin exact commits. The branch names above are
descriptive provenance; CI must build the pinned gitlink commits rather than
tracking a moving branch head.


## Latest verified compile checkpoint

- Build #180: https://github.com/synarwars/SynThink-5.10/actions/runs/49677600669
- Build #180 completed SUCCESS and produced `vmlinux`, Beryllium DTB, resolved config, module inventory and SHA256 manifest. It did not build `Image.gz` and is not a physical boot test.
- Build #180 predates the latest device-specific XBL and NVT reset-gpios patches; it is not a compile proof for the current patch set.
- Latest patch validation #11: https://github.com/synarwars/SynThink-5.10/actions/runs/49679682248 — SUCCESS against the exact pinned Linux 5.10.3 commit. NVT driver/schema and Beryllium-only XBL patches apply; shared `sdm845.dtsi` is unchanged.
- Latest full-source audit #380: https://github.com/synarwars/SynThink-5.10/actions/runs/49679428300 — SUCCESS. Later docs-only updates are being audited by #388.
- Kernel submodule commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Build #180 config includes `CONFIG_MODULES=y`, `CONFIG_TOUCHSCREEN_NT36XXX=y`, `CONFIG_DRM_MSM=y`, `CONFIG_EXT4_FS=y`, `CONFIG_F2FS_FS=y`, `CONFIG_KALLSYMS=y`, and `CONFIG_KALLSYMS_ALL=y`. Zero `.ko` files were emitted because no selected driver was set to `m`; ROM audit found no `modules.load` or vendor_dlkm modules. Drivers are built-in in this config.
- The current patch set is patch-application verified but not yet compiled. The main build workflow is manual-only; the next full build must be manually dispatched. The exact Arrosos13 vendor ABI/board closure is tracked in `docs/ARROSOS13_BOOT_CRITICAL_CLOSURE.md`.


## Build artifact completeness correction — 2026-12-16

- Build #180 verified out/vmlinux in the runner and generated its checksum manifest, but the uploaded diagnostic ZIP did not include the vmlinux file because the workflow collector copied only config, DTB, module inventory and SHA256SUMS.
- Fixed main workflow in commit a3160d215cc4536ce05809c1502238cefba1eddd: the verification step now requires out/dist/vmlinux and the artifact collector includes kernel/out/dist/vmlinux. This keeps the uploaded vmlinux available for independent checksum verification.
- The fix is workflow-only and manual-dispatch remains enabled. It has not yet been exercised by a new full build.


## LZ4 tooling

- Upstream CLI repository: https://github.com/lz4/lz4
- Release tag: `v1.11.1`
- Immutable commit: `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`
- Audit workflow: `.github/workflows/lz4-compat-audit.yml`
- Compatibility decision: upstream CLI is built and round-trip tested as a separate host tool. Do not replace the kernel-adapted `kernel/lib/lz4/` implementation with userspace upstream sources.
- The host CLI is not yet part of the current `vmlinux dtbs` build; evaluate its need when initramfs/Image packaging resumes.


## BakaSU kernel-side source

- Repository: https://github.com/Baka-SU/BakaSU
- Release tag: `v4.2.0-rc3`
- Immutable commit: `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`
- Integration: Git submodule at `third_party/BakaSU/`; kernel source is `third_party/BakaSU/kernel/`.
- Preparation: `tools/prepare_bakasu.py` creates the Kbuild symlink, adds Kconfig/Kbuild entries, applies reviewed Manual Hook call sites, and selects built-in Manual Hook in `beryllium_defconfig`.
- The script verifies the exact tag/commit and fetches complete BakaSU history for deterministic Kbuild version metadata. It never runs upstream `setup.sh`.
- Initial scope excludes Tracepoint hook and SUSFS. Magisk remains a separate boot-ramdisk integration/test path.


## Latest source-stage checkpoint — 2026-12-16

- Build #185: https://github.com/synarwars/SynThink-5.10/actions/runs/49695319280 — SUCCESS for pinned Linux 5.10.3, producing `vmlinux` and Beryllium DTB only; Image.gz remains deferred.
- Source audit #455: https://github.com/synarwars/SynThink-5.10/actions/runs/49695334474 — SUCCESS.
- Build artifact ID: `16954165149`; artifact SHA-256: `4bea7ce246e804157d1e742e311981dbc82fadf5d4bfcf34a9b972404069f050`.
- Artifact contents were independently inspected. DTB SHA-256 `aabfaec7dd6852df1d81393b795a48429edfe2fa7b19b59542a33521d72da540`; vmlinux SHA-256 `00cc24588546034c4a152b0b0ece5999c23294f7e3786a8b3f7a9e4b7ec6c9cb`.
- Generated DTB board ID `(69,0)`, MSM ID `(321,0x20001)`, and XBL reservation `0x85d00000 + 0x200000` were verified. 21 reserved-memory intervals had no pairwise overlap within the generated DTB.
- Full evidence: `docs/BUILD_185_SOURCE_STAGE_AUDIT.md` and `docs/BERYLLIUM_BOARD_RESERVED_MEMORY_AUDIT.md`.
- Important: build success and static DTB checks are not physical boot proof. ROM-vs-target reserved-memory ownership, exact bootloader-selected FDT, vendor ABI, graphics and hardware runtime remain open.


## Build #185 resolved-config audit

- Actual resolved configuration and subsystem gaps are recorded in `docs/BUILD_185_CONFIG_GAP_AUDIT.md`.
- Important distinction: generic DRM/MSM DSI, thermal, USB gadget, Type-C, and V4L2 symbols being enabled do not prove compatibility with Arrosos13's vendor KGSL/SDE, Qualcomm TSENS, PMIC charger/dual-role USB, or camera ISP stack.
- Known missing/unclosed items include KGSL/SDE/legacy ION vendor ABI, QCOM_TSENS, DWC3 host/dual-role, Qualcomm PMIC Type-C, charger/gauge provider, camera ISP/ICP chain, FTS binding/driver and runtime NVT probe.
- No config or driver was changed in this audit. These are blockers requiring source/DTS/firmware/API closure before device boot testing.


## Beryllium NT36672A NVT compatibility applicator

- Target source remains pinned to `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- The previous hand-authored `0002-nt36xxx-beryllium-nt36672a-optional-supplies.patch` was rejected by CI because its unified-diff headers/hunk counts were malformed. It has been removed.
- The reviewed source transformation is now implemented by `tools/apply_nvt_beryllium_patch.py`. The script validates exact original blocks, refuses partial/unexpected source states, and can run in `--check` mode without modifying the checkout.
- `.github/scripts/build-beryllium.sh` applies it only to the disposable pinned kernel checkout. Source Audit runs `--check` before the build. This changes the board DTS compatible to `novatek,nt36672a`, normalizes reset GPIO naming, adds the matching OF/schema compatible, and changes the generic NVT driver to optional VDD/VIO regulator handling.
- The transformation does not implement NVT DT2W/DT2S, vendor firmware upgrade, or LAB/IBB sequencing. Physical controller ID and rail correctness still require device validation.
\n\n## DTB structural audit tooling\n\n- Read-only parser: `tools/audit_beryllium_dtb.py`. It validates the generated Beryllium/SDM845 root identity, Adreno 630 node, reserved-memory presence, NVT node and DSI panel, and reports FTS/NVT compatible warnings. It is invoked by the staging build workflow after DTB generation and its JSON report is uploaded with diagnostics.\n- The checker is structural only; it does not compare the generated DTB with the installed Arrosos13 FDT or prove runtime probe/boot behavior.\n