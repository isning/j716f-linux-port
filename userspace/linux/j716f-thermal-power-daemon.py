#!/usr/bin/env python3
"""J716F Coupled 3D Thermal + Software JEITA + Snapdragon 870 3.2 GHz & Adreno 650 670 MHz Governor."""
from collections import deque
import glob, pathlib, time

TIERS = [
    ("T0_BOOST", 3187200, 2419200, 670000000, 1500000),
    ("T1_WARM",  2841600, 2419200, 587000000, 1000000),
    ("T2_HOT",   2361600, 2246400, 525000000,  500000),
    ("T3_GUARD", 2054400, 1958400, 441600000,  300000),
]
IDLE_TIER = ("IDLE_BALANCED", 3187200, 2419200, 670000000, 3000000)

def read_int(path, default=0):
    try: return int(pathlib.Path(path).read_text().strip())
    except Exception: return default

def read_text(path, default=""):
    try: return pathlib.Path(path).read_text().strip()
    except Exception: return default

def write_str(path, val):
    try:
        p = pathlib.Path(path)
        if p.exists(): p.write_text(f"{val}\n")
    except Exception: pass

def find_gpu_devfreq():
    m = glob.glob("/sys/class/devfreq/*gpu*")
    return m[0] if m else "/sys/class/devfreq/3d00000.gpu"

def find_tcpm_dir():
    m = glob.glob("/sys/class/power_supply/tcpm-source-psy*")
    return m[0] if m else ""

def dp_external_connected():
    for st in glob.glob("/sys/class/drm/card*-DP-*/status"):
        if read_text(st, "") == "connected":
            return True
    return False

def source_current_cap(chg_dir, tcpm_dir):
    if tcpm_dir and read_int(f"{tcpm_dir}/online", 0) == 1:
        cmax = read_int(f"{tcpm_dir}/current_max", 0)
        if cmax > 0:
            return min(max(cmax, 500000), 3000000)
    utype = read_text(f"{chg_dir}/usb_type", "")
    if "[DCP]" in utype or "[CDP]" in utype:
        return 3000000
    return 500000

def find_thermal_zone(keywords):
    for tz in sorted(glob.glob("/sys/class/thermal/thermal_zone*")):
        if any(k in pathlib.Path(tz, "type").read_text().strip().lower() for k in keywords):
            return f"{tz}/temp"
    return None

def high_3d_load(gpu_dir):
    if read_int(f"{gpu_dir}/gpu_busy_percentage", -1) >= 45: return True
    for proc in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            parts = [x for x in pathlib.Path(proc).read_bytes().decode("utf-8", errors="ignore").split("\x00") if x]
            if not parts: continue
            exe = pathlib.Path(parts[0]).name
            if exe == "gamescope" or any(a.startswith("SteamLaunch=") for a in parts): return True
        except Exception: continue
    return False

def main():
    gpu_dir = find_gpu_devfreq()
    tcpm_dir = find_tcpm_dir()
    cpu7_tz = find_thermal_zone(["cpu-1-3", "cpu7", "cpuss-1"]) or "/sys/class/thermal/thermal_zone10/temp"
    gpu_tz = find_thermal_zone(["gpuss", "gpu"]) or "/sys/class/thermal/thermal_zone15/temp"
    bat_dir, chg_dir, cp_dir = "/sys/class/power_supply/bq27541-0", "/sys/class/power_supply/pm8150b-charger", "/sys/class/power_supply/smb1390-charger"
    write_str(f"{gpu_dir}/polling_interval", 16)
    write_str(f"{gpu_dir}/max_freq", 670000000)
    cpu_hist, gpu_hist = deque(maxlen=5), deque(maxlen=5)
    tier_idx, cool_since = 0, time.monotonic()
    last_icl, last_chg_en, last_cp_en = None, None, None
    last_c7, last_c4, last_ghz, last_gmin = None, None, None, None
    dock_retriggered, loop_cnt = False, 0

    while True:
        cpu_c = read_int(cpu7_tz, 45000) / 1000.0
        gpu_c = read_int(gpu_tz, 40000) / 1000.0
        bat_c = read_int(f"{bat_dir}/temp", 300) / 10.0
        vbat_uv = read_int(f"{bat_dir}/voltage_now", 3900000)
        soc = read_int(f"{bat_dir}/capacity", 50)
        usb_on = read_int(f"{chg_dir}/online", 0)
        cpu_hist.append(cpu_c); gpu_hist.append(gpu_c)
        avg_cpu, avg_gpu = sum(cpu_hist) / len(cpu_hist), sum(gpu_hist) / len(gpu_hist)

        loop_cnt += 1
        if not dock_retriggered and loop_cnt == 20:
            dock_retriggered = True
            udc_idle = all(read_text(u, '') in ('', 'not attached') for u in glob.glob('/sys/class/udc/*/state'))
            pwr_op = read_text('/sys/class/typec/port0/power_operation_mode', '')
            drole = read_text('/sys/class/typec/port0/data_role', '')
            if usb_on and not dp_external_connected() and pwr_op != 'usb_power_delivery' and udc_idle and '[device]' in drole:
                write_str('/sys/class/typec/port0/port_type', 'source')
                time.sleep(1.5)
                write_str('/sys/class/typec/port0/port_type', 'dual')

        if not usb_on:
            last_icl, last_chg_en, last_cp_en = None, None, None

        chg_en = last_chg_en
        if bat_c >= 45.0 or vbat_uv >= 4440000 or bat_c <= 2.0:
            chg_en = 0
        elif bat_c <= 42.0 and vbat_uv <= 4350000 and soc < 100:
            chg_en = 1

        if high_3d_load(gpu_dir):
            cp_en = 0
            target = 3 if (avg_cpu >= 86.0 or avg_gpu >= 72.0 or bat_c >= 40.0) else (max(tier_idx, 2) if (avg_cpu >= 82.0 or avg_gpu >= 68.0 or bat_c >= 38.0) else (max(tier_idx, 1) if (avg_cpu >= 78.0 or avg_gpu >= 64.0) else 0))
            now = time.monotonic()
            if target > tier_idx: tier_idx, cool_since = target, now
            elif tier_idx > 0:
                hyst_ok = ((tier_idx == 3 and avg_cpu <= 80.0 and avg_gpu <= 66.0 and bat_c <= 36.0) or
                           (tier_idx == 2 and avg_cpu <= 76.0 and avg_gpu <= 62.0 and bat_c <= 35.0) or
                           (tier_idx == 1 and avg_cpu <= 72.0 and avg_gpu <= 58.0 and bat_c <= 34.0))
                if hyst_ok and (now - cool_since) >= 30.0: tier_idx -= 1; cool_since = now
                elif not hyst_ok: cool_since = now
            _, c7, c4, ghz, thermal_icl = TIERS[tier_idx]
        else:
            tier_idx = 0
            _, c7, c4, ghz, thermal_icl = IDLE_TIER
            if bat_c >= 40.0:
                thermal_icl = 1500000
                cp_en = 0
            elif usb_on and read_int(f"{chg_dir}/voltage_now", 0) >= 8000000 and bat_c < 37.0 and soc < 82 and vbat_uv < 4300000:
                cp_en = 1
            else:
                cp_en = 0

        gmin = 587000000 if dp_external_connected() else 305000000
        if gmin > ghz:
            gmin = ghz

        if c7 != last_c7:
            write_str("/sys/devices/system/cpu/cpufreq/policy7/scaling_max_freq", c7); last_c7 = c7
        if c4 != last_c4:
            write_str("/sys/devices/system/cpu/cpufreq/policy4/scaling_max_freq", c4); last_c4 = c4
        if ghz != last_ghz:
            write_str(f"{gpu_dir}/max_freq", ghz); last_ghz = ghz
        if gmin != last_gmin:
            write_str(f"{gpu_dir}/min_freq", gmin); last_gmin = gmin

        if usb_on:
            icl = min(thermal_icl, source_current_cap(chg_dir, tcpm_dir))
            if chg_en is not None and chg_en != last_chg_en:
                write_str(f"{chg_dir}/online", chg_en); last_chg_en = chg_en
            if cp_en != last_cp_en:
                write_str(f"{cp_dir}/online", cp_en if chg_en != 0 else 0); last_cp_en = cp_en
            if icl != last_icl:
                write_str(f"{chg_dir}/current_max", icl); last_icl = icl

        time.sleep(1.0)

if __name__ == "__main__":
    main()
