# POCO F1 board and panel identity collection

The ArrowOS boot image contains five Beryllium FDT variants. The current Linux 5.10 DTS selects MP v2.1 only, so the physical board ID must be confirmed before choosing a final DTB.

## Collect from the currently booted ArrowOS ROM

From the repository root on a computer with ADB:

\`\`\`sh
adb push tools/device-audit/collect-beryllium-info.sh /data/local/tmp/collect-beryllium-info.sh
adb shell sh /data/local/tmp/collect-beryllium-info.sh
\`\`\`

If Android denies access to dmesg, run the last command with the ROM's existing root method:

\`\`\`sh
adb shell su -c 'sh /data/local/tmp/collect-beryllium-info.sh'
\`\`\`

The script collects only device build properties, device-tree model/compatible/board-id/msm-id, I2C device names and relevant kernel log lines. It intentionally does not print serial numbers, IMEI, MAC addresses or user files.

## Known Beryllium FDT board mapping from the ArrowOS boot image

| Variant | qcom,board-id | qcom,msm-id |
|---|---:|---:|
| P0 v2 | 60 | 0x20000 |
| P0 v2.1 | 60 | 0x20001 |
| P1 v2.1 | 61 | 0x20001 |
| P2 v2.1 | 62 | 0x20001 |
| MP v2.1 | 69 | 0x20001 |

The qcom,board-id and qcom,msm-id cells are big-endian 32-bit values in the flattened device tree; the script prints their raw bytes. Do not infer the board revision from the phone marketing name alone.

## Panel and touchscreen identity

The ROM FDT database contains four panel descriptors:
- Tianma NT36672A video, 1080x2246.
- Tianma RM69299 command mode, 1080x2248.
- EBBG FT8716 video, 1080x2160.
- EBBG FT8719 video, 1080x2246.

It also contains both Novatek NVT at I2C 0x62 and FocalTech at I2C 0x38 in each Beryllium FDT. Their presence in the DTB does not prove which controller/panel is physically populated or selected.

If the script output does not identify the panel, collect these additional read-only diagnostics:

\`\`\`sh
adb shell dumpsys SurfaceFlinger | grep -Ei 'display|panel|tianma|ebbg|rm69299|nt36672'
adb shell 'for f in /sys/class/graphics/fb0/name /sys/class/graphics/fb0/modes; do [ -r "$f" ] && echo "$f: $(cat "$f")"; done'
adb shell 'for d in /sys/bus/i2c/devices/*; do [ -r "$d/name" ] && echo "$d $(cat "$d/name")"; done'
\`\`\`

Do not flash a DTB selected only from a guess. The board ID and panel/controller evidence are required before the final DTB variant and touch driver power sequence can be marked complete.
