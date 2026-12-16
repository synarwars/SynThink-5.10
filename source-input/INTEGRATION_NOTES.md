# SynThink 5.10 source intake and integration notes

## Pinned target
- `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Linux 5.10.3; Beryllium SDM845.

## User-provided source archives
- `hydra5.4.zip` SHA-256: `b8304d5120cc5b939c85463638234161bd9f0748a0a30fb7c996906f99dbdc0d`
- `rebaseexp.zip` SHA-256: `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`
- Both archives passed ZIP integrity checks and were extracted by the source intake workflow.
- Each archive contains 1,077 files in a selective source overlay, not a complete standalone kernel checkout. Both include KGSL/Adreno, DRM/MSM, touch, DTS and config source subsets. Their differences must be preserved and compared, not arbitrarily choosing one.

## Additional Beryllium donor repository
- Repository: `umrsrn1318/akedore-neo`
- Branch: `akedore-neo`
- Commit: `435c610eeec8938f69134a63e7723fdb9c8fe6ed`
- Kernel: Linux 5.4.302 for POCO F1.
- The donor includes `drivers/gpu/msm` KGSL/Adreno A6xx, Beryllium DTS variants, and Qualcomm USB/thermal/power/camera support.
- License: GPL-2.0.
- Role: donor/reference only; do not replace the Linux 5.10 target wholesale.

## Porting constraints
- Preserve the Linux 5.10 target and its core APIs; do not replace the target with Linux 5.4 or 4.9.
- Port KGSL, SDE/display, touch, camera/media, charger/PMIC, TSENS/thermal, USB/DWC3 and other vendor components as coherent dependency closures, including Kconfig, Makefiles, headers, DT bindings, DTS and firmware references.
- Do not enable a driver solely by adding a config symbol. It must compile, bind to the correct DT, satisfy userspace/vendor ABI and be validated on Beryllium.
- The 5.10 image and flash package remain deferred until source integration and final validation are complete.
