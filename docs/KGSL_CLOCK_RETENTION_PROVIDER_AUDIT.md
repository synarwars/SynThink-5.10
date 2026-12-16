# KGSL / Qualcomm clock-retention provider audit

Updated: 2026-12-16
Target kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)
Beryllium donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed` (Linux 5.4.302)

## Result

**Status: AUDIT COMPLETE — provider API gap confirmed; implementation deferred until a real target consumer is selected.**

The target Linux 5.10.3 clock provider has the basic `clk_regmap` and `devm_clk_register_regmap()` implementation, but it does not contain the Beryllium donor's provider operations/registration registry needed by downstream consumers of `qcom_clk_set_flags()`.

This is not an implementation or compile pass. No no-op provider or stub has been added. The pinned target base does not currently expose the donor API, and the existing stock SDM845 GPUCC driver is not the donor's full KGSL-era GPUCC implementation; importing the provider before selecting real consumers would add unused global API surface.

## Exact target-vs-donor findings

| Item | Linux 5.10.3 target | Beryllium 5.4 donor | Consequence |
|---|---|---|---|
| `struct clk_regmap_ops` | Absent | Has `list_registers`, `list_rate`, `set_flags` | No provider callback dispatch in target |
| `struct clk_regmap` | Basic fields only | Adds `ops`, `list_node`, `dev`, VDD metadata | Cannot identify/list provider clocks or dispatch custom ops |
| Regmap clock registry | Absent | `clk_regmap_list`, `clk_is_regmap_clk()` | Cannot safely validate `struct clk_hw` before container conversion |
| Registration | `devm_clk_register_regmap()` registers HW only | Adds successfully registered clocks to registry | Provider lookup is missing |
| Public Qualcomm clock API | No target `include/linux/clk/qcom.h` at pinned source | Exposes `qcom_clk_set_flags()` and flag enum | Downstream callers cannot compile against target API |
| Branch2 callback | No `clk_branch2_set_flags()` | Implements CBCR control bits 12, 13, 14 | PSCBC peripheral/memory retention policy unavailable |
| Branch2 init | No callback registration in target ops | `clk_branch2_init()` assigns `clk_regmap_ops` | Callback is not attached to branch2 clocks |

## Donor behavior that must be preserved

The donor's `clk_branch2_set_flags()` handles six mutually exclusive operations:
- `CLKFLAG_PERIPH_OFF_SET` / `CLKFLAG_PERIPH_OFF_CLEAR`: CBCR bit 12.
- `CLKFLAG_RETAIN_PERIPH` / `CLKFLAG_NORETAIN_PERIPH`: CBCR bit 13.
- `CLKFLAG_RETAIN_MEM` / `CLKFLAG_NORETAIN_MEM`: CBCR bit 14.

After `regmap_update_bits()`, the donor issues a memory barrier and a 1 microsecond delay before returning. The implementation returns the regmap error and rejects unknown flags with `-EINVAL`.

The donor's `qcom_clk_set_flags()`:
1. Treats a NULL/error clock as a no-op (returns 0).
2. Resolves `clk_hw` using `__clk_get_hw()`.
3. Validates the HW pointer against the regmap-clock registry.
4. Dispatches to `rclk->ops->set_flags()` when available.
5. Returns 0 for a valid regmap clock without a custom callback.

Do not replace this with a blind `container_of()` or a no-op stub. Preserve safe type validation and propagate provider register errors.

## Real downstream call-site evidence in the Beryllium donor

The API is not KGSL-exclusive. The pinned donor has call sites in:
- `drivers/gpu/msm/adreno_a6xx.c`: core clock retains peripheral and memory; memory interface clock disables those retention bits during GPU clock configuration.
- `drivers/scsi/ufs/ufs-qcom.c`: ICE/core clock memory retention policy.
- `drivers/usb/dwc3/dwc3-msm.c`: USB core clock retention during power transitions.
- `drivers/mmc/host/sdhci-msm.c`: storage clock retention.
- `techpack/video_msmnile/msm/vidc/venus_hfi.c`: video clock retention policy.

These call sites mean the provider belongs to the Qualcomm common clock framework, not a GPU-only local workaround.

## Additional target-specific findings (2026-12-16)

- The pinned target `gpucc-sdm845.c` has two `clk_branch2_ops` clocks: `gpu_cc_cx_gmu_clk` with CBCR/enable offset `0x1098`, and `gpu_cc_cxo_clk` with offset `0x109c`. Its clock table does not contain the donor's expanded GPU clock set.
- The donor `clk_regmap.c` maintains a global list using `list_add()` and iterates it without a lock. It does not install a devm cleanup action for list membership. That implementation is not safe to transplant unchanged into a driver-unbind/lifetime-aware target.
- `devm_clk_hw_register()` adds its unregister devres after registration; a future registry entry must be removed in the correct reverse-devres order and synchronized against concurrent `qcom_clk_set_flags()` lookup.
- The target's stock branch2 ops currently provide enable/disable/is_enabled only. Adding retention flags to every branch2 clock without validating CBCR layout and call sites risks writing unrelated register bits.
- No selected target consumer currently justifies adding this API before the KGSL/USB/UFS/Venus port set is defined. The dependency is retained as a gate, not marked complete.

## Minimal safe port plan

1. Select and pin the exact target consumer(s), and map their clock handles/IDs to the target provider. Only then add a reviewed `include/linux/clk/qcom.h` API with the required flag enum/prototype, after checking namespace collisions.
2. Extend `clk_regmap.h` with the smallest necessary `clk_regmap_ops` and registry metadata. Avoid importing donor-only VDD, debugfs or runtime-PM features unless a selected target caller requires them.
3. Extend `clk-regmap.c` to maintain a safe registry of registered regmap clocks. Ensure devm teardown removes registry nodes; the donor's global-list lifetime must be reviewed rather than copied blindly.
4. Add `qcom_clk_set_flags()` to the appropriate common provider implementation with pointer/type validation and error propagation.
5. Add the branch2 callback and attach it through a branch2 init hook; preserve existing target clock prepare/enable behavior rather than wholesale replacing `clk_branch2_ops`.
6. Audit the exact SDM845 GPUCC branch clock IDs, register offsets, and whether all clocks using `clk_branch2_ops` implement the same CBCR layout before enabling the callback.
7. Add KUnit/static checks or a focused provider build; then compile the full kernel and validate GPU/USB/UFS clock transitions on hardware.

## Explicitly deferred

- Do not import the complete 5.4 `common.c`, `clk-regmap.c`, `clk-branch.c`, or all of `clk_regmap` structure fields wholesale.
- Do not port KGSL/SDE drivers until this provider and the other KGSL dependencies (QMP/AOP, secure memory, ION/DMA-BUF, SMMU and compat ioctl) are closed.
- Do not claim this provider fixes stuttering, GPU stability or bootability until runtime tests confirm it.
- Do not build or package `Image.gz` at this stage.

## Source references

- Target `clk-regmap.h`: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/drivers/clk/qcom/clk-regmap.h
- Target `clk-regmap.c`: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/drivers/clk/qcom/clk-regmap.c
- Target `clk-branch.c`: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/drivers/clk/qcom/clk-branch.c
- Donor `clk-regmap.h`: https://github.com/umrsrn1318/akedore-neo/blob/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/clk/qcom/clk-regmap.h
- Donor `clk-regmap.c`: https://github.com/umrsrn1318/akedore-neo/blob/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/clk/qcom/clk-regmap.c
- Donor `clk-branch.c`: https://github.com/umrsrn1318/akedore-neo/blob/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/clk/qcom/clk-branch.c
- Donor `common.c`: https://github.com/umrsrn1318/akedore-neo/blob/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/clk/qcom/common.c
- Donor `adreno_a6xx.c`: https://github.com/umrsrn1318/akedore-neo/blob/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/gpu/msm/adreno_a6xx.c
