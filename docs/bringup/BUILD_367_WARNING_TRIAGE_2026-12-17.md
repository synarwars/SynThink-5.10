# Build #367 warning triage — 2026-12-17

Source: CI artifact `SynThink-5.10-beryllium-build-diagnostics`, compiler-warning-audit.md and build.log. This is a triage record, not a blanket waiver.

## Inventory

- 313 warning lines; 0 compiler error lines.
- 241 initialization/uninitialized-state review bucket.
- 55 unused-code warnings.
- 7 deprecated API warnings.
- 5 boolean bitwise-operator warnings.
- 3 bitfield/truncation warnings.
- 2 other warnings.

## High-priority review

1. **Root cause identified for the dominant const-init warnings:** `include/linux/typecheck.h` declares `typeof(x) __dummy2;`. When `x` is const-qualified, Clang 24 warns even though this is an unused compile-time type-check temporary. The BPF diagnostics are macro-expansion sites, not evidence that the batch pointers themselves are uninitialized. Patch `0010-clang-typecheck-const-init.patch` initializes the temporary to `(typeof(x))0`; Build #379/#380 must confirm the warning count reduction.
2. `block/blk-mq.c:677` reports alignment mismatch passed to `smp_call_function_single_async`. Verify the target structure's required cacheline alignment and allocation/layout; treat as correctness-sensitive.
3. `drivers/input/touchscreen/of_touchscreen.c:80,93` uses bitwise OR on booleans. Confirm both operands must be evaluated for side effects before replacing with logical OR; inspect the function in pinned source first.
4. `drivers/usb/gadget/function/f_accessory.c` has three one-bit bitfield truncation diagnostics. Trace the bitfield declaration and assignments; avoid changing ABI/layout without evidence.
5. OpenSSL 3 deprecated calls in host utility `scripts/extract-cert.c` are build-host tooling, separate from kernel runtime but should be made compatible deliberately.

## Lower-priority cleanup

- 55 unused-code warnings and 7 deprecated API warnings need per-site classification. Do not silence compiler diagnostics globally.
- Existing kernel warnings are not evidence of runtime bugs by themselves; they are review targets.

## Build status

Build #367 linked `vmlinux` and emitted ARM64 `Image` plus Beryllium DTB. The build workflow reports 707 built-in inventory entries and zero loadable modules. This does not validate physical boot or vendor compatibility.

## Explicitly blocked subsystems

- KGSL remains disabled; 12 donor headers are missing from target source. Header existence alone is insufficient: ION/DMA-BUF ABI, SMMU/GMU, clocks, regulators, interconnect, LLCC, firmware, reserved memory and DT must be reconciled.
- LZ4 v1.10.0 audit is contract-only. Kernel in-tree codec remains unchanged; preserve kernel memory-sizing API and freestanding PREBOOT path.
- No boot.img or recovery ZIP; no physical device test.

## Follow-up commits and CI

- `b432d21` — add the typecheck const-init backport.
- `a5aa2be` — apply it idempotently in the kernel build script.
- `11b0026` — validate the patch against the pinned source.
- `3688abf` — add patch-format checks to the build workflow.
- `0fb8509` — preserve upstream attribution in the patch metadata.
- Patch Validation #148: https://github.com/synarwars/SynThink-5.10/actions/runs/49957767103
- Build #380: https://github.com/synarwars/SynThink-5.10/actions/runs/49957767078

Both latest workflows are in progress. The blk-mq alignment warning remains unresolved in the Build #367 inventory despite the SMP API adaptation helper; inspect the actual #380 warning output before deciding whether the adaptation needs correction. The accessory bitfield and touchscreen boolean warnings remain review items.

## Next action

Inspect Build #380's warning inventory. Confirm the typecheck fix reduced the correct warning class; then trace the blk-mq alignment warning and the accessory bitfield sites. Keep each fix narrow and require a fresh full build plus patch validation.


## Build #380 recheck — 2026-12-17

Build #380 and Patch Validation #148 both completed successfully:
- Build #380: https://github.com/synarwars/SynThink-5.10/actions/runs/49957767078
- Patch Validation #148: https://github.com/synarwars/SynThink-5.10/actions/runs/49957767103
- Framework commit: `0fb850939ef9706a2b1b1eb34f376ee1114b3490`.

The typecheck patch is effective: the prior 241-line initialization/uninitialized-state bucket is absent from the #380 report. Total warning lines fell from 313 in #367 to 74 in #380; compiler error lines are 0 and the inventory's high-attention review bucket is 0. The remaining three `-Wdefault-const-init-field-unsafe` diagnostics are different aggregate types in `kernel/params.c` (two sites) and `drivers/media/v4l2-core/v4l2-ioctl.c` (one site), not the old `typecheck()` temporary issue.

The old `block/blk-mq.c` alignment warning is absent from #380's warning inventory. No `struct request` layout change is warranted from the old report alone.

Remaining review items from the exact #380 inventory:
- Five boolean bitwise warnings in `drivers/input/touchscreen/of_touchscreen.c` (80, 93, 107). Preserve evaluation semantics; inspect both operands before changing.
- Three one-bit field conversion warnings in `drivers/usb/gadget/function/f_accessory.c` (345, 857, 1273). Trace field declaration and assignment semantics before changing values or layout.
- Seven OpenSSL 3 deprecation warnings are in host utility `scripts/extract-cert.c`, not kernel runtime code.
- 55 unused-code diagnostics require per-site classification; don't remove code or globally suppress warnings.
- KGSL is intentionally disabled pending downstream ION UAPI/API dependencies.

The artifact has 707 built-in inventory entries and zero loadable modules. Only one Beryllium DTB identity is available and passed; four variants remain deferred. No physical device test, boot.img, or recovery ZIP is included.
