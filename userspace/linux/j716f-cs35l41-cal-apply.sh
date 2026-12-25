#!/usr/bin/env bash
set -euo pipefail
CAL_ENV="/var/lib/lenovo-j716f/persist/audio/cs35l41-cal.env"
CARD="${ALSA_CARD:-LENOVOJ716F}"
if [ -f "$CAL_ENV" ]; then
    source "$CAL_ENV"
    for pos in TL BL TR BR; do
        var="CS35L41_${pos}_CALI_R"
        val="${!var:-}"
        if [ -n "$val" ]; then
            amixer -c "$CARD" cset name="${pos} DSP1 Calibration R" "$val" >/dev/null 2>&1 || \
            amixer -c "$CARD" cset name="${pos} Calibration R" "$val" >/dev/null 2>&1 || true
        fi
    done
fi
for pos in TL BL TR BR; do
    amixer -c "$CARD" cset name="${pos} DSP1 Preload Switch" 1 >/dev/null 2>&1 || true
done
