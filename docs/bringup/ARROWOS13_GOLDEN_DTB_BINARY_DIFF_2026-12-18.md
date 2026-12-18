# ArrowOS 4.9.337 golden-DTB binary comparison — 2026-12-18

## Inputs and method

- ROM reference: workflow artifact `ArrowOS13-beryllium-ROM-vendor-audit`, ID `17072797018`, archive SHA-256 `17392029d6a22a8294ff466a7eef0e9f8baf5129cf91e11fd2c5e187c0e59fb0`.
- Golden inputs: the five Beryllium DTBs extracted from ArrowOS 13 `boot.img`, plus the P2 v2.1 DTB from the alternate `boot-4.9-gua.img`.
- Candidate inputs: six DTBs in the verified Build #524 diagnostics artifact.
- Comparison used FDT headers, root board/MSM IDs, node/property inventory and compatible strings. It is a structural comparison, not proof that every changed property is wrong; Linux 5.10 upstream bindings and Linux 4.9 downstream bindings differ and require semantic mapping.

## Binary size and structural inventory

| Profile | Build #524 DTB | ROM golden | Build bytes | Golden bytes | Build nodes / properties | Golden nodes / properties |
|---|---|---|---:|---:|---:|---:|
| P0 v2 | `p0-v2.dtb` | ArrowOS P0 v2 | 93,049 | 477,770 | 838 / 3,090 | 3,273 / 15,468 |
| P0 v2.1 | `p0-v2.1.dtb` | ArrowOS P0 v2.1 | 92,959 | 477,692 | 838 / 3,088 | 3,273 / 15,466 |
| P1 v2.1 | `p1-v2.1.dtb` | ArrowOS P1 v2.1 | 92,959 | 477,692 | 838 / 3,088 | 3,273 / 15,466 |
| P2 v2.1 GUA | `p2-v2.1-gua.dtb` | GUA P2 v2.1 | 92,959 | 446,385 | 838 / 3,088 | 2,881 / 14,241 |
| MP v2.1 | `beryllium.dtb` | ArrowOS MP v2.1 | 92,959 | 477,692 | 838 / 3,088 | 3,273 / 15,466 |

The ordinary Build #524 P2 v2.1 DTB reports board-id `0x44` (decimal 68), which does not appear in either inspected ArrowOS or GUA Beryllium golden set. Both inspected P2 v2.1 golden DTBs report board-id `0x3e` (decimal 62). The recovery selector routes board 62 to the GUA-named payload and board 68 to the ordinary P2 payload. The board-68 mapping is therefore not justified by these ROM references and must remain an explicit unsupported/alternate-board case until another exact golden source is identified.

## Compatible-string gaps requiring semantic resolution

Across matched profiles, the Build #524 DTB has 158 unique compatible strings versus 319 in the ArrowOS golden DTB. 278 golden compatible strings are absent from the candidate DTB. Examples include:

- Legacy touch: `novatek,NVT-ts`, `focaltech,focal`. Current 5.10 driver bindings use other compatibles; a deliberate alias/property translation and panel match is needed.
- Camera/ISP: `qcom,cam-sensor`, `qcom,cam-cpas`, `qcom,cam-icp`, `qcom,cam-ipe`, `qcom,cam-isp`, `qcom,cam-bps`, `qcom,cam-fd`, `qcom,cam-jpeg`, `qcom,csid170`, `qcom,csiphy`, `qcom,cci`, `qcom,actuator`, `qcom,camera-flash`.
- Audio/remote subsystem and device support: `qcom,adsp-loader`, `qcom,cdsp-loader`, `qcom,avtimer`, `qca,wcn3990`.
- Other peripheral contracts: `fpc,fpc1020`, `goodix,fingerprint`, `leds-lm3644`, `linux,extcon-usb-gpio`.

These are audit leads, not a command to blindly copy every 4.9 compatible string into 5.10. Each node needs a corresponding 5.10 driver, binding and resource/power contract.

## Critical conclusion

Build #524's six DTB filenames and board identity tuples passing CI does **not** establish hardware completeness. The candidate trees are substantially smaller than their corresponding ROM golden FDTs and have a large vendor-compatible inventory gap. This is a major Linux 4.9.337 boot-compatibility blocker.

Do not flash/promote the current ZIP as a boot-safe release. The next DTB phase must:

1. Identify and map every ROM Beryllium golden FDT to its exact board/MSM tuple, including P2 0x3e; do not infer 0x44 without a source.
2. Build a node/property/compatible diff with phandle/reference resolution, not just textual or identity checks.
3. Preserve or semantically port boot-critical memory reservations, PMIC/regulators, pinctrl, clocks, SMMU/IOMMU, remoteproc, storage/ICE, display/touch, camera/ISP, USB and charging nodes.
4. Keep NVT/Tianma and FTS/EBBG mutually exclusive because their legacy nodes share reset/IRQ resources.
5. Rebuild and validate all supported board profiles before packaging; hardware boot and runtime tests remain mandatory.

The current comparison does not assert that the full Linux 4.9 downstream DTB should be reused unchanged by Linux 5.10. It demonstrates that the current candidate DTBs are not yet proven equivalent to the ROM hardware description.

## Pinned Linux 4.9 DTS source donor for semantic porting

A source-level Beryllium reference is available at:

- Repository: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium
- Commit: `49ad7e7fe816d44bc99f6cacd21c142e79e04e66` (Linux 4.9.337 device reference).
- Board files: `beryllium-mp-v2.1.dts`, `beryllium-p0-v2.dts`, `beryllium-p0-v2.1.dts`, `beryllium-p1-v2.1.dts`, `beryllium-p2-v2.1.dts`.
- Board include chain: `beryllium-p0.dtsi` → `beryllium-p1.dtsi` → `beryllium-p2.dtsi` → `beryllium-mp.dtsi`; matching board pinctrl include chain is also separate.
- Shared source includes `sdm845-v2.dtsi` / `sdm845-v2.1.dtsi`, `sdm845-pmic-overlay.dtsi`, `sdm845-pinctrl-overlay.dtsi`, `sdm845-sde-display.dtsi`, `sdm845-xiaomi-common.dtsi`, `beryllium-audio-overlay.dtsi`, and camera-sensor DTS files.

The donor is a source reference, not a drop-in Linux 5.10 DTS replacement. Its downstream nodes, macros, clock/pinctrl bindings and driver contracts must be mapped to the pinned 5.10 tree and its actual drivers. Preserve the exact ROM golden FDT as the acceptance reference; do not copy the entire 4.9 source unchanged and assume it is valid for 5.10.


## Correction to the prior P2 identity assumption

The previous generator comment and matrix check stated that ArrowOS P2 v2.1 used board-id 0x44 while GUA used 0x3e. Direct decoding of the extracted ArrowOS `boot.img` and alternate `boot-4.9-gua.img` contradicts that statement: both contain a P2 v2.1 golden FDT with board-id 0x3e (decimal 62), MSM ID 321/0x20001. The 0x44/decimal-68 candidate has no matching Beryllium P2 FDT in either inspected image. The source generator/selector must be corrected to use 0x3e for the target ArrowOS P2 profile; do not retain 0x44 as a target-ROM-supported identity without another independently verified ROM artifact.


## Touch-node comparison — exact ROM contract

The extracted ArrowOS P2 golden FDT contains both touch nodes on the same I2C controller:

- `/soc/i2c@a98000/novatek@62`: compatible `novatek,NVT-ts`, status `ok`, address 0x62, separate vddio/LAB/IBB supplies, legacy `reset-tddi`, `reset-gpio`, `irq-gpio` and PMX touch pinctrl states.
- `/soc/i2c@a98000/focaltech@38`: compatible `focaltech,focal`, address 0x38, same supply rails and shared reset/IRQ GPIO controller lines, 10-point touch, display range 0..0x438 by 0..0x8c6, project name `e10`, lockdown address 0x1fa0 and timeout register 0x3e8.

The Build #524 P2 candidate instead contains only `novatek,nt36672a` under the upstream-style `/soc@0/geniqup@ac0000/i2c@a98000/novatek@62` node and a `tianma,nt36672a` display panel. It has no Focaltech node and does not carry the legacy NVT node's supply/reset/IRQ/pinctrl property contract.

This means the candidate may bind its upstream-style NVT driver, but it does not preserve the ROM's FTS alternate-controller node or its full power/gesture contract. Do not add the FTS node by simply copying the legacy properties: the NVT and FTS nodes share reset/IRQ resources, and both drivers must not claim the same physical panel concurrently. The active panel/controller must be identified per hardware revision, and any FTS alternative must use a mutually exclusive DTB/profile with a driver that explicitly understands the legacy node or a reviewed compatible/property translation.

DT2W/DT2S still requires separate runtime policy verification: the kernel wake gesture path and Android display-off/display-on behavior are distinct.


## Critical subsystem node inventory

Direct compatible-string inventory of the P0 v2.1 candidate versus ArrowOS golden FDT:

| Subsystem | ArrowOS golden | Build #524 candidate | Result |
|---|---:|---:|---|
| QPNP PMIC/charger/fuel-gauge compatible nodes | 36 | 0 | Vendor PMIC/charger contract absent from candidate FDT |
| SMB charger nodes | 3 | 0 | SMB1355/SMB2 nodes absent |
| QNovo | 1 | 0 | QNovo node absent |
| Camera/ISP `cam-*` nodes | 25 | 0 | Vendor camera request manager, sensors, SMMU, ISP/CSID/CSIPHY nodes absent |
| VIDC vendor nodes | 9 | 0 | Candidate has upstream-style Venus node, but Build #524 config has Venus disabled |
| UFS controller/PHY | 2 | 2 | Compatible/binding names differ; needs driver contract validation |
| TSENS | 2 | 2 | Candidate uses `qcom,tsens-v2`; check target driver match and trip/cooling maps |
| SPMI temp alarm | 1 | 1 | Compatible present in both |
| KGSL/GPU/GMU nodes | 5 | 4 | Candidate has upstream-style GPU/GMU nodes, but production KGSL is disabled and vendor busmon/secure CB contract differs |
| USB DWC3 | 2 | 4 | Candidate includes two Qualcomm wrapper + two DWC3 core nodes; map host/device role, PHY, extcon and charger integration |

This is why enabling a generic Kconfig symbol is not enough. The target FDT and the target kernel drivers must agree on each device's compatible, resource ranges, clocks, power domains, IOMMU streams, interconnect paths, regulators and interrupts. The candidate currently lacks the ROM's downstream camera and charger nodes entirely.

