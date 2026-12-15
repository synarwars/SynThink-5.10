# SDM845 / Beryllium camera backport plan

Status: source audit complete; no SDM845 downstream camera stack has been integrated or runtime-tested.

## Why this is a separate port

The ArrowOS vendor VINTF declares android.hardware.camera.provider@2.4 (legacy/0). The five Beryllium ROM FDTs contain the Qualcomm downstream camera topology:

- CSIPHY blocks: qcom,csiphy-v1.0
- CCI: qcom,cci
- CSID: qcom,csid170
- VFE: qcom,vfe170
- Lite CSID/VFE: qcom,csid-lite170 and qcom,vfe-lite170
- Sensor, EEPROM, actuator, OIS and flash children under CCI
- Reserved camera DMA region at 0x8bf00000

The selected Linux 5.10 source has a generic qcom-camss driver, but its implementation only enumerates the older 8x16/8x96 generations. It does not implement the SDM845 v170 CSIPHY/CSID/VFE path or the downstream MSM_CAMERA ioctl ABI expected by the ArrowOS legacy camera provider. The selected source tree has no drivers/media/platform/msm/camera_v2 directory.

Do not treat CONFIG_VIDEO_QCOM_CAMSS=y as SDM845 camera support. It is not a substitute for the downstream v170 stack.

## Reference source

Pinned Beryllium 4.9 reference tree:
https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/media/platform/msm/camera_v2

Key reference files:
- Kconfig: https://github.com/ethan-halsall/Simple-Kernel/blob/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/media/platform/msm/camera_v2/Kconfig
- Makefile: https://github.com/ethan-halsall/Simple-Kernel/blob/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/media/platform/msm/camera_v2/Makefile
- msm.c: https://github.com/ethan-halsall/Simple-Kernel/blob/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/media/platform/msm/camera_v2/msm.c

These are porting references, not code copied into the 5.10 tree yet.

## Port order

1. Freeze the 5.10 base build and verify UFS/ICE, ext4/f2fs, dm-verity, init/ramdisk and display boot path first.
2. Port common MSM camera core and resource manager, preserving the userspace ABI used by the legacy camera provider.
3. Port SDM845 v170 CSIPHY, CSID, VFE and CCI implementations, including clocks, regulators, interconnects, power domains, IOMMU and IRQ paths.
4. Port sensor, EEPROM, actuator, OIS and flash subdrivers only for the sensors present in the actual Beryllium DTB and vendor configuration.
5. Reconcile reserved-memory / camera DMA heap, IOMMU mappings, dma-buf, vb2 and V4L2 API changes against Linux 5.10.
6. Build each component as built-in initially. The audited ROM has no loadable vendor .ko modules and disables automatic module loading in init.
7. Validate probe order, camera enumeration, rear/front preview, capture, flash, OIS, suspend/resume and repeated camera open/close on hardware.

## Acceptance gates

- Kconfig dependencies resolve to y after olddefconfig.
- All five Beryllium DTB variants compile without schema or phandle errors.
- No unresolved symbols or modpost warnings attributable to the port.
- Sensor enumeration and camera provider startup succeed on-device.
- Preview, capture, flash/OIS where fitted, and suspend/resume pass runtime tests.

Until these gates pass, camera functionality is explicitly unsupported/unverified even if the kernel boots and the display works.
