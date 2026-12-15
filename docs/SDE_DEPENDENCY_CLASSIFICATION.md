# SDM845 SDE dependency classification — Stage A result

Date: 2026-12-15  
Donor: `umrsrn1318/akedore-neo` at `435c610eeec8938f69134a63e7723fdb9c8fe6ed` (Linux 5.4.302, Beryllium)  
Target: pinned Linux 5.10.3 at `8675b51ec28a3feafed4e230dd9f62f11b3d8903`  
CI: [KGSL/SDE reference audit #82](https://github.com/synarwars/SynThink-5.10/actions/runs/49649113363), artifact `16930554716`.

## Verified static closure

- Donor `techpack/display/msm`: 227 files; 141 C/ASM sources.
- Donor Makefile object tokens: 140; 139 source objects resolved; zero unresolved Kbuild objects.
- SDE core objects gated by `CONFIG_DRM_MSM_SDE`: 52.
- Local quoted includes unresolved: zero.
- Target has upstream DRM/MSM (18 objects) and `CONFIG_DRM_MSM=y`; it has no `techpack/display` and `CONFIG_DRM_MSM_SDE` is disabled.
- 175 distinct external kernel headers were found; 30 are absent from target 5.10.3.

This is static inventory/closure only. It is not proof of API compatibility, a compile, panel probe, or device boot. Do not bulk-copy all 227 files.

## Missing-header triage

The labels below are a first-pass feature/call-site classification derived from the donor Kbuild groups and include users. Before Stage B, inspect each exact call site and config guard; no header-only shims or fake-success hardware stubs.

| Missing header | Initial classification | Stage B handling |
|---|---|---|
| `drm/drmP.h` | Core DRM API compatibility | Replace/bridge to target 5.10 DRM headers deliberately; audit all used DRM symbols and struct fields. |
| `drm/msm_drm_pp.h` | SDE post-processing API | Port only with SDE core and matching DRM property ABI. |
| `drm/sde_drm.h` | Vendor SDE UAPI/internal ABI | Preserve vendor ioctl/property definitions; check userspace-facing layouts. |
| `dt-bindings/clock/mdss-10nm-pll-clk.h` | DSI/PLL binding, generation-specific | Map to SDM845 DSI PLL nodes and target clock provider; do not copy unrelated PLL IDs. |
| `dt-bindings/clock/mdss-5nm-pll-clk.h` | Newer-generation PLL binding | Likely not needed for SDM845 first display path; prove no enabled object/DTS references it before exclusion. |
| `linux/clk/qcom.h` | Qualcomm clock-provider API | Required provider/API work; audit clock flags/helpers and export symbols against target 5.10.3. |
| `linux/haven/hh_irq_lend.h` | Trusted-VM/Haven IRQ lending | Feature-gated VM path; exclude only if its Kconfig and all call sites are disabled. |
| `linux/haven/hh_mem_notifier.h` | Trusted-VM/Haven memory notification | Feature-gated VM path; prove config guards before exclusion. |
| `linux/haven/hh_msgq.h` | Trusted-VM/Haven message queue | Feature-gated VM path; prove config guards before exclusion. |
| `linux/haven/hh_rm_drv.h` | Trusted-VM resource-manager API | Feature-gated VM path; prove config guards before exclusion. |
| `linux/hdcp_qseecom.h` | HDCP/QSEE secure service | Optional HDCP feature, but required if HDCP is enabled; do not advertise HDCP without provider. |
| `linux/incell.h` | Panel/incell extension | Panel-specific; inspect actual Arrosos panel compatible and whether the selected panel driver references it. |
| `linux/msm_dma_iommu_mapping.h` | Qualcomm DMA/IOMMU mapping | Core/platform memory mapping candidate; map to target IOMMU APIs before port. |
| `linux/msm_ext_display.h` | External display interface | DP/external display feature; exclude from first internal-panel-only build only after config/call-site proof. |
| `linux/msm_hdcp.h` | HDCP interface | Conditional HDCP/DP; port with QSEE provider only if feature is enabled. |
| `linux/msm_ion.h` | Legacy ION allocator ABI | Conditional legacy buffer/rotator integration; preserve ROM heap/flag semantics, not a wholesale modern ION replacement. |
| `linux/qtee_shmbridge.h` | QTEE secure shared memory | Secure display/HDCP feature dependency; keep affected secure features disabled until a real bridge provider exists. |
| `linux/sde_io_util.h` | SDE register/I/O utility | Core SDE dependency; port with matching resource mapping and MMIO semantics. |
| `linux/sde_rsc.h` | SDE RSC low-power controller | Optional `CONFIG_DRM_SDE_RSC`; disable only after verifying RSC is not required by the selected SDM845 panel/power path. |
| `linux/sde_vm_event.h` | SDE VM event integration | Feature-specific VM notification; classify by actual config/call sites; do not stub enabled VM operations. |
| `linux/soc/qcom/altmode-glink.h` | USB-C/DP Alt-Mode | External DP/USB-C path; not assumed needed for internal panel bring-up. |
| `linux/soc/qcom/fsa4480-i2c.h` | USB-C mux/switch | External DP/USB-C path; verify board wiring and enabled DP path. |
| `linux/soc/qcom/spmi-pmic-arb.h` | Qualcomm PMIC SPMI arbitration | Platform provider API; map to target SPMI/PMIC implementation if selected panel/power path uses it. |
| `linux/usb/dwc3-msm.h` | Qualcomm DWC3 USB integration | External DP/USB/Type-C support; not part of minimal internal display path unless call-site dependencies prove otherwise. |
| `linux/usb/usbpd.h` | USB Power Delivery | External DP/Type-C support; conditional. |
| `media/mmm_color_fmt.h` | Multimedia color-format definitions | Rotator/media interface; verify whether core SDE references it or only optional rotator/media objects. |
| `media/msm_media_info.h` | Qualcomm media metadata | Rotator/media interface; conditional unless selected SDE object directly requires it. |
| `media/msm_sde_rotator.h` | SDE rotator ABI | Separate `CONFIG_MSM_SDE_ROTATOR` feature; defer until core internal display path is built. |
| `soc/qcom/minidump.h` | Crash diagnostics | Optional diagnostics; use target's official disabled-config fallback or omit only after confirming calls are guarded. |
| `soc/qcom/secure_buffer.h` | Secure memory assignment | Security-critical when secure display buffers are enabled; never stub success. Disable secure-buffer features explicitly until a real provider is integrated. |

## Minimal internal-panel-first scope (proposed, not yet enabled)

1. Keep external DP, DP-MST, HDCP, USB-PD/Alt-Mode, rotator, SDE RSC and trusted-VM features out of the first SDE compile only after their Kconfig/object/call-site guards are verified.
2. Resolve the core DRM API transition, SDE UAPI, Qualcomm clock provider, IOMMU/DMA mapping, SDE I/O helpers, DSI/PLL and actual panel driver dependencies.
3. Keep secure display disabled unless the target secure-buffer/QTEE providers are implemented correctly. Ordinary non-secure framebuffer bring-up must not falsely claim secure-display support.
4. Keep upstream DRM/MSM source intact while building SDE as a separate, isolated integration patch series. Do not bind both drivers to the same display hardware node.
5. Compile the exact Arrosos13-compatible Beryllium defconfig with `W=1`; then inspect link symbols and DT binding coverage before any hardware test.

## Gate status

- [x] Donor source/Kbuild object closure: PASS.
- [x] Donor local include closure: PASS.
- [x] Target baseline unchanged (upstream DRM/MSM retained, SDE absent/disabled): PASS.
- [ ] 30 missing external headers classified by exact active call sites and config guards: IN PROGRESS (table above is triage, not final proof).
- [ ] SDE Stage B source port and compile: NOT STARTED.
- [ ] Physical panel probe / SurfaceFlinger validation: NOT TESTED.

The boot objective remains Linux 5.10 on the Arrosos13 ROM environment whose prior kernel is Linux 4.9, with ext4 first-stage mounts preserved. No system/vendor or firmware partition writes are part of this stage.
