#!/bin/sh
LOG=/var/log/j716f-dp-hotplug.log
{
  echo "==================== $(date -Is) event=${1:-hotplug} ===================="
  for f in /sys/class/typec/port0/power_role /sys/class/typec/port0/data_role /sys/class/typec/port0/orientation /sys/class/typec/port0/vconn_source /sys/class/typec/port0-partner/number_of_alternate_modes /sys/class/typec/port0-partner/port0-partner.*/* /sys/class/typec/port0-partner/port0-partner.*/displayport/*; do
    [ -f "$f" ] && echo "  $f = $(tr '\n' ' ' < "$f" 2>/dev/null)"
  done
  for f in /sys/class/drm/card*-DP-*/status /sys/class/drm/card*-DP-*/enabled /sys/class/drm/card*-DP-*/modes; do
    [ -f "$f" ] && echo "  $f = $(tr '\n' ' ' < "$f" 2>/dev/null)"
  done
  dmesg | grep -iE "fsa4480|nb7vpq|qmp|msm_dp|dp_hpd|tcpm|altmode|event_q" | tail -n 25
  tail -n 35 /sys/kernel/debug/usb/tcpm-* 2>/dev/null || true
} >> "$LOG" 2>&1
