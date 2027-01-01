> **Current continuation status — 2027-01-01:** Latest verified checkpoint: [CI-CHECKPOINT-2027-01-01.md](CI-CHECKPOINT-2027-01-01.md). Build #579 failed in the configure/compile step before any compiler diagnostics were captured; RebaseExp likewise stopped after defconfig, so no KGSL C compilation is proven. Autonomous workflow #56 had zero jobs because build-5.10.yml lacked `workflow_call`; fixed in commit `e135d2a`. Build #580 is queued on that repair commit. Five DTB profiles remain identity-only (one normalized hardware payload hash); no current-commit kernel ZIP or physical boot is validated.

> **Current continuation status — 2026-12-17 13:56 UTC:** See [DTB_KGSL_CHECKPOINT_2026-12-17_1356.md](DTB_KGSL_CHECKPOINT_2026-12-17_1356.md) for the latest verified DTB/KGSL ledger. Build #419 and patch validation #177 passed on baseline commit `0ef3822`; the P2 v2.1 ROM identity mismatch (0x3e vs 0x44) has now been corrected in the generator and CI verifier. The follow-up build must validate those commits. KGSL remains disabled because SSR/PIL, ION/DMA-BUF, GMU and platform dependency closure is incomplete. No physical boot or recovery ZIP is claimed.

# SynThink 5.10 bring-up status — POCO F1 / beryllium

For the current CI evidence, DTB identity correction, KGSL blockers and release sequence, see [DTB_KGSL_CHECKPOINT_2026-12-17_1356.md](DTB_KGSL_CHECKPOINT_2026-12-17_1356.md).


## CI continuation — 2026-12-17 22:34 UTC

- Build #519 (run `50171584734`, commit `3f6e112`) reached the RebaseExp KGSL Linux 5.10 compilation stage; toolchain, LZ4 v1.10.0 audit, SSR/PIL donor staging and 105-file KGSL donor staging passed.
- Build #519 failed compiling `drivers/gpu/msm/kgsl_bus.c`: the generated `set_ddr_qos()` replacement contained literal newlines inside C string literals (unterminated quotes around the DDR devfreq warning messages).
- Root cause: the Python port script used a normal triple-quoted replacement string, interpreting C `\\n` escapes before writing C source.
- Fix committed: `632f17f9c00dd6d92d49ee45a5d8faf6aa10a79e` changes the replacement to a raw Python string so C escape sequences remain intact.
- Next gate: rerun KGSL build and inspect the first compiler error, then validate built-in KGSL/SSR/PIL config, all Beryllium DTB identities/properties, image packaging and ZIP contents. No successful kernel build or flashable ZIP is claimed from #519.
- DTB status: five board identities are documented; this build script still packages the current DTB set and does not yet prove all five fully ported board-specific hardware descriptions. Do not treat identity-only wrappers as completed hardware ports.
- LZ4 v1.10.0 source/API audit and SSR/PIL source staging passed in #519; compile/link and runtime integration remain unverified.
- Physical boot on a Linux 4.9 userspace ROM, panel/touch variants, suspend/resume, GPU rendering, charging, camera and thermal behavior remain hardware validation gates.
- Local persistent working directory is not available in this session; GitHub repository is the confirmed updated workspace.


## CI continuation — 2026-12-17 22:4x UTC

- Build #520 (run `50174226166`, commit `632f17f`) passed dependency/toolchain setup, LZ4 v1.10.0 audit, SSR/PIL donor staging, 105-file KGSL donor staging, and the Python/Linux 5.10 KGSL API port stage.
- Build #520 then failed compiling `drivers/gpu/msm/kgsl_snapshot.c`: `linux/timekeeping.h` was included directly before its prerequisite time types, producing unknown `time64_t`, `ktime_t`, `timespec64`, and `u32` diagnostics.
- Source inspection of the pinned Linux 5.10 headers confirms `linux/timekeeping.h` explicitly expects inclusion from `linux/ktime.h`; direct inclusion was incorrect.
- Fix committed: `8ce938ebd52c3c5ccf7bb1323417e36b6a0270b8` changes the three KGSL timekeeping consumers to include `linux/ktime.h`, which supplies the required types before timekeeping declarations.
- Patch-format/compatibility validation #242 passed for commit `632f17f`; this is not a kernel build pass.
- Next gate: verify the fresh kernel build after the include-order fix; then continue with compiler/API errors, built-in SSR/PIL closure, DTB board identity/property audit, image and AnyKernel3 ZIP validation.
- No completed kernel image, recovery ZIP, physical Linux 4.9-ROM boot, or runtime feature validation is claimed yet.
- Local persistent working directory is not available in this session; only the GitHub repository is confirmed updated.


## CI continuation — 2026-12-18 16:52 UTC (run #543)

- Latest full build run checked: #543, run ID `50341588556`, commit `d15d0dd00ac95955097ee9845c10084f81de3c36`. Result: **failure**.
- The build reached the SSR/PIL staging and KGSL build lanes. The original KGSL build lane was skipped because the SSR/PIL staging step failed. The isolated RebaseExp experimental lane also failed; it is not a successful KGSL integration.
- First compiler diagnostics in the experimental lane identify two concrete source-tree issues: `include/uapi/linux/msm_ion.h` still contains the one-line relative-path placeholder `../../../drivers/staging/android/uapi/msm_ion.h`, and `drivers/gpu/msm/kgsl.c` cannot find `soc/qcom/boot_stats.h`. The subsequent `__s8` diagnostics are cascading from the malformed UAPI header, not independent type fixes.
- The workflow currently attempts to fetch both headers, but the observed compile proves the files consumed by the experimental checkout are not the intended C headers. Do not mark the header staging as fixed based only on curl command presence; add explicit post-stage content checks against the exact compile tree and ensure both original and experimental build lanes receive the same verified headers.
- RebaseExp donor integrity checks and source-separation checks remain fail-closed. Do not modify the donor archive to hide these integration failures.
- No successful full kernel build or ZIP validation is established by run #543. Any earlier successful baseline ZIP, if present in prior runs, does not prove the current commit or experimental KGSL lane passes.
- Five Beryllium board identities, LZ4 source audit, and donor staging are not equivalent to complete hardware validation. FTS/NVT gesture behavior, panel variants, suspend/resume, thermal, camera, charging, root runtime, and Linux 4.9 ROM boot remain unverified on physical hardware.
- Local persistent working directory remains unavailable; only GitHub repository files have been updated.


## CI continuation — 2026-12-20 (run #545)

- Latest full build checked: [#545](https://github.com/synarwars/SynThink-5.10/actions/runs/50512926185), commit `6eeb3739a1757fd0c7111f7d947a59fe2cfee78f`: **failure**.
- LZ4 v1.10.0 audit passed. SSR/PIL staging failed fetching RebaseExp from a raw branch URL; the response was only 47 bytes and the archive is not in the main branch tree.
- Verified GitHub release metadata for tag `sourceksl` lists `rebaseexp.zip` (4,759,935 bytes; SHA-256 `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`). The workflow now fetches that exact release asset URL; donor parity audit remains enabled.
- The experimental lane separately failed because branch `v4.2.0-rc3` does not exist. The pinned BakaSU commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb` is independently verifiable via GitHub. The build script now fetches that exact immutable commit SHA rather than requesting a nonexistent branch; commit identity verification remains mandatory.
- No successful rerun is claimed. Next gate: fresh full CI, then resolve the first genuine compiler/API error without changing donor bytes or weakening checks.
- DTB, touch, display, memory, thermal, camera, USB/charging and root runtime checks remain at their documented source/configuration or static-audit level unless a corresponding passing build or physical test exists. No Linux 4.9 ROM physical boot is claimed.
- Local persistent working directory is unavailable; GitHub main is the only workspace updated in this run.


## CI continuation — 2026-12-21 (run #548 and header staging repair)

- Latest full build checked: [#548](https://github.com/synarwars/SynThink-5.10/actions/runs/50653938017), run ID `50653938017`, commit `f79fc19bb2cf30204638724060f07cab443f00e6`: **failure**.
- The main build stopped in SSR/PIL staging: the fetch step returned a 47-byte response and the following `enum ion_heap_ids` content check failed. This is a source-fetch/content failure, not a reason to remove the ABI check.
- The isolated RebaseExp lane also failed compilation. Its diagnostics show the compile tree consumed a malformed `include/uapi/linux/msm_ion.h` placeholder and lacked `include/soc/qcom/boot_stats.h`; the later `__s8` errors are cascading from the malformed UAPI header.
- Verified via GitHub Contents API that the pinned LineageOS commit `88606771eef343b0a2158de455a9537fba17b2f2` contains both public headers and their expected declarations.
- New helper `.github/scripts/fetch-pinned-github-file.py` fetches a file by immutable repository/ref/path through the GitHub Contents API, decodes the base64 payload, and fails closed if required content markers are absent. This avoids accepting one-line symlink placeholders or short error bodies as C headers.
- Commit `9041e1e3dce0c545be3be95631aa40c2813102db`: added the pinned GitHub Contents API fetch helper.
- Commit `b4ca8872d2e30f84f6ce8b3afe65702a63e87dfe`: changed the build workflow to use the helper for `msm_ion.h` and `boot_stats.h` in the main and isolated experimental trees, and changed the experimental RebaseExp fetch to the verified `sourceksl` release asset. The donor archive itself remains unmodified; the experimental tree receives only staged compatibility headers.
- Validation runs triggered: [patch validation #249](https://github.com/synarwars/SynThink-5.10/actions/runs/50710506626) and [kernel build #549](https://github.com/synarwars/SynThink-5.10/actions/runs/50710506602) were in progress when this audit entry was prepared. These are not passes.
- Remaining gates: successful main build, successful isolated RebaseExp KGSL build and donor parity check, all five board-specific DTB descriptions (not merely identity wrappers), and one validated recovery ZIP from the resulting commit. Runtime touch/panel, suspend/resume, camera, USB/charging, thermal, root and Linux 4.9-ROM boot still require appropriate device-side validation.
- No local persistent directory is available in this session; GitHub main is the confirmed updated workspace. No physical boot is claimed.


## CI continuation — 2026-12-21 (run #552, verified 2026-12-22)

- Latest full build inspected: [#552](https://github.com/synarwars/SynThink-5.10/actions/runs/50851652562), run ID `50851652562`, commit `10e70f477b43287380198f8cd8e442bd80ba89af`: **failure**. The main KGSL build step and isolated RebaseExp KGSL experiment both failed. The autonomous-completion workflow runs #15–#17 also ended in failure; they do not establish a successful kernel build.
- The build log confirms that the pinned legacy `msm_ion.h` includes `"ion.h"`, but the Linux 5.10 source's `include/uapi/linux/ion.h` is the newer ION ABI and no longer declares `ion_user_handle_t`. This is a real ABI-header mismatch, not a missing `enum ion_heap_ids` marker. The pinned Beryllium legacy `ion.h` defines `typedef int ion_user_handle_t;` and the legacy heap ABI used by `msm_ion.h`. Do not overwrite the Linux 5.10 ION UAPI header blindly; port the legacy Qualcomm ABI as a separately named compatibility header or make a narrowly scoped include/typedef adaptation with compile-time ABI checks.
- The RebaseExp compiler log also reports Linux 5.10 API incompatibilities in the donor KGSL source: removed `mm_struct.mmap_sem` references, missing `set_dma_ops` declaration, and missing `of_fdt_get_ddrtype` declaration/implementation in the compile tree. These need to be resolved in the isolated compatibility port and verified in both build lanes; do not silence implicit-declaration or type errors.
- A separate `kgsl_bus.c` replacement already uses the Linux 5.10 PM-QoS path, but this does not certify the complete KGSL driver. The source port script must be audited for idempotence and its actual invocation/target tree before claiming these compatibility conversions are applied.
- Verified source detail: pinned Beryllium `include/uapi/linux/msm_ion.h` includes the legacy `ion.h`; pinned Beryllium `include/uapi/linux/ion.h` defines `ion_user_handle_t`. Linux 5.10's pinned `include/uapi/linux/ion.h` does not. The incompatibility is therefore specifically the header contract between the vendor KGSL donor and the base kernel.
- Next gates: add a non-destructive legacy ION compatibility layer and tests for required enum/type/ioctl ABI; inspect why the existing KGSL API port does not remove all legacy calls in the actual compile tree; fix DMA/FDT API integration with the exact Linux 5.10 contracts; rerun full CI. Keep donor archive byte parity and fail-closed checks enabled.
- DTB five-identity work, SSR/PIL compile/link, FTS/NVT/DT2W/DT2S, display/panel, thermal, camera, USB/charging and Magisk/BakaSU runtime compatibility remain separate validation gates. No physical boot on a Linux 4.9 ROM is claimed. No current-commit recovery ZIP is validated by #552.
- No local persistent working directory is available in this session; only GitHub main can be confirmed updated.


## CI continuation — 2026-12-23 (run #554)

- Latest full kernel run inspected: [#554](https://github.com/synarwars/SynThink-5.10/actions/runs/51116400083), run ID `51116400083`, commit `01ddaa3ac4a486da0e0fb401892f694e1d9a91ce`: **failure**. Both the main KGSL lane and isolated RebaseExp lane failed. The LZ4 v1.10.0 source/API audit, toolchain install, source checkout and SSR/PIL staging completed before compilation; downstream config, DTB matrix and ZIP checks were skipped in the main lane.
- Main-lane first fatal compiler diagnostic: `include/uapi/linux/msm_ion.h:166: unknown type name ion_user_handle_t`. Inspection of the workflow and `.github/scripts/stage-kgsl-compat-headers.sh` shows that the workflow fetches the pinned Beryllium `msm_ion.h`, but the main build subsequently copies the SSR/PIL donor's `msm_ion.h` over it. That donor header includes generic Linux 5.10 `ion.h`, which no longer defines the legacy Qualcomm handle typedef. This overwrite order is a concrete root cause and must be fixed without replacing Linux 5.10's generic ION UAPI.
- The pinned Beryllium source at LineageOS commit `88606771eef343b0a2158de455a9537fba17b2f2` confirms its legacy `include/uapi/linux/ion.h` defines `typedef int ion_user_handle_t;` and `ION_HEAP_TYPE_CUSTOM` with legacy numeric value. The kernel source pinned at `8675b51ec28a3feafed4e230dd9f62f11b3d8903` uses the newer ION UAPI with a different heap enum contract. Do not solve this by blindly overwriting generic `ion.h`; stage the legacy header under a Qualcomm-specific filename and change only the Qualcomm `msm_ion.h` include to use it, then assert the ABI enum/typedef contract in both build trees.
- Isolated RebaseExp lane additionally fails on donor API calls: repeated `mm_struct.mmap_sem` references, `set_dma_ops` declaration, and `of_fdt_get_ddrtype` declaration. These are expected compile-port blockers; the lane currently preserves donor source bytes and does not apply the Linux 5.10 port script. Preserve the post-build 105-file parity check; any future compatibility build must apply adaptations in a disposable overlay/copy or explicitly revise the donor-integrity policy with documented rationale, never silently mutate the donor archive.
- The run also emits a Neutron toolchain host glibc warning (runner glibc 2.35 vs toolchain minimum 2.43). It is not the fatal error in this run; consider the toolchain's documented `antman --patch=glibc` workaround separately and verify it before changing the pinned toolchain.
- No new source fix is claimed in this entry. Next code change should first repair the ION header layering in the main build and both experimental trees, add fail-closed checks for legacy `ion_user_handle_t` and heap enum values, then rerun CI. Only after that should the RebaseExp API port be tackled.
- DTB identity generation and profile checks, LZ4 source audit, and SSR/PIL staging are not full runtime validation. The main DTB matrix and ZIP validation did not run in #554 because compilation failed. Touch/panel, gesture wake, camera, USB/charging, thermal, root runtime and physical Linux 4.9-ROM boot remain unverified. No boot claim is made.
- Local persistent working directory is unavailable; this audit is updated in GitHub only.


## ION ABI layering repair — 2026-12-23 (build #556 pending)

- Build #554 confirmed the main-lane first fatal error was the Qualcomm legacy ION handle typedef missing after `stage-kgsl-compat-headers.sh` copied the SSR/PIL donor's `msm_ion.h` over the pinned Beryllium version. The Linux 5.10 generic `include/uapi/linux/ion.h` must remain untouched because its ION heap ABI differs.
- Commit `2b6561d1e595101becfb3654e4d3bdaa4ab6a331` updates `.github/scripts/stage-kgsl-compat-headers.sh`: after staging donor headers, it requires a separately staged `msm_ion_legacy.h`, checks `ion_user_handle_t` and `ION_HEAP_TYPE_CUSTOM=5`, gives the legacy header a private include guard, and routes Qualcomm `msm_ion.h` to that private header. Generic Linux 5.10 `ion.h` is not overwritten.
- Commit `a9e4e39a539c1b47a4a5438ec6243c269290a457` updates `.github/workflows/build-5.10.yml` to fetch the legacy header from pinned LineageOS Beryllium commit `88606771eef343b0a2158de455a9537fba17b2f2` into both the main and experimental source trees. Static review confirms both fetch paths are present; the patch validation workflow is running.
- Kernel build #556 (run `51215244370`, commit `a9e4e39`) is pending/in progress; its latest observed step was host dependency installation. No compiler result is yet available. The prior run #555 was cancelled by the subsequent workflow commit and is not a pass/fail code result.
- Important remaining issue: the isolated RebaseExp lane sets `KGSL_PRESERVE_DONOR=1`, so it skips the main-lane header rewrite helper. The workflow must apply the same private legacy ION include routing to that isolated tree before compilation. The donor's 105 source files must still remain byte-identical. The lane also still needs a reviewed strategy for the known Linux 5.10 `mmap_sem`, DMA ops and DDR FDT API blockers; current failure evidence remains in the run #554 logs.
- This is a source-layering repair, not a compile or runtime success claim. DTB matrix/ZIP checks did not run in #554. Touch/panel, gesture, camera, USB/charging, thermal, root runtime and physical boot on Linux 4.9 ROM remain unverified. No local persistent directory is available; only GitHub was updated.


## CI continuation — 2026-12-24 (run #558, log review)

- Latest full kernel run inspected: [#558](https://github.com/synarwars/SynThink-5.10/actions/runs/51388031938), run ID `51388031938`, commit `10ec2664fe37e2d137bfd459d71c38737e6226ea`: **failure**. The latest autonomous-completion workflow run #24 also failed; it produced no kernel build job and is not a build validation result.
- Main/original KGSL lane: the kernel Image was produced (reported build size 128M), and the 105-file RebaseExp donor parity check passed. The main build job then deliberately failed its strict DT warning gate because the Beryllium DSI panel node still emitted `reg_format` and `avoid_default_addr_size` warnings at `/soc@0/mdss@ae00000/dsi@ae94000/panel@0`. Downstream DTB matrix, ZIP assembly and ZIP validation were skipped. This gate must not be removed; fix the actual DTS parent address/size-cell declaration in the source overlay and re-run dtc.
- Isolated RebaseExp KGSL lane: compilation still fails on the legacy ION handle typedef, repeated `mm_struct.mmap_sem`, `set_dma_ops` and `of_fdt_get_ddrtype`. The workflow sets `KGSL_PRESERVE_DONOR=1`, and `build-beryllium.sh` intentionally skips the Linux 5.10 source-port transformation in that mode. The current experiment therefore tests an unported donor and is expected to fail. Next change must apply the reviewed API port to a disposable compatibility copy while retaining the untouched 105-file archive and post-build donor parity verification; do not use the preserve flag as a reason to skip porting.
- The existing `.github/scripts/port-rebaseexp-kgsl-linux510.py` already describes intended conversions (mmap lock API, DMA ops header, Qualcomm DDR FDT reader, profiling time64 and PM-QoS bus vote), but #558 proves they are not applied in the experimental lane. Before relying on it, run it against the exact pinned kernel + staged donor in CI and inspect its generated diff; semantic correctness and compilation still need to be demonstrated.
- LZ4 v1.10.0 audit, pinned toolchain setup, source checkout and SSR/PIL staging completed before the main gate. These are staging/audit passes, not proof that SSR/PIL runtime works.
- Five DTB board identities are represented by the current package-selection matrix, but #558 did not reach the five-profile build verification. Five hardware descriptions, board matching and physical display/touch behavior remain unverified.
- Current BakaSU upstream documentation confirms Manual Hook is the compatible path for Linux 3.4–6.18; Tracepoint Syscall Redirect is limited to GKI 2.0 / 5.10+ and the project states older non-GKI kernels require manual build integration. The current Beryllium kernel is non-GKI, so keep Manual Hook and audit the exact required hook sites before claiming root compatibility (upstream docs: https://bakasu.org/guide/manual-integrate/ and https://github.com/Baka-SU/BakaSU).
- No new kernel source fix is claimed in this entry. No current-main ZIP validation or physical boot on a Linux 4.9 ROM is established. FTS/NVT, DT2W/DT2S, display runtime, memory/thermal, camera, USB/transfer/charging and Magisk/BakaSU runtime remain separate gates.
- Local persistent working directory is unavailable; this audit update is in GitHub only.


## CI continuation — 2026-12-25 (run #560)

- Latest full build inspected: [#560](https://github.com/synarwars/SynThink-5.10/actions/runs/51629326058), run ID `51629326058`, commit `1399b014dff6ea5325528c703aa3208aa43c3628`: **failure**. Patch validation was successful earlier, but it does not compile the kernel.
- Main build lane stopped immediately after SSR/PIL source staging, before the kernel compile, DTB matrix, or recovery ZIP. The build script requires `CONFIG_DRM_PANEL_EBBG_FT8719=y` immediately after `beryllium_defconfig`; the panel staging helper added that symbol but omitted its Kconfig dependency `CONFIG_DRM_MIPI_DSI=y`. The pinned target Kconfig confirms `DRM_MIPI_DSI` is a bool depending on `DRM=y`; Beryllium already has `CONFIG_DRM=y`. Thus Kconfig pruned the EBBG panel option and the explicit gate correctly failed.
- Fix committed after source inspection: `daf1e6604133bf01c0a4eb5f51923e4df4b87498` updates `.github/scripts/apply-ebbg-ft8719-panel.py` to add and verify both `CONFIG_DRM_MIPI_DSI=y` and `CONFIG_DRM_PANEL_EBBG_FT8719=y` in the Beryllium defconfig. This is a targeted dependency correction; a new CI run must verify Kconfig retains both options before it is considered fixed.
- The isolated RebaseExp lane still sets `KGSL_PRESERVE_DONOR=1`. By design, `build-beryllium.sh` skips `port-rebaseexp-kgsl-linux510.py` in that mode, so the unchanged donor compile reports the known `ion_user_handle_t`, `mm_struct.mmap_sem`, `set_dma_ops`, and `of_fdt_get_ddrtype` incompatibilities. This is not a valid completed Linux 5.10 port. Preserve the archive/pristine 105-file snapshot separately, port only the working copy, and compare the pristine snapshot against the archive after compilation; do not disable parity checks.
- A prior main-lane DSI warning gate remains a separate concern; #560 exited before that build step completed. Keep the warning gate and inspect the next build's actual compiler/DT diagnostics.
- Current commit `daf1e66` has not yet been validated by a new Actions run at the time of this entry. No successful kernel build or ZIP from this commit is claimed.
- DTB five-identity CI matrix, KGSL port/compile, SSR/PIL link/runtime, touch/panel suspend-wake, thermal, camera, USB/charging, Magisk/BakaSU runtime and physical Linux 4.9 ROM boot remain incomplete or device-test gated. The pinned source build's output checks do not prove physical behavior.
- Local persistent working directory is unavailable; only GitHub main is confirmed updated.


## CI continuation — 2026-12-26 (run #563 and RebaseExp lane correction)

- Latest kernel build inspected: [#563](https://github.com/synarwars/SynThink-5.10/actions/runs/51817291985), run ID `51817291985`, commit `1ec6017f05ae1cfdb97e1ce4ccbc186fc0de9e09`: **failure**. The scheduled autonomous workflow [run #32](https://github.com/synarwars/SynThink-5.10/actions/runs/51833455917) also failed on the same commit.
- Main lane produced an ARM64 Image (reported 128 MiB, SHA-256 `531083928c8e37f6b31e324dbfd0b5a8323f989b1c57ff2c1368b889b5b1bd30`) but the build step did not complete its post-build gates. The DSI panel warning gate is present; the available job log does not expose the matching warning line, so the exact DTC diagnostic still needs to be recovered from the diagnostics artifact/build.log before changing the DTS or relaxing the gate.
- RebaseExp lane failed compiling `drivers/gpu/msm/kgsl.c`: legacy `ion_user_handle_t`, removed `mm_struct.mmap_sem`, missing `set_dma_ops` declaration and missing `of_fdt_get_ddrtype` declaration were reported. Four warnings and fourteen errors were emitted. This is consistent with the workflow explicitly exporting `KGSL_PRESERVE_DONOR=1`, which causes `build-beryllium.sh` to skip `stage-kgsl-compat-headers.sh` and `port-rebaseexp-kgsl-linux510.py`. The earlier assumption that the port script was being run in this experimental lane was incorrect.
- Workflow fix committed: `6ca0b83e1d84f391905b71ff35d19b7dafaf0026`. The experimental lane now snapshots the staged 105-file donor under `rebaseexp-pristine/`, verifies archive parity against that immutable snapshot, and sets `KGSL_PRESERVE_DONOR=0` so only the disposable kernel build tree receives the reviewed Linux 5.10 compatibility-header staging and semantic port. The release archive and pristine snapshot remain unchanged; post-build parity is checked against the pristine snapshot rather than the intentionally adapted build tree.
- This is a workflow correction, not a successful KGSL compile. The new CI run must validate the helper/port sequence and reveal the next actual compiler issue. The main-lane DSI warning diagnostic remains unresolved and is deliberately not suppressed.
- Upstream status update: Linux 5.10.276 was tagged/released on 2026-12-01 and is the final upstream 5.10.y release; the stable branch is now EOL. The project currently pins a 5.10.3 Beryllium base, so a controlled backport/rebase strategy and explicit security-maintenance owner are required. Do not blindly replace the Android vendor base with upstream 5.10.276. See the upstream stable tag and release notice: https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux/%2B/refs/tags/v5.10.276 and https://lwn.net/Articles/1110636/.
- Still unverified: five full board-specific hardware descriptions (identity checks are not complete hardware ports), successful final kernel post-build gates, AnyKernel3 ZIP validation on this commit, SSR/PIL runtime, FTS/NVT gesture operation, panel hardware, thermal/memory behavior, camera, USB/charging, Magisk/BakaSU runtime, and physical boot on a Linux 4.9 ROM.
- Local persistent directory is unavailable in this session; GitHub is the confirmed updated workspace. No device boot is claimed.


## CI continuation — 2026-12-28

See [CI-CHECKPOINT-2026-12-28.md](CI-CHECKPOINT-2026-12-28.md) for the verified #568 log/artifact diagnosis and the source-tree generated-state cleanup. The latest confirmed kernel build (#568) failed before the first defconfig completed in both main and RebaseExp lanes. Commits `c3eeac9` and `f0af94b` add a fail-closed cleanup helper and invoke it before O= defconfig. Synthetic cleanup tests passed; the follow-up GitHub Actions run is still required. No kernel compile, five-profile hardware DTB completion, current-commit AnyKernel3 ZIP, or physical boot is claimed.


## CI continuation — 2026-12-29 (latest full build #572)

- Latest kernel workflow run inspected first: [#572](https://github.com/synarwars/SynThink-5.10/actions/runs/52342363436), run ID `52342363436`, commit `dd28c0303274508789d1796e4ed199516cfeef5a`: **failure**. Latest autonomous-completion run #44 also failed and is not a kernel build result.
- Job steps: checkout, patch-format validation, host dependencies, pinned Neutron Clang, Linux 5.10 checkout, LZ4 v1.10.0 audit, and SSR/PIL source staging all passed. The main build step failed; compiler-warning inventory, kernel output verification, DTB matrix gate, and AnyKernel3 ZIP assembly were skipped.
- Main-lane log evidence: the build step reached its post-build audit and the explicit DSI warning gate. The workflow found the existing `reg_format` / `avoid_default_addr_size` warning for `/soc@0/mdss@ae00000/dsi@ae94000/panel@0` and exited 1. This run therefore did produce enough build output to reach the DSI gate, but did not pass the full build step. Do not remove or weaken the warning gate; fix the actual compiled DTS hierarchy and re-run dtc.
- The same job's profile audit reported all five generated DTS profiles in one normalized hardware-payload group (SHA256 `67188e31eac2302472872cc2edac686a8cee955df47a81af4599ef6bf573dc35`). The script explicitly labels this `IDENTITY-ONLY PROFILES DETECTED`; five board identity names are not five board-specific hardware descriptions. No matrix pass is established.
- RebaseExp donor archive hash: `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`. The immutable donor comparison passed (105 files; 103 source files identical, zero changed/missing). This proves donor preservation only.
- RebaseExp build did not produce `kernel-kgsl/out-kgsl/.config`; the subsequent config grep reports the file missing. The available log excerpt does not establish a compiler/API error from this run. Diagnose the experimental lane from its dedicated `kgsl-experimental-build.log` artifact before changing API port code; do not infer the old ION/mmap/DMA/FDT errors are still the current first failure.
- Touch source checks now report NVT, FT5452 and FT8719 structural paths, including FT5452 separate gesture input and PM lifecycle. The audit itself states that legacy ROM compatibles/firmware, panel selection, suspend-current and physical wake remain unverified. Generic DTS intentionally does not arm wake.
- Memory-map source audit reports 22 fixed regions, 6 dynamic pools and zero fixed overlaps against the five extracted ArrowOS 13 Beryllium golden FDTs. This is source contract evidence, not compiled-FDT or boot validation.
- LZ4 v1.10.0 source/API audit passed. SSR/PIL donor/header/trace staging passed; compilation, linking and subsystem restart runtime are not established. BakaSU v4.2.0-rc3 manual-hook sources were staged, but root runtime is not established.
- Next actions: (1) obtain the dedicated RebaseExp log and diagnose the missing out-kgsl config's first cause; (2) correct the exact DSI panel parent/child cell contract while preserving strict dtc validation; (3) replace identity-only DTB wrappers using the five golden FDT property deltas, then compare compiled FDTs; (4) rerun main and isolated KGSL builds; (5) only then validate one current-commit AnyKernel3 ZIP.
- Not yet proven: successful complete Linux 5.10 build, RebaseExp KGSL compile, five distinct hardware DTBs, final ZIP, physical touch/panel/thermal/camera/USB/charging/root behavior, and boot on a Linux 4.9 ROM. No physical boot is claimed.
- Workspace: only GitHub main was updated. No persistent local kernel directory is available in this session.


## Latest checkpoint — 2026-12-29

See [CI-CHECKPOINT-2026-12-29.md](CI-CHECKPOINT-2026-12-29.md) for the inspected #572 Actions logs/artifact, the strict DSI warning failure, the identity-only DTB profile result, RebaseExp missing output config, donor parity, and next diagnostic sequence. No successful kernel/ZIP or physical boot is claimed.

## Latest checkpoint — 2026-12-30

See [CI-CHECKPOINT-2026-12-30.md](CI-CHECKPOINT-2026-12-30.md) for the inspected #574 job logs, the literal-escaped-newline shell-comment root cause that prevented both Kbuild defconfigs, and the narrow fix in commit `3b962a7`. A fresh build on that fix has not yet been observed; kernel, RebaseExp KGSL, five hardware-complete DTBs, AnyKernel3 ZIP, and physical boot remain unproven.
