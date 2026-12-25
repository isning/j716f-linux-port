#!/usr/bin/env bash
# Lenovo TB-J716F (Snapdragon 870) Wayland 4K@160Hz + Dual-DSI 90Hz Performance Tuner
set -euo pipefail

pin_irq_by_name() {
  local pat="$1" mask="$2"
  while IFS=: read -r irq rest; do
    irq="${irq// /}"
    [ -n "$irq" ] && [ -w "/proc/irq/$irq/smp_affinity" ] && echo "$mask" > "/proc/irq/$irq/smp_affinity" 2>/dev/null || true
  done < <(grep -E "$pat" /proc/interrupts 2>/dev/null || true)
}

# Pin GPU -> CPU4 (0x10), MDSS/DPU/DP -> CPU5 (0x20), xHCI USB/Dock -> CPU6 (0x40) (Cortex-A77 big cores)
pin_irq_by_name "gpu-irq" "10"
pin_irq_by_name "mdss" "20"
pin_irq_by_name "xhci-hcd" "40"

# Delegate +cpu across cgroup v2 hierarchy and apply uclamp latency floor for interactive Wayland slices
if [ -w /sys/fs/cgroup/cgroup.subtree_control ]; then
  echo "+cpu" > /sys/fs/cgroup/cgroup.subtree_control 2>/dev/null || true
fi
for udir in /sys/fs/cgroup/user.slice /sys/fs/cgroup/user.slice/user-*.slice /sys/fs/cgroup/user.slice/user-*.slice/user@*.service; do
  [ -w "$udir/cgroup.subtree_control" ] && echo "+cpu" > "$udir/cgroup.subtree_control" 2>/dev/null || true
done
for fg in /sys/fs/cgroup/user.slice/user-*.slice/user@*.service/session.slice /sys/fs/cgroup/user.slice/user-*.slice/user@*.service/app.slice; do
  [ -w "$fg/cpu.uclamp.min" ] && echo "35.00" > "$fg/cpu.uclamp.min" 2>/dev/null || true
done
for bg in /sys/fs/cgroup/user.slice/user-*.slice/user@*.service/background.slice; do
  [ -w "$bg/cpu.uclamp.min" ] && echo "0.00" > "$bg/cpu.uclamp.min" 2>/dev/null || true
done

# Elevate KWin Wayland commit & libinput threads to SCHED_FIFO priority 2
for kp in $(pgrep -x kwin_wayland 2>/dev/null || true); do
  for tid_dir in "/proc/$kp/task"/*; do
    [ -r "$tid_dir/comm" ] || continue
    comm="$(cat "$tid_dir/comm" 2>/dev/null || true)"
    tid="$(basename "$tid_dir")"
    case "$comm" in
      kwin_wayland|DP-*|DSI-*|libinput*)
        chrt -f -p 2 "$tid" 2>/dev/null || true
        ;;
    esac
  done
done

# Sync Adreno 650 devfreq floor with external DisplayPort dock state
DP_CONN=0
for st in /sys/class/drm/card*-DP-*/status; do
  if [ -r "$st" ] && [ "$(cat "$st" 2>/dev/null || true)" = "connected" ]; then
    DP_CONN=1
    break
  fi
done
for gdir in /sys/class/devfreq/*gpu*; do
  [ -w "$gdir/min_freq" ] || continue
  if [ "$DP_CONN" -eq 1 ]; then
    echo 587000000 > "$gdir/min_freq" 2>/dev/null || true
  else
    echo 305000000 > "$gdir/min_freq" 2>/dev/null || true
  fi
done
