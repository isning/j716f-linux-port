// SPDX-License-Identifier: Apache-2.0
#include <fstream>

namespace aidl::android::hardware::power::impl::j716f {

static void writeSysfs(const char* path, const char* value) {
    std::ofstream ofs(path);
    if (ofs.is_open()) ofs << value << "\n";
}

static int readSysfsInt(const char* path, int fallback) {
    std::ifstream ifs(path);
    int v = fallback;
    if (ifs.is_open()) ifs >> v;
    return v;
}

void applyPowerMode(bool sustained3dOrLaunch) {
    const int cpu7TempMc = readSysfsInt("/sys/class/thermal/thermal_zone10/temp", 45000);
    const int batTempDeciC = readSysfsInt("/sys/class/power_supply/bq27541-0/temp", 300);
    writeSysfs("/sys/class/devfreq/3d00000.gpu/max_freq", sustained3dOrLaunch ? "525000000" : "587000000");
    if (sustained3dOrLaunch && cpu7TempMc < 78000 && batTempDeciC < 380) {
        writeSysfs("/sys/devices/system/cpu/cpufreq/policy7/scaling_max_freq", "3187200");
        writeSysfs("/sys/class/power_supply/smb1390-charger/online", "0");
        writeSysfs("/sys/class/power_supply/pm8150b-charger/current_max", "1000000");
    } else if (cpu7TempMc >= 82000 || batTempDeciC >= 400) {
        writeSysfs("/sys/devices/system/cpu/cpufreq/policy7/scaling_max_freq", "2361600");
        writeSysfs("/sys/class/power_supply/smb1390-charger/online", "0");
        writeSysfs("/sys/class/power_supply/pm8150b-charger/current_max", "500000");
    } else {
        writeSysfs("/sys/devices/system/cpu/cpufreq/policy7/scaling_max_freq", "2841600");
        writeSysfs("/sys/class/power_supply/pm8150b-charger/current_max", "3000000");
    }
}

} // namespace aidl::android::hardware::power::impl::j716f
