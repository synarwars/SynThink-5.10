# Build #215 — verified source-stage and DTB audit

Date: 2026-12-16
Workflow: https://github.com/synarwars/SynThink-5.10/actions/runs/49725619776
Commit: 470ed0786988129aba388d250110031e172b90f9
Pinned source: 8675b51ec28a3feafed4e230dd9f62f11b3d8903

## CI result

All Build #215 steps completed successfully:
- checkout pinned source and submodules;
- verify source pins;
- install and verify pinned Neutron Clang/LLVM;
- compile and link vmlinux;
- generate Beryllium DTB;
- verify kernel config and DTB;
- run the generated-DTB audit;
- collect and upload diagnostics.

Artifact: SynThink-5.10-beryllium-build-diagnostics (150,217,426 bytes).
Artifact extracted locally to /mnt/data/SynThink-5.10-audit/build215/.

SHA-256:
- vmlinux: 23f2aadd4828fc25b351ae85c077d66e9e433f367857162a87811c14891f0dd9
- sdm845-xiaomi-beryllium.dtb: cbadeeeb74eaaca484b7214807b25f6edb55264bdc2e55ceb4b54e9bc5a79f8a

Source commit recorded by artifact: 8675b51ec28a3feafed4e230dd9f62f11b3d8903.

## DTB audit result

PASS:
- root compatible contains xiaomi,beryllium and qcom,sdm845;
- Adreno 630.2 GPU node exists;
- reserved-memory node exists (20 child nodes);
- Novatek node exists;
- DSI panel node exists.

Warnings:
- generated NVT compatible is novatek,nt36672a, not novatek,NVT-ts;
- no FTS-compatible node exists in this generated DTB.

Therefore the DTB audit passes its structural baseline, but the touchscreen warnings are not accepted as hardware-ready. The exact Arrosos13 selected FDT/DTBO is still required before changing bindings or enabling an FTS alternative.

## Configuration and subsystem evidence

Confirmed in resolved config:
- Android Binder IPC;
- CONFIG_KSU=y and CONFIG_KSU_MANUAL_HOOK=y;
- CPUFreq and schedutil;
- thermal framework and QCOM TSENS;
- zRAM/zsmalloc, ext4/F2FS, LZ4 compression/decompression;
- ARM SMMU, ION, DRM/MSM;
- DWC3, USB gadget/configfs, Type-C;
- generic V4L2, ASoC, WLAN/CFG80211 and Bluetooth.

Not present in resolved config:
- CONFIG_QCOM_KGSL and vendor KGSL source;
- Qualcomm camera ISP/ICP/CSIPHY/CSID/CCI/VFE driver stack;
- dedicated charger/fuel-gauge config symbols.

This means kernel framework/config presence must not be conflated with working hardware integration. GPU vendor ABI, camera and battery charging remain blocked.

## Touch gesture source inspection

Pinned source inspection confirms:
- NVT nt36xxx suspend handler disables the IRQ, sends ENTER_SLEEP and asserts reset; it does not parse a double-tap gesture or arm an IRQ wake path.
- EDT FT5x06 suspend returns immediately when device_may_wakeup() is true, but the inspected path does not implement a gesture packet parser or enable_irq_wake(). The normal non-wakeup path enters hibernate/power-off.
- No FT8719 or FT5452-specific compatible/firmware/pramboot integration has been proven in the generated DTB.
- A wake command constant or device_may_wakeup() check alone is not DT2W/DT2S support.

NVT remains 100% project priority, FT8719 60%, FT5452 40%. These are engineering priority weights. Implementing gestures safely requires the actual controller/firmware protocol, IRQ wake behavior, regulator sequencing, input events and Android display policy. DT2S is primarily display/system policy, not a touch-controller-only function.

## Warnings

The successful build log contains compiler warnings (including IPv6 const initialization, USB gadget unused/bitfield warnings, touchscreen unused variable, V4L2 const initialization, and other unused variables). No warning caused the link to fail. They are recorded for a later warning triage; do not silence them blindly.

## Acceptance

- Source-stage compile/link: PASS.
- DTB structural audit: PASS with NVT/FTS warnings.
- BakaSU Manual Hook compile integration: PASS (source audit + config); runtime root test NOT DONE.
- Magisk ramdisk integration: NOT TESTED.
- Touch NVT/FTS and DT2W/DT2S runtime: BLOCKED.
- GPU KGSL/display vendor ABI: BLOCKED.
- Camera: BLOCKED.
- Charging/battery gauge: BLOCKED.
- Arrosos13 Linux 4.9 ROM boot compatibility: NOT PROVEN.
- Physical device boot: NOT TESTED.
- Image.gz and boot-image repack: DEFERRED.

## Next gate

Obtain exact Arrosos13 boot.img and live FDT (/sys/firmware/fdt), plus DTBO/vendor firmware where present. Decode boot header and selected DTB, compare every reserved-memory and board-specific node, then close early boot, SMMU/display handoff and storage/init dependencies. Do not flash this source-stage artifact.
