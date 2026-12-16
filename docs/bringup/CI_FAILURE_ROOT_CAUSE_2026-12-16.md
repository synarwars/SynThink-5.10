# CI failure root-cause and retry — 2026-12-16

## Confirmed failure cause

Inspected failed full-build workflow run 49822016606, job 153506676395, including decoded job logs. Kernel compilation and DTB compilation reached the Beryllium identity-matrix verifier. The actual compiled MP v2.1 DTB reported the correct hexadecimal identity:

- `qcom,board-id = 45 0` (decimal 69,0)
- `qcom,msm-id = 141 20001` (decimal 321,131073)

The verifier's final two calls had accidentally been joined by the literal characters `\n` on one shell line:

```bash
check_tuple sdm845-xiaomi-beryllium "45 0" "141 20001"\ncheck_tuple sdm845-xiaomi-beryllium-mp-v2.1 "45 0" "141 20001"
```

Bash therefore passed the appended text `ncheck_tuple` as part of the expected MSM-ID argument. The log showed the misleading expected value `141 20001ncheck_tuple`. This was a verifier source formatting defect, not a kernel compile failure or an observed DTB identity mismatch.

## Fix committed

- Commit: `26cf590a532265c5bd9ac4cefe5c855415cf4f1d`
- File: `.github/scripts/verify-beryllium-dtb-matrix.sh`
- Change: replaced the literal escaped newline with a real line break, keeping the canonical MP v2.1 identity check intact.
- Re-fetched the committed file from GitHub and confirmed the two `check_tuple` calls are now separate valid shell lines.

## Automatic validation started

The push triggered both workflows on the fix commit:
- Full build run: https://github.com/synarwars/SynThink-5.10/actions/runs/49825914214
- Patch validation run: https://github.com/synarwars/SynThink-5.10/actions/runs/49825914212

At audit time both runs were queued. They are not marked successful until GitHub Actions reports completed/success. The full build still compiles only the currently ported MP v2.1 DTB; the other four board variants remain deferred.

## Additional warning found

The same build log reports DTC warnings for `/soc@0/mdss@ae00000/dsi@ae94000/panel@0:reg` and missing explicit child `#address-cells` / `#size-cells` on that panel container. Compilation continued, but this warning is retained as a DTS cleanup item. Do not silence it globally; inspect the DSI panel binding and fix the parent/child address-cell contract in the actual source tree.

## Corrected status

- The earlier failure is now classified as a DTB verifier shell-line formatting bug.
- It is not evidence that the MP v2.1 identity was wrong.
- The fix has been committed and automatic CI has been triggered.
- No kernel boot, complete hardware-driver support, five-variant DTS port or Image.gz build is claimed.
