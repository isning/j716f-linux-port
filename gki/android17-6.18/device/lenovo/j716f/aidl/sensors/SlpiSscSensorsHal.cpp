// SPDX-License-Identifier: Apache-2.0
#include <cstdint>

enum class J716fSensorHandle : int32_t {
    ACCEL_ICM4X6XX = 1, GYRO_ICM4X6XX = 2, MAG_AK0991X = 3,
    LIGHT_LTR308 = 4, PROX_TOF_TMF8801 = 5,
};

struct SscSensorDescriptor {
    J716fSensorHandle handle;
    const char* sscDataType;
    const char* name;
    const char* vendor;
    float maxRange;
    float resolution;
    int32_t minDelayUs;
};

static const SscSensorDescriptor kJ716fSscSensors[] = {
    {J716fSensorHandle::ACCEL_ICM4X6XX, "accel", "ICM4x6xx Accelerometer", "TDK-InvenSense", 78.4532f, 0.0023942f, 2500},
    {J716fSensorHandle::GYRO_ICM4X6XX, "gyro", "ICM4x6xx Gyroscope", "TDK-InvenSense", 34.9066f, 0.0010652f, 2500},
    {J716fSensorHandle::MAG_AK0991X, "mag", "AK0991x Magnetometer", "AKM", 4912.0f, 0.15f, 10000},
    {J716fSensorHandle::LIGHT_LTR308, "ambient_light", "LTR308 Ambient Light", "Lite-On", 65535.0f, 0.25f, 100000},
    {J716fSensorHandle::PROX_TOF_TMF8801, "proximity", "TMF8801 dToF Proximity", "ams-OSRAM", 250.0f, 0.1f, 33333},
};

inline void mapSlpiImuToDisplayFrame(float sx, float sy, float sz, float* dx, float* dy, float* dz) {
    *dx = sy; *dy = -sx; *dz = sz;
}
