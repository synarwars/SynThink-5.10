# Build #217 — generated Beryllium DTB audit

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49725619776
- Run number: 217
- Commit: 470ed0786988129aba388d250110031e172b90f9
- Result: SUCCESS
- Source Audit #595: https://github.com/synarwars/SynThink-5.10/actions/runs/49725815416 — SUCCESS.

## Verified steps

- Pinned full source/submodule checkout and source verification passed.
- Neutron Clang/LLVM toolchain setup and verification passed.
- vmlinux link passed.
- Beryllium DTB generation and existing config/DTB checks passed.
- New post-build tools/audit_beryllium_dtb.py step passed.
- Diagnostic artifact upload passed.

## DTB structural checks

All six required checks passed:
1. xiaomi,beryllium root compatible.
2. qcom,sdm845 root compatible.
3. Adreno 630 GPU node present.
4. Reserved-memory node(s) present.
5. Novatek node present.
6. DSI panel node present.

## Warnings — expected remaining integration gaps

- Generated NVT node is novatek,nt36672a, not the vendor novatek,NVT-ts compatible from the Beryllium 4.9.337/5.4.302 DTS.
- No FTS-compatible node exists in the generated DTB. FTS is an alternate panel variant and must not be activated against the current NVT panel.
- These warnings do not fail the structural build; they remain unresolved vendor DTS/driver integration gates.

## Artifact

- Diagnostics artifact ID: 16966431629
- Size: 150,217,426 bytes
- Contains vmlinux, Beryllium DTB, resolved config, build log, source metadata and dtb-audit.json.

## Scope boundary

This proves a successful source-stage vmlinux + DTB build and structural DTB audit only. It does not prove ROM FDT equivalence, panel probe, gestures, KGSL, camera, charging, runtime root, or physical boot. Image.gz and boot-image repacking remain deferred.
