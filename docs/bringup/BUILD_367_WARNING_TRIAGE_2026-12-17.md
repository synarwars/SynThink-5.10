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

1. `kernel/bpf/syscall.c` batch map syscall locals `attr->batch.keys` and `attr->batch.values` trigger Clang `-Wdefault-const-init-var-unsafe`. Trace control flow and copy-to/from-user handling; initialize only after confirming the intended zero/optional-pointer semantics. Do not mass-initialize all 241 warnings.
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

## Next action

Review the alignment-sensitive blk-mq diagnostic and BPF batch-pointer diagnostics against exact pinned Linux 5.10.3 source before changing code. Then handle the accessory bitfield and touchscreen boolean sites. Keep each fix narrow and require a fresh full build plus patch validation.
