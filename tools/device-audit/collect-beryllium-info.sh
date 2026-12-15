#!/system/bin/sh
# Collect non-secret POCO F1 board, panel and touchscreen identifiers.
# Run from adb shell on the currently booted ArrowOS ROM.
set -u

echo "=== Build / device properties ==="
for key in ro.product.device ro.product.model ro.boot.hardware ro.boot.boot_devices ro.boot.board_id ro.boot.hwrev ro.boot.revision ro.boot.slot_suffix; do
    value="$(getprop "$key" 2>/dev/null)"
    [ -n "$value" ] && echo "$key=$value"
done

echo
echo "=== Device-tree identity ==="
for node in \
    /proc/device-tree/model \
    /proc/device-tree/compatible \
    /proc/device-tree/qcom,board-id \
    /proc/device-tree/qcom,msm-id \
    /sys/firmware/devicetree/base/model \
    /sys/firmware/devicetree/base/compatible \
    /sys/firmware/devicetree/base/qcom,board-id \
    /sys/firmware/devicetree/base/qcom,msm-id; do
    [ -r "$node" ] || continue
    echo "-- $node"
    case "$node" in
        */model|*/compatible)
            tr '\000' ' ' < "$node"
            echo
            ;;
        *)
            od -An -tx1 "$node" 2>/dev/null || true
            ;;
    esac
done

echo
echo "=== Display / touch / fingerprint properties ==="
getprop 2>/dev/null | grep -Ei 'panel|display|touch|fingerprint|board|hardware|bootdevice' || true

echo
echo "=== I2C device names ==="
for node in /sys/bus/i2c/devices/*; do
    [ -r "$node/name" ] || continue
    printf '%s: ' "$node"
    cat "$node/name"
done

echo
echo "=== Relevant kernel log lines (may require root) ==="
dmesg 2>/dev/null | grep -Ei 'novatek|focaltech|nt36|fts|goodix|fpc|panel|mdss|dsi|board.?id' | tail -n 160 || true

echo
echo "Collection complete. Share this output after removing any unrelated personal properties."
