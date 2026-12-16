# Source intake checkpoint

## Correct source repository
- Repository URL supplied by user: https://github.com/umrsrn1318/akedore-neoni
- GitHub resolves the project as **https://github.com/umrsrn1318/akedore-neo** (repository title: Akedore-NEO).
- Read-only upstream branch: `akedore-neo`
- Commit: `435c610eeec8938f69134a63e7723fdb9c8fe6ed`
- Second branch: `akedore-neo-oc` at `8b87c48d32285d30e32baffdcec12cbfa0bbad14`.
- Upstream describes this as Linux **5.4.302** for POCO F1, explicitly for ROMs with a 5.4 vendor. Its README explicitly says the flash ZIP refuses 4.9 ROMs. Therefore it is a valuable Beryllium driver and device-integration donor, not a kernel that can be copied wholesale into the Linux 5.10 target or flashed to the user's 4.9 ROM.

## User-published source archives
- `hydra5.4.zip`: SHA-256 `b8304d5120cc5b939c85463638234161bd9f0748a0a30fb7c996906f99dbdc0d`, 1,131 entries.
- `rebaseexp.zip`: SHA-256 `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`, 1,131 entries.
- Both archives are verified by ZIP integrity checks. They are not duplicates: each has 306 paths absent from the other and 306 changed/alternative paths.
- Both contain a 105-file `gpu-msm/` KGSL/Adreno source snapshot. They also contain SDM845 device configs, display/DSI, camera, thermal, USB, and touch source material.
- `hydra5.4.zip` has `dts-qcom/` and `touchscreen/`; `rebaseexp.zip` has the corresponding `qcom/` and `touchscreen rebase/` variants. The rebase archive contains the FT5452/FT8719 upgrade source and related touch files.

## Pinned Linux 5.10 target
- `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` was fetched successfully as a full source tarball in GitHub Actions.
- Full intake artifact: `complete-source-intake-linux-5.10`, artifact ID `17036362399`, SHA-256 `9a78f7eba59a1b14d715903c8084ff7124b06eda5d0056f7ba20b00a012badf6`.
- Includes the pinned Linux 5.10 source tarball and both exact user archives. This provides a reproducible working source input without asking the user to upload anything again.

## Next implementation constraint
Port only compatible, required Beryllium pieces into the 5.10 target. Do not transplant the whole 5.4 tree, do not enable competing DRM/KGSL stacks blindly, and do not assume 5.4 kernel runtime fixes prove compatibility with the target 4.9 ROM/vendor ABI. Keep Image.gz deferred.