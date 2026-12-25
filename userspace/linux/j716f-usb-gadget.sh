#!/bin/sh
set -eu
for m in phy_qcom_qmp_combo phy_qcom_snps_femto_v2 dwc3 dwc3_qcom libcomposite usb_f_ncm usb_f_acm; do
  modprobe "$m" 2>/dev/null || true
done
mountpoint -q /sys/kernel/config || mount -t configfs none /sys/kernel/config
G=/sys/kernel/config/usb_gadget/j716f
if [ ! -d "$G" ]; then
  mkdir -p "$G/strings/0x409" "$G/configs/c.1/strings/0x409"
  echo 0x17ef > "$G/idVendor"
  echo 0x716f > "$G/idProduct"
  echo "J716F-LINUX-618" > "$G/strings/0x409/serialnumber"
  echo "Lenovo" > "$G/strings/0x409/manufacturer"
  echo "TB-J716F Linux 6.18 LTS" > "$G/strings/0x409/product"
  echo "NCM+ACM" > "$G/configs/c.1/strings/0x409/configuration"
  echo 500 > "$G/configs/c.1/MaxPower"
  mkdir -p "$G/functions/ncm.usb0" "$G/functions/acm.gs0"
  ln -sf "$G/functions/ncm.usb0" "$G/configs/c.1/"
  ln -sf "$G/functions/acm.gs0" "$G/configs/c.1/"
fi
UDC=""
for _ in 1 2 3 4 5 6 7 8 9 10; do
  UDC=$(ls /sys/class/udc 2>/dev/null | head -n 1 || true)
  [ -n "$UDC" ] && break
  sleep 0.2
done
if [ -n "$UDC" ]; then
  CUR=$(cat "$G/UDC" 2>/dev/null | tr -d '\n' || true)
  if [ "$CUR" != "$UDC" ]; then
    echo "" > "$G/UDC" 2>/dev/null || true
    echo "$UDC" > "$G/UDC" 2>/dev/null || true
  fi
fi
if ip link show usb0 >/dev/null 2>&1; then
  ip addr replace 172.16.42.1/24 dev usb0 2>/dev/null || true
  ip link set usb0 up 2>/dev/null || true
fi
