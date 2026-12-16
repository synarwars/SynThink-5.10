# KGSL / display Stage H — SDE, DPU, DSI, panel and HWC ownership audit

Date: 2026-12-16  
Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)  
Beryllium donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed` (Linux 5.4.302)

## Verdict

**Stage H source inventory: PARTIAL. Display ownership and ROM HWC ABI are not yet proven. No display, DSI, panel, DTS, Kconfig or Kbuild source was modified.**

The target tree uses upstream DRM/MSM with DPU and DSI components. The Beryllium donor carries Qualcomm vendor SDE and DSI techpack code. These are not source-identical implementations and should not be combined by enabling both stacks on the same MDSS/DPU/DSI hardware.

## Target display stack

Pinned target source includes:
- `drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c` blob `d93c44f6996dbcde9a13eee58b43c36158052efb`: DRM/KMS DPU atomic display pipeline.
- `drivers/gpu/drm/msm/dsi/dsi.c` blob `627048851d99c5699e7f654becaf40c2a1eb6fb6`: DRM component-based DSI host/PHY/manager integration.
- Common SDM845 DTS has DPU/MDSS, DSI, GPU and SMMU nodes.
- Beryllium board DTS blob `711b0696eea3e6488e9f865f55fb20cb1ef0dc62` supplies board regulators and a DSI panel endpoint.

## Donor display stack

Pinned Beryllium donor has:
- `techpack/display/msm/sde/sde_kms.c` blob `f60b42054fd659b2565e9de1e14ca6b574271029` (5,061 lines), vendor SDE KMS, secure display hooks, display power events, performance and connector integration.
- `techpack/display/msm/dsi/dsi_display.c` blob `71496df83739924506d5f91fc7fb9b516885eb4c` (8,886 lines), vendor DSI display/panel/clock/power/host orchestration.
- Vendor SDE/DSI includes Qualcomm techpack-specific APIs and additional integration paths, including secure display/QTEE interfaces. A file-level transplant is not safe without the complete dependency and DRM core version review.

## Panel and board identity caveat

The target Beryllium DTS contains a panel description with compatible `novatek,nt36525` and an explicit TODO comment that it should instead be `novatek,nt36672a`. The same board DTS also contains a Tianma `tianma,nt36672a` DSI panel endpoint. This indicates panel variant uncertainty in the source tree; it does not prove the physical panel/controller revision of the user's device.

Do not infer that FT5452/FT8719 touchscreen controller identity from the display panel compatible string. Touch controller and DSI panel are separate devices and require separate stock DT/driver evidence.

## ROM userspace / HWC ABI gate

The Arrosos13 vendor image inventory contains Adreno EGL/GLES/Vulkan, gralloc and HWC libraries. Their presence alone does not prove they can operate with the target DRM DPU/KMS stack. Before choosing DRM DPU versus vendor SDE, inspect the exact vendor HWC/gralloc binaries and their expected kernel interfaces:
- DRM render node / KMS atomic interface and format/modifier support;
- legacy MSM framebuffer/MDP ioctls and SDE private ioctls;
- sync fence timeline and buffer-fence behavior;
- DMA-BUF/ION allocation, secure display and protected buffer paths;
- virtual display, writeback, rotator, compression (UBWC), color processing and HDR features;
- panel mode, DSC, PHY timing, backlight and ESD recovery;
- continuous splash/bootloader handoff and first modeset behavior.

The actual vendor binary ioctl usage and the ROM-selected DTB have not yet been reverse-audited in this Stage H checkpoint. Therefore no claim is made that the current DRM DPU target is compatible with the shipped HWC.

## Ownership decision

1. Select one display driver stack for the physical DPU/MDSS/DSI hardware. Do not bind target DRM DPU and imported vendor SDE as competing owners.
2. Keep the existing target DRM DPU/DSI as the baseline until HWC ABI evidence demonstrates whether it can serve the ROM.
3. If vendor SDE is required, port it as a complete, version-matched stack with its DSI, clock, regulator, SMMU, ION/DMA-BUF, fence and secure-display dependencies; do not copy only `sde_kms.c`.
4. Resolve exact Tianma/Novatek panel variant and DSI timing from the ROM DTB or stock device evidence before changing panel nodes.
5. Keep secure display disabled until Stage D SCM/HYP assignment and secure buffer ownership are closed.
6. Reconcile GPU/DSI power domains and clocks with Stage G; avoid duplicated power or reset control.

## Stage H status

- [x] Target DRM DPU KMS and DSI component architecture identified.
- [x] Donor SDE KMS and vendor DSI display stack inventoried.
- [x] Beryllium panel compatible ambiguity found in target DTS.
- [ ] Extract exact panel compatible, mode, DSC, PHY timing, reset, regulator and backlight from ROM-selected DTB.
- [ ] Inspect Arrosos13 HWC/gralloc binary imports/ioctl usage and expected display kernel ABI.
- [ ] Compare DRM atomic/fence/format/modifier behavior with vendor HWC expectations.
- [ ] Decide single DPU/SDE ownership model.
- [ ] Verify secure display/writeback/rotator/UBWC feature dependencies.
- [ ] Build and test panel initialization, first modeset, brightness, ESD, suspend/resume and HWC composition on hardware.

**Current status: TARGET DRM DPU/DSI SOURCE PRESENT; DONOR SDE/DSI SOURCE INVENTORIED; HWC ABI NOT PROVEN; PANEL REVISION NOT PROVEN; PHYSICAL DISPLAY TEST NOT RUN.**

## Next framework

Stage I — board peripheral and platform feature matrix: touchscreen FTS/NVT, camera/media, USB/OTG/charging, audio/modem/sensors, thermal, CPU/GPU frequency, memory reclaim/LMK/zRAM. Each subsystem must be matched to actual Beryllium ROM DT/vendor ABI before source import or tuning.
