# SynThink 5.4.302 reference for SynThink 5.10

Date: 2026-12-16

## Release and immutable asset pins

- Repository: https://github.com/synarwars/SynThink-5.4
- Release: https://github.com/synarwars/SynThink-5.4/releases/tag/source-5.4.302
- Release tag: `source-5.4.302`
- Release description identifies Linux 5.4.302 source for POCO F1 (Beryllium).
- Source archive: `SynThink-5.4-source.zip`, asset ID `875679405`, size `260863837` bytes, SHA-256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`.
- Known-working boot reference asset: `boot-working.img`, asset ID `874854676`, SHA-256 `b706c230efba7702c24122888465b1300c7c9f4daa6c8ca6842e3862c49ec2a9`.
- Same-ROM Linux 4.9 boot reference asset: `boot-4.9-gua.img`, asset ID `874821079`, SHA-256 `7ee552be8c2351a096c908ea99bf55dcf75a2b75fbf5509343a980aff5b68f5e`.
- Release also carries a KernelSU bugreport, a log archive, and an NTSYNC permission patch archive. These are supporting evidence, not substitutes for the source and boot image.

## Existing build evidence

The 5.4 repository build workflow is `.github/workflows/build.yml`. It downloads the pinned source archive and checks for the source root `beryllium_kernel_sdm845-rebase-exp` and `arch/arm64/configs/vendor/hydra_defconfig`. It also downloads both boot image assets and verifies their SHA-256 before extracting the known-working config from the embedded kernel config.

Verified successful build workflow runs:
- Build #124: [run 49400630604](https://github.com/synarwars/SynThink-5.4/actions/runs/49400630604), commit `0dd2ee53cd8d7c23c25af19fbccf86ff34f5e8d2`.
- Build #123: [run 49393269641](https://github.com/synarwars/SynThink-5.4/actions/runs/49393269641), commit `c5f1fd80903fadd06de8b236bf39c88a524f7648`.
- More recent build runs #198–#202 are failures during ongoing build-script/toolchain/archive-recipe maintenance; the latest #202 is not a passing build. The successful older runs prove the repository had a successful 5.4 CI build, but they do not by themselves prove that the release asset's exact commit is identical to those successful commits or prove physical boot.
- The user reports that the 5.4 kernel boots on the same Arrosos13 ROM. The released `boot-working.img` is a useful golden reference to inspect against `boot-4.9-gua.img`, but a CI success alone is not a physical boot test.

## New workflow in SynThink-5.10

Added `.github/workflows/synthink-54-reference-audit.yml` on branch `work/full-source-bootstrap`.

It:
1. Fetches release metadata from the 5.4 repository and checks exact tag, asset IDs, sizes and release-published SHA-256 digests.
2. Downloads the complete 260 MB source archive and both 64 MB boot images.
3. Verifies SHA-256 and ZIP CRC, validates safe extraction paths and extracts the source tree.
4. Checks the kernel version is exactly 5.4.302 and audits Beryllium DTS, KGSL, SDE, ION UAPI, UFS, DWC3, touch, thermal, camera, audio and remoteproc source presence.
5. Records the `hydra_defconfig` feature selections and boot image headers.
6. Publishes the full source ZIP as a downloadable GitHub Actions artifact (7-day retention) and the audit report (30-day retention).

Workflow URL:
https://github.com/synarwars/SynThink-5.10/actions/workflows/synthink-54-reference-audit.yml

## How to use this donor for 5.10

- Treat 5.4.302 as the primary Beryllium functional donor because it is closer to target 5.10 than 4.9 and already has the user's known-working ROM boot reference.
- Use the actual 4.9 Arrosos13 ROM kernel/source and boot image as the compatibility baseline, not the 5.4 donor's own vendor assumptions.
- Compare generated 5.4 working config and DTB to the exact ROM 4.9 FDT; separate board-specific memory reservations from driver source.
- Port in dependency order: KGSL/A630 and platform providers; SDE/display; ION/heap and DMA-BUF; UFS/ICE/ext4; touch panel; USB/Type-C/charger; thermal/CPU/memory; camera/audio/remoteproc; then root integration.
- Prefer transplanting a coherent subsystem plus its Kconfig/Makefile/UAPI/DTS/provider dependencies over copying isolated driver files.
- Preserve ROM-visible UAPI and compat_ioctl behavior. Do not copy the donor's full defconfig blindly.
- Any donor feature is still only a candidate until it compiles against the exact 5.10.3 target and is tested on the device.

## Current verification state

- Release metadata and exact asset hashes: **verified via GitHub release API**.
- Existing 5.4 workflow and source archive wiring: **inspected**.
- Successful 5.4 build CI runs #123 and #124: **verified**.
- Full source archive extraction and source inventory inside the new 5.10 workflow: **pending workflow result**.
- Direct proof of physical boot from CI: **not claimed**.
- Image.gz generation for the 5.10 project: **still deferred**.
