#!/usr/bin/env bash
# ==============================================================================
# Lenovo Xiaoxin Pad Pro 2021 (TB-J716F / SM8250-AC)
# All-in-One Host-Side ADB Cold Backup, Firmware/Calibration Extractor & Packager
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="${1:-./extracted-j716f}"
ADB_BIN="${ADB:-adb}"
if [ -n "${ADB_SERIAL:-}" ]; then
    ADB_CMD=("$ADB_BIN" -s "$ADB_SERIAL")
else
    ADB_CMD=("$ADB_BIN")
fi

mkdir -p "$OUT_DIR/backups" "$OUT_DIR/raw"

echo "== [0/4] Probing Lenovo TB-J716F over ADB =="
if ! "${ADB_CMD[@]}" get-state >/dev/null 2>&1; then
    echo "Waiting for ADB device (connect tablet in Android or TWRP Recovery)..."
    "${ADB_CMD[@]}" wait-for-any-device
fi

STATE="$("${ADB_CMD[@]}" get-state 2>/dev/null || echo unknown)"
SLOT="$("${ADB_CMD[@]}" shell getprop ro.boot.slot_suffix 2>/dev/null | tr -d '\r\n' || true)"
[ -z "$SLOT" ] && SLOT="_a"
MODEL="$("${ADB_CMD[@]}" shell getprop ro.product.model 2>/dev/null | tr -d '\r\n' || echo TB-J716F)"
echo "  Connected: model='${MODEL}' state='${STATE}' active_slot='${SLOT}'"

ROOT_MODE="none"
if [ "$("${ADB_CMD[@]}" shell 'id -u' 2>/dev/null | tr -d '\r\n')" = "0" ]; then
    ROOT_MODE="adbd_root"
elif "${ADB_CMD[@]}" root >/dev/null 2>&1 && sleep 1 && \
     [ "$("${ADB_CMD[@]}" shell 'id -u' 2>/dev/null | tr -d '\r\n')" = "0" ]; then
    ROOT_MODE="adbd_root"
elif [ "$("${ADB_CMD[@]}" shell "su -c 'id -u'" 2>/dev/null | tr -d '\r\n')" = "0" ]; then
    ROOT_MODE="su"
fi
echo "  Privilege mode: ${ROOT_MODE}"

run_root_sh() {
    local cmd="$1"
    case "$ROOT_MODE" in
        adbd_root)
            "${ADB_CMD[@]}" exec-out "sh -c $(printf '%q' "$cmd")"
            ;;
        su)
            "${ADB_CMD[@]}" exec-out "su -c $(printf '%q' "$cmd")"
            ;;
        *)
            return 1
            ;;
    esac
}

if [ "$ROOT_MODE" != "none" ] && [ "$STATE" = "recovery" ]; then
    echo "  Recovery detected: mounting stock firmware, persist, dsp & vendor partitions read-only..."
    run_root_sh "
        mkdir -p /mnt/j716f_modem /mnt/j716f_bt /mnt/j716f_dsp /mnt/j716f_persist /mnt/j716f_vendor
        for pair in \
            'modem${SLOT}:/mnt/j716f_modem' \
            'bluetooth${SLOT}:/mnt/j716f_bt' \
            'dsp${SLOT}:/mnt/j716f_dsp' \
            'persist:/mnt/j716f_persist' \
            'vendor${SLOT}:/mnt/j716f_vendor'; do
            part=\${pair%%:*}
            mp=\${pair#*:}
            blk=''
            for d in /dev/block/by-name /dev/block/bootdevice/by-name /dev/block/mapper; do
                if [ -e \"\$d/\$part\" ]; then blk=\"\$d/\$part\"; break; fi
            done
            if [ -n \"\$blk\" ]; then
                mount -o ro \"\$blk\" \"\$mp\" 2>/dev/null || true
            fi
        done
        mount -o ro /vendor 2>/dev/null || true
    " >/dev/null || true
fi

echo "== [1/4] Backing up per-unit factory calibration & boot partitions =="
if [ "$ROOT_MODE" != "none" ]; then
    CRITICAL_PARTS=(
        "persist" "modemst1" "modemst2" "fsg" "fsc" "cdt" "devinfo" "limits" "secdata"
        "dtbo${SLOT}" "boot${SLOT}" "vbmeta${SLOT}" "vbmeta_system${SLOT}" "abl${SLOT}"
    )
    for part in "${CRITICAL_PARTS[@]}"; do
        out_img="$OUT_DIR/backups/${part}.img"
        if [ -s "$out_img" ]; then
            echo "  [skip] ${part}.img already exists ($(wc -c <"$out_img") bytes)"
            continue
        fi
        exists="$(run_root_sh "for d in /dev/block/by-name /dev/block/bootdevice/by-name; do [ -e \"\$d/$part\" ] && echo \"\$d/$part\" && break; done" | tr -d '\r\n')"
        if [ -z "$exists" ]; then
            echo "  [warn] Partition $part not found on device; skipping"
            continue
        fi
        echo "  [dump] $part ($exists) -> backups/${part}.img"
        run_root_sh "dd if='$exists' bs=1048576 2>/dev/null" > "$out_img" || rm -f "$out_img"
        if [ ! -s "$out_img" ]; then
            rm -f "$out_img"
            echo "  [warn] Empty read on $part"
        fi
    done

    (
        cd "$OUT_DIR/backups"
        if compgen -G "*.img" >/dev/null 2>&1; then
            sha256sum *.img > SHA256SUMS.txt
            echo "  Generated backups/SHA256SUMS.txt"
        fi
    )

    cat > "$OUT_DIR/backups/restore-critical-partitions.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
cd "\$(dirname "\$0")"
sha256sum -c SHA256SUMS.txt
echo "Checksums verified. To restore stock boot/dtbo/vbmeta in fastboot:"
echo "  fastboot flash dtbo${SLOT} dtbo${SLOT}.img"
echo "  fastboot flash boot${SLOT} boot${SLOT}.img"
echo "  fastboot flash vbmeta${SLOT} vbmeta${SLOT}.img"
EOF
    chmod +x "$OUT_DIR/backups/restore-critical-partitions.sh"
else
    echo "  [WARN] Device is unprivileged (no root / TWRP). Skipping raw block dd backups."
fi

echo "== [2/4] Pulling all firmware, calibration, DSP, QSEE & camera blobs =="
if [ "$ROOT_MODE" != "none" ]; then
    run_root_sh '
        PATHS=""
        for p in \
            /vendor/firmware /vendor/etc/firmware /vendor/firmware_mnt/image /firmware/image \
            /mnt/j716f_modem/image /vendor/bt_firmware/image /bt_firmware/image /mnt/j716f_bt/image \
            /vendor/dsp /dsp /mnt/j716f_dsp /vendor/etc/sensors /vendor/etc/acdbdata /vendor/etc/wifi \
            /vendor/etc/vintf/manifest.xml /mnt/vendor/persist/wlan_mac.bin /mnt/vendor/persist/bluetooth \
            /mnt/vendor/persist/audio /mnt/vendor/persist/sensors /mnt/vendor/persist/data \
            /mnt/j716f_persist/wlan_mac.bin /mnt/j716f_persist/bluetooth /mnt/j716f_persist/audio \
            /mnt/j716f_persist/sensors /mnt/j716f_vendor/firmware /mnt/j716f_vendor/etc/sensors \
            /mnt/j716f_vendor/dsp /mnt/j716f_vendor/lib64/camera \
            /vendor/lib64/libgf_hal.so /vendor/lib64/libgf_ca.so /vendor/lib64/libQSEEComAPI.so /vendor/lib64/libwvhidl.so; do
            [ -e "$p" ] && PATHS="$PATHS $p"
        done
        for cam in /vendor/lib64/camera/com.qti.sensormodule.*.bin \
                   /vendor/lib64/camera/com.qti.tuned.*.bin \
                   /vendor/lib64/hw/*goodix*.so; do
            [ -e "$cam" ] && PATHS="$PATHS $cam"
        done
        tar -chf - $PATHS 2>/dev/null
    ' | tar -xf - -C "$OUT_DIR/raw" 2>/dev/null || true
else
    for rel in vendor/firmware vendor/bt_firmware/image vendor/etc/sensors vendor/etc/wifi vendor/etc/acdbdata vendor/etc/vintf/manifest.xml vendor/dsp vendor/lib64/libgf_hal.so vendor/lib64/libgf_ca.so vendor/lib64/libQSEEComAPI.so vendor/lib64/libwvhidl.so; do
        mkdir -p "$OUT_DIR/raw/$(dirname "$rel")"
        "${ADB_CMD[@]}" pull "/$rel" "$OUT_DIR/raw/$rel" >/dev/null 2>&1 || true
    done
    mkdir -p "$OUT_DIR/raw/vendor/lib64/camera"
    for cam in $("${ADB_CMD[@]}" shell 'ls /vendor/lib64/camera/com.qti.sensormodule.*.bin /vendor/lib64/camera/com.qti.tuned.*.bin 2>/dev/null' | tr -d '\r'); do
        [ -n "$cam" ] && "${ADB_CMD[@]}" pull "$cam" "$OUT_DIR/raw/vendor/lib64/camera/" >/dev/null 2>&1 || true
    done
fi

echo "== [3/4] Running pure-Python firmware & calibration post-processor =="
python3 "$SCRIPT_DIR/postprocess-j716f-blobs.py" \
    --raw "$OUT_DIR/raw" \
    --backups "$OUT_DIR/backups" \
    --fallback-goodix "$SCRIPT_DIR/../firmware/goodix/j716f_cfg.bin" \
    --out "$OUT_DIR"

echo "== [4/4] Done! =="
