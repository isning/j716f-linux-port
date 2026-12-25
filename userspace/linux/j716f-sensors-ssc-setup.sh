#!/usr/bin/env bash
set -euo pipefail
HEX_ROOT="/usr/share/qcom/sm8250/LENOVO/J716F"
ROOT_ARG=""
[ -d "$HEX_ROOT/dsp/sdsp" ] && ROOT_ARG="-R $HEX_ROOT/dsp/sdsp"
cat >/etc/systemd/system/hexagonrpcd-sdsp.service <<EOF
[Unit]
Description=Qualcomm FastRPC Daemon for SLPI Sensor Core (SDSP)
After=systemd-udevd.service
ConditionPathExists=/dev/fastrpc-sdsp

[Service]
Type=simple
ExecStart=/usr/bin/hexagonrpcd -f /dev/fastrpc-sdsp -d sdsp -s ${ROOT_ARG}
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
mkdir -p /etc/systemd/system/iio-sensor-proxy.service.d
cat >/etc/systemd/system/iio-sensor-proxy.service.d/10-j716f-ssc.conf <<'EOF'
[Unit]
After=hexagonrpcd-sdsp.service
Wants=hexagonrpcd-sdsp.service
EOF
systemctl daemon-reload
systemctl enable --now hexagonrpcd-sdsp.service iio-sensor-proxy.service || true
