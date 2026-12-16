# Arrosos13 ROM FDT vs Build #189 DTB — compatible audit

Inputs: ROM MP v2.1 FDT extracted from boot-compatibility artifact 16933861045; generated Build #189 DTB from run 49700790819. Both report board ID 0x45/subrevision 0 and MSM ID 321/131073.

| Interface | ROM FDT | Build #189 FDT |
|---|---:|---:|
| KGSL 3D / busmon / GMU | 1 each | 0 |
| SDE KMS | 1 | 0 |
| Vendor DSI controller v2.2 / PHY v3.0 | 2 each | 0 |
| Mainline Adreno 630.2 / SDM845 DPU | 0 | 1 each |
| Generic UFS qcom,ufshc | 1 | 1 |
| SDM845 UFS compatible | 0 | 1 |
| TSENS qcom,sdm845-tsens | 2 | 2 |
| Vendor IPA qcom,ipa | 1 | 0 |
| SDM845 IPA qcom,sdm845-ipa | 0 | 1 |
| Camera sensor / CSIPHY / CCI | 4 / 4 / 1 | 0 / 0 / 0 (CCI target node disabled and differently named) |
| MSM VIDC | 1 | 0 |
| SDM845 Venus v2 | 0 | 1 |
| AOP QMP qcom,qmp-mbox | 1 | 0 |
| AOSS QMP qcom,sdm845-aoss-qmp | 0 | 1 |

Touch: ROM has Novatek `novatek,NVT-ts` status ok and FocalTech `focaltech,focal`. Build #189 has `novatek,nt36525` with no status property and no FocalTech node. These compatibles are not interchangeable without chip ID, firmware, GPIO, regulator and notifier proof.

USB: both trees have two DWC3 child nodes; Build #189 enables the main controller and disables the secondary. Config lacks DWC3 host and dual-role.

**Decision:** Build #189 is not yet Android vendor ABI compatible with Arrosos13 for GPU/display, IPA, camera, video, AOP QMP or touchscreen. Do not assume DRM/MSM is KGSL/SDE compatible. This is static FDT evidence only, not a runtime hardware test.
