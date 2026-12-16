# Build #189 — generated DTB/config and BakaSU link audit

Date: 2026-12-16. Source: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`. Workflow: https://github.com/synarwars/SynThink-5.10/actions/runs/49700790819.

- Artifact ZIP integrity PASS. `vmlinux` (339,131,136 bytes) and `sdm845-xiaomi-beryllium.dtb` (87,814 bytes) SHA-256 both match the artifact manifest.
- DTB model Xiaomi Pocophone F1, compatible xiaomi,beryllium/qcom,sdm845, board ID 0x45 subrevision 0.
- XBL reservation is 0x85d00000 + 0x200000 and matches the Arrosos13 MP v2.1 FDT candidate.
- ROM-vs-kernel reserved-memory comparison: 15 exact ranges, 4 ROM unmatched, 5 kernel unmatched, 4 cross-tree intersections within the ROM removed-region. Removed-region endpoint remains 2 MiB different (ROM 0x8a900000, kernel split reservations to 0x8ab00000).
- Mainline Adreno 630.2/DPU node present; KGSL config and vendor KGSL/SDE nodes absent. Target AOSS QMP is not the ROM qcom,qmp-mbox transport.
- ROM NVT compatible novatek,NVT-ts and focaltech,focal nodes are not present in Build #189. Build #189 has novatek,nt36525 with no status property. FTS driver/config absent.
- ROM camera sensor/CSIPHY/CCI and MSM VIDC nodes are absent or use different target bindings. IPA compatible also differs.
- Config: KSU Manual Hook enabled; MODULES disabled; NT36XXX enabled; UFS/ext4, TSENS/thermal, CPUFreq, PSI/MEMCG/zRAM enabled; DWC3 host/dual-role disabled.
- BakaSU vmlinux symbols include ksu_handle_execveat, ksu_handle_faccessat, ksu_handle_setuid, ksu_handle_sys_read, ksu_init_rc_hook and ksu_init_symbol_resolver. This is linked-code evidence, not runtime root or boot proof.
- Full direct compatible diff and complete reservation table are retained in the local audit notes bundle. Physical boot remains NOT TESTED.
