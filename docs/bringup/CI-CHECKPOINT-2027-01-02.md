# CI checkpoint — 2027-01-02

## Verified latest runs

- Kernel workflow [run #582](https://github.com/synarwars/SynThink-5.10/actions/runs/53169100054), run ID `53169100054`, head `3851a4416a000fbf6cad5c5212a8c0b36dd65b76`, completed **failure** on 2027-01-01 16:57 UTC.
- Autonomous workflow [run #60](https://github.com/synarwars/SynThink-5.10/actions/runs/53185479062), run ID `53185479062`, same head, completed **failure** on 2027-01-01 19:11 UTC. Its job invokes the kernel build and is not an independent successful kernel result.
- Both runs use the same head commit; no newer successful kernel build is present in the inspected latest-runs page.

## Run #582 job evidence

- Checkout, patch-format validation, host dependencies, Neutron Clang, pinned Linux 5.10 source, LZ4 v1.10.0 audit and SSR/PIL staging passed.
- Main lane reached the Image packaging/post-build audit step and failed the explicit DSI warning gate. The gate matches DTC warnings `reg_format` or `avoid_default_addr_size` for `/soc@0/mdss@ae00000/dsi@ae94000/panel@0`. DTB matrix and AnyKernel3 packaging were skipped.
- The build script inserts `#address-cells = <1>` and `#size-cells = <0>` in the `&dsi0` overlay, but the gate still fires. The exact compiled-DTS warning context must be recovered from the run's diagnostic artifact/build.log before editing the DTS; do not suppress the gate.
- Touch audit passed structurally for NVT, FT5452 and FT8719. It explicitly does not certify physical touch/wake/firmware behavior. Generic DTS has no wakeup-source opt-in; DT2S remains an Android policy.
- Five generated DTS profiles remain one normalized hardware-payload group (SHA256 `67188e31eac2302472872cc2edac686a8cee955df47a81af4599ef6bf573dc35`). The audit explicitly says this is identity-only, not five hardware-complete board profiles. No claim of five board-specific DTBs.
- KGSL donor archive inventory and byte-parity check passed (105 files; archive SHA256 `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`). This proves preservation, not Linux 5.10 compile compatibility.
- The isolated RebaseExp lane logs Kbuild's source-tree-cleanliness diagnostic, then does run Kconfig and writes `.config`. It subsequently exits 1 during the build script; no KGSL C compilation is shown. In the current script, `KGSL_PRESERVE_DONOR=1` deliberately bypasses `port-rebaseexp-kgsl-linux510.py`, so this lane is not testing the Linux 5.10 API port. Do not interpret the cleanliness diagnostic alone as the fatal cause. Capture the first failing command/status in the next run and apply reviewed API changes only to a disposable working copy, preserving the immutable 105-file archive snapshot.
- SSR/PIL source staging and touch structural checks passed; compilation/link/runtime are not established. LZ4 audit passed; this is not a kernel integration/runtime certification.

## Changes in this checkpoint

- Documentation-only checkpoint. No kernel source, donor, DTB, warning gate or build workflow was changed.
- No successful kernel build or current-commit AnyKernel3 ZIP is claimed.
- No physical boot on a Linux 4.9 ROM has been performed or claimed.
- Persistent local kernel directory is unavailable; this checkpoint is written to GitHub only.

## Next actions

1. Retrieve the #582 diagnostic artifact and inspect the exact DTC warning plus DTS preprocessed context.
2. Instrument the RebaseExp lane to print the first failing command and preserve its exit status; separate pristine donor, adapted working tree and Kbuild output.
3. Port the donor API in a disposable copy and verify the resulting diff and compilation without changing archive parity.
4. Obtain the five board-specific property deltas from verified golden FDTs and compare compiled FDTs; do not invent distinctions.
5. Rerun full build, five-profile DTB gates and one AnyKernel3 ZIP validation from the same commit.
6. Continue physical-device validation for display/touch, thermal, camera, USB, charging and root. No runtime certification is implied by static source checks.
