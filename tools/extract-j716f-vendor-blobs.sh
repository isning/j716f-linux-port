#!/usr/bin/env bash
set -euo pipefail
VENDOR_MNT=${VENDOR_MNT:-/mnt/stock_vendor}
MODEM_MNT=${MODEM_MNT:-/mnt/stock_modem}
BT_MNT=${BT_MNT:-/mnt/stock_bt}
FW_DEST=${FW_DEST:-/lib/firmware}
BOARD_FW="$FW_DEST/qcom/sm8250/LENOVO/J716F"
mkdir -p "$BOARD_FW" "$FW_DEST/goodix" "$FW_DEST/cirrus" "$FW_DEST/qca" "$FW_DEST/qsee"
for base in adsp cdsp slpi venus a650_zap; do
    for src in "$MODEM_MNT/image" "$VENDOR_MNT/firmware"; do
        compgen -G "$src/${base}.*" >/dev/null 2>&1 && cp -vf "$src/${base}."* "$BOARD_FW/" || true
    done
done
[ -f "$VENDOR_MNT/firmware/a650_sqe.fw" ] && cp -vf "$VENDOR_MNT/firmware/a650_sqe.fw" "$FW_DEST/qcom/"
[ -f "$VENDOR_MNT/firmware/a650_gmu.bin" ] && cp -vf "$VENDOR_MNT/firmware/a650_gmu.bin" "$FW_DEST/qcom/"
for btf in htbtfw20.tlv htnv20.bin; do
    [ -f "$BT_MNT/image/$btf" ] && cp -vf "$BT_MNT/image/$btf" "$FW_DEST/qca/$btf"
done
for f in "$VENDOR_MNT"/firmware/*cs35l41* "$VENDOR_MNT"/etc/firmware/*cs35l41*; do
    [ -e "$f" ] && cp -vf "$f" "$FW_DEST/cirrus/$(basename "$f")"
done
