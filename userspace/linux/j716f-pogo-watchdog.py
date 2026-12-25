#!/usr/bin/env python3
"""J716F Pogo Keyboard VBUS Boost + MCU Health Watchdog (TLMM 65, PM8150B 2, TLMM 25)."""
import glob, pathlib, time

I2C_DEV = "4-0061"
DRIVER_DIR = pathlib.Path("/sys/bus/i2c/drivers/i2c_hid_of")
POGO_RESET = pathlib.Path("/sys/class/power_supply/pm8150b-charger/device/pogo_reset")

def keyboard_hid_present():
    return bool(glob.glob(f"/sys/bus/i2c/devices/{I2C_DEV}/*17EF:610B*"))

def recover_pogo_mcu():
    if (DRIVER_DIR / I2C_DEV).exists():
        try: (DRIVER_DIR / "unbind").write_text(f"{I2C_DEV}\n")
        except Exception: pass
    if POGO_RESET.exists():
        try: POGO_RESET.write_text("1\n")
        except Exception: pass
    time.sleep(0.4)
    try: (DRIVER_DIR / "bind").write_text(f"{I2C_DEV}\n")
    except Exception: pass

def main():
    retries = 0
    while True:
        if pathlib.Path(f"/sys/bus/i2c/devices/{I2C_DEV}").exists():
            if not keyboard_hid_present() and retries < 3:
                recover_pogo_mcu(); retries += 1
            elif keyboard_hid_present():
                retries = 0
        time.sleep(10.0)

if __name__ == "__main__":
    main()
