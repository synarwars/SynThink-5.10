# SDM845 v2 / v2.1 driver-match audit for Beryllium

Updated: 2026-12-15  
Kernel source commit checked: pundiramit/linux 8675b51ec28a3feafed4e230dd9f62f11b3d8903 (beryllium-android-5.10).

## Why this audit exists

The ROM golden DTBs prove that P0 v2.1/P1 v2.1/P2 v2.1/MP v2.1 share the same effective hardware properties, while P0 v2 has three SoC-specific properties. Before copying those deltas into the 5.10 DTS, every compatible string and property must bind to a real driver in the selected source.

The current selected Linux 5.10 branch is upstream-style and does not carry the vendor's v2-specific compatibles in all relevant driver match tables.

## Exact selected-branch findings

| Function | Compatible/property in downstream ROM | Selected 5.10 driver finding | Required action |
|---|---|---|---|
| GCC clock controller | P0 v2: `qcom,gcc-sdm845-v2`; v2.1: `qcom,gcc-sdm845-v2.1` | `drivers/clk/qcom/gcc-sdm845.c` matches only `qcom,gcc-sdm845` | Add an explicit, reviewed compatible mapping only after confirming v2/v2.1 register tables and clock differences. Do not assume aliasing is safe. |
| SPMI PMIC arbiter | P0 v2 has `qcom,enable-ahb-bus-workaround` | `drivers/spmi/spmi-pmic-arb.c` matches only `qcom,spmi-pmic-arb`; the checked source contains no parser for `qcom,enable-ahb-bus-workaround` | Determine the exact workaround behavior from the matching vendor 4.9 implementation and port it with a version/quirk flag. Merely adding the DT property is ineffective. |
| Pinctrl / TLMM | Downstream v2 layer sets `qcom,sdm845-pinctrl-v2` | `drivers/pinctrl/qcom/pinctrl-sdm845.c` matches only `qcom,sdm845-pinctrl` | Verify v2 pin register layout/quirks; add compatible data/fallback only if the generic register map is proven correct. |
| PDC interrupt controller | Downstream v2 layer uses `qcom,pdc-sdm845-v2` | `drivers/irqchip/qcom-pdc.c` matches only `qcom,pdc`; the upstream-style base DTS uses `qcom,sdm845-pdc` plus `qcom,pdc` fallback | Preserve a generic fallback or add revision-specific match data after checking interrupt ranges and register layout. |
| Apps SMMU | P0 v2 has `qcom,no-asid-retention`; v2.1 removes it | Checked `arm-smmu.c` and `arm-smmu-qcom.c` do not parse `qcom,no-asid-retention` | Trace the exact vendor 4.9 behavior; if required, implement a documented Qualcomm SMMU quirk rather than leaving an ignored property. |
| PDC/clock/TLMM SoC nodes | Downstream SoC v2/v2.1 files override PDC, TLMM, GCC, CPU/GCC/camera/display/GPU/video clock and SMMU nodes | Selected upstream 5.10 `sdm845.dtsi` uses generic SDM845 nodes and generic match strings | Port only proven hardware differences. Maintain explicit compatible fallbacks so every enabled node binds to a driver. |

## Critical implication

A DTB can compile and still contain compatible strings for which no Linux driver matches. That device then silently loses the relevant controller/clock/interrupt service, which can prevent storage, touch, display, or other peripherals from probing.

The current Build #157 proves the generic MP v2.1 DTS builds. It does **not** prove the downstream v2/v2.1 driver contracts or P0 v2 behavior. The three P0 v2 properties must not be added as cosmetic metadata.

## Required source work before enabling all-five DTB CI

1. Retrieve the exact matching Beryllium vendor 4.9 implementation for GCC v2/v2.1, SPMI AHB workaround, TLMM v2, PDC v2 and SMMU ASID retention.
2. Compare register offsets, bit definitions, clock maps, IRQ ranges and initialization ordering with the selected 5.10 drivers.
3. For each controller, choose one of: proven generic-compatible fallback, a small revision-specific match-data quirk, or a separate versioned driver table.
4. Add compile-time assertions and source-level tests that each DT compatible is matched by a driver in the built source.
5. Compile all five DTBs and verify driver match coverage; then validate actual probe order and logs on hardware.
6. Do not enable the P0 v2 board identity in a flashable build until these driver matches and the reserved-memory map are resolved.

## Status

- [x] ROM golden five-DTB diff established the exact three P0 v2 deltas.
- [x] Checked selected 5.10 GCC, SPMI, TLMM, PDC and SMMU match tables.
- [x] Identified missing v2/v2.1 compatible matches and ignored P0 v2 properties.
- [ ] Retrieve/pin matching vendor 4.9 driver implementations.
- [ ] Port and test GCC, SPMI, TLMM, PDC and SMMU revision quirks.
- [ ] Verify no enabled DT node is left without a matching driver.
- [ ] Build and boot-test all five board identities.

No boot-safety claim is made from DTB compilation alone.
