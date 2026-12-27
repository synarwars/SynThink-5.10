# SynThink-5.10 CI checkpoint — 2026-12-27

## Latest verified state

Repository default branch `main` currently points to `a33d9c0f808a7b5f58920543fc578c08ebb48473` (`docs: record run 563 failures and KGSL experimental lane fix`). The earlier reported commits `6ca0b83` and `1ec6017` are ancestors, not newer than this head. Do not assume the later panel dependency fix `daf1e66` is present on current main: the current head history confirms it is an ancestor, but the panel DTS warning remains unresolved.

Latest full build inspected: [Build #566](https://github.com/synarwars/SynThink-5.10/actions/runs/51977445723), run ID `51977445723`, commit `a33d9c0`: **failure**. Latest scheduled autonomous-completion run [#37](https://github.com/synarwars/SynThink-5.10/actions/runs/52037643635) also failed; it is not a kernel build result.

## Run #566 evidence

- Host dependencies, pinned Neutron toolchain, Linux 5.10 source checkout, LZ4 v1.10.0 source/API audit, SSR/PIL donor fetch and initial RebaseExp donor staging completed.
- Main/original KGSL build step failed after producing an ARM64 Image (reported 128 MiB; SHA-256 `531083928c8e37f6b31e324dbfd0b5a8323f989b1c57ff2c1368b889b5b1bd30`). The strict DSI warning gate remains in the build step; no DTB matrix or recovery ZIP validation ran.
- The DTB profile audit reports **IDENTITY-ONLY PROFILES DETECTED**: at least two generated profiles have identical normalized hardware payloads. Five filenames/identity labels are not five complete board-revision hardware descriptions. Do not claim the five-board DTB work is complete until profile deltas are sourced and validated against matching ROM FDTs.
- Touch wake audit passes only its source-separation/fail-closed generic-DTS policy. It explicitly leaves legacy ROM compatible/firmware contract, panel-specific selection, DT2W runtime and DT2S policy open. It also notes DT2S is an Android display-on policy, not a kernel DT2W implementation.
- The isolated RebaseExp lane failed before compiling the donor: the Linux make system rejected the source tree as dirty and requested `make ARCH=arm64 mrproper`. The lane's build invocation must be inspected so a pristine disposable source tree is built with a clean, separate output directory. Do not run `mrproper` against a tree containing source overlays or donor evidence; use a fresh checkout/copy and verify source commit and donor SHA parity.
- The log shows the experimental lane reaches its own defconfig attempt, then reports the source-tree cleanliness error; no evidence exists that the semantic KGSL port compiled in this run. Donor parity remains a source-integrity check, not a successful compile.
- A Neutron toolchain host-glibc 2.35 vs minimum 2.43 warning appears. It is not the fatal diagnostic in this run; verify the documented `antman --patch=glibc` workaround in an isolated toolchain cache before adopting it.

## Required next actions

1. Recover the exact main-lane failure from `build.log` in artifact `SynThink-5.10-beryllium-build-diagnostics` (artifact ID `17923209602`) and preserve the strict DSI warning gate. Fix the actual DTS parent address/size-cell contract if the warning is confirmed.
2. Repair the experimental lane's clean source/output layout. Run `mrproper` only on a disposable fresh source checkout before applying overlays/ports; retain the pristine RebaseExp archive and 105-file hash manifest independently.
3. Execute the reviewed KGSL API port on the disposable compile tree and inspect its diff and resulting compiler diagnostics. No dummy stubs or donor mutation.
4. Replace identity-only DTB wrappers with source-backed, board-specific hardware deltas validated against exact ROM FDTs. Until then, mark the five identities as a matrix, not complete board ports.
5. Only after build gates pass, execute all five DTB builds, verify image checksums and one AnyKernel3 ZIP's contents/installer contract.

## Component status

- LZ4 v1.10.0: pinned source/API audit passed; in-tree kernel LZ4 remains unchanged.
- SSR/PIL: source/header staging passed; compile, link, probe and runtime restart behavior not certified.
- KGSL RebaseExp: donor staging/parity passed; Linux 5.10 port compilation not certified.
- FTS FT5452/FT8719 and NVT: source/config audits only; ROM node, firmware and IRQ/regulator compatibility unresolved.
- DT2W: no physical suspend/resume validation. DT2S: not a kernel feature in this implementation.
- Display: Tianma is generic DTS selection; EBBG driver is staged as a capability but not proven selected/working. DSI warning gate remains.
- Memory, thermal, CPU/GPU, camera, USB, file transfer and charging: build/config checks do not establish runtime stability or hardware functionality.
- Magisk and BakaSU/ReSukisu: configuration/source prerequisites do not prove root runtime. Keep BakaSU Manual Hook for this non-GKI target until tested.
- Linux 4.9 ROM boot: not tested on physical POCO F1; no boot claim.

## Workspace note

No persistent local working directory was available for this run. This checkpoint is a GitHub repository record only.
