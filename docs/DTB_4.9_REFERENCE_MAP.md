# Beryllium Linux 4.9 DTB reference map

## Reference source

- Repository: https://github.com/PixelExperience-Devices/kernel_xiaomi_beryllium
- Branch: `thirteen`
- Reference directory: `arch/arm64/boot/dts/qcom/`
- Files reviewed: `beryllium-mp-v2.1.dts`, `beryllium-p0-v2.dts`, `beryllium-p0-v2.1.dts`, `beryllium-p1-v2.1.dts`, `beryllium-p2-v2.1.dts`, the corresponding `beryllium-*-pinctrl.dtsi`, and `beryllium-p0.dtsi` through `beryllium-mp.dtsi`.
- This is an independent Linux 4.9 device-tree reference, not proof that every shipped ArrowOS ROM uses the same FDT or panel wiring.

## What the source actually says

| Profile | SoC include | Board ID | Board overlay |
|---|---|---:|---|
| P0 v2 | `sdm845-v2.dtsi` | 60 / 0x3c | `beryllium-p0.dtsi`, P0 pinctrl |
| P0 v2.1 | `sdm845-v2.1.dtsi` | 60 / 0x3c | `beryllium-p0.dtsi`, P0 pinctrl |
| P1 v2.1 | `sdm845-v2.1.dtsi` | 61 / 0x3d | `beryllium-p1.dtsi`, P1 pinctrl |
| P2 v2.1 | `sdm845-v2.1.dtsi` | 62 / 0x3e | `beryllium-p2.dtsi`, P2 pinctrl |
| MP v2.1 | `sdm845-v2.1.dtsi` | 69 / 0x45 | `beryllium-mp.dtsi`, MP pinctrl |

The source's overlay chain is cumulative: `beryllium-p1.dtsi` includes `beryllium-p0.dtsi`; `beryllium-p2.dtsi` includes P1; and `beryllium-mp.dtsi` includes P2. P1/P2/MP pinctrl files similarly include the previous revision's pinctrl. Therefore the common P0 board wiring is inherited, not a set of independent full board descriptions.

## Hardware facts worth carrying into the 5.10 port

- The P0 v2 and P0 v2.1 variants use different SDM845 SoC revision includes (v2 vs v2.1), despite sharing board ID 60 and the P0 board/pinctrl overlays. The current 5.10 profile generator changes only identity plus the three already-audited P0 deltas; this does not yet prove the SDM845 revision-specific payload is equivalent.
- P0's 4.9 board overlay contains the Beryllium common peripheral wiring, display fixed regulators, fingerprint alternatives, battery thermal message table, UFS/SD-card details, and camera sensor include. Port these nodes only after binding/API and actual ROM FDT comparison; do not paste 4.9 overlay text into 5.10 blindly.
- The P0 pinctrl source declares touchscreen interrupt GPIO31 and reset GPIO32, with explicit active/suspend configurations. These are useful cross-checks for FTS/NVT DT wiring, not authorization to enable both touch drivers or wake gestures simultaneously.
- The same P0 pinctrl reference includes other device-specific GPIO groups (including flash LED and SBU controls). Their pin states must remain tied to their matching board revision and consumer nodes.
- P2 v2.1 in this reference is board ID 0x3e. A separate ArrowOS golden reference in this project reports 0x44. Keep these as separate source profiles until the target bootloader/FDT selection is resolved; never overwrite one with the other based on the PE reference alone.

## Port status and guardrails

- The 5.10 generator currently derives revision profiles from the MP v2.1 target DTS. Its profile differentiation audit correctly reports identity-only variants except for the explicitly modeled P0 v2 flags and separate KGSL test overlay.
- This reference establishes an inherited 4.9 board-overlay chain, but not a ready-made, semantically compatible 5.10 overlay. Next port work is to compare the expanded 4.9 FDT against each matching 5.10 profile by node/property (panel, touch, regulators, GPIO/IRQ, pinctrl, UFS/ICE, USB PHY, PMIC/thermal, camera, GPU/GMU, reserved memory) and translate only supported properties.
- Do not enable `wakeup-source` on touchscreen nodes by default. Confirm interrupt polarity, pinctrl sleep state, regulator sequencing and panel/controller pairing first.
- This audit does not certify physical boot, display, touch, charging, camera, thermal, GPU or suspend/resume behavior.
