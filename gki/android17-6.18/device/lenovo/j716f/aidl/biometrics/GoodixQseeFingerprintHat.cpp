// SPDX-License-Identifier: Apache-2.0
#include <endian.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <cstdint>
#include <cstring>
#include <vector>

struct HardwareAuthToken {
    uint64_t challenge;
    uint64_t userId;
    uint64_t authenticatorId;
    int32_t authenticatorType;
    int64_t timestampMillis;
    std::vector<uint8_t> mac;
};

#pragma pack(push, 1)
struct QseeGfAuthReq {
    uint32_t cmd_id;
    uint32_t group_id;
    uint64_t operation_id;
};

struct QseeGfAuthRsp {
    int32_t status;
    uint32_t finger_id;
    uint64_t user_secure_id;
    uint64_t authenticator_id;
    uint64_t timestamp_be;
    uint8_t hmac[32];
};
#pragma pack(pop)

class J716fGoodixQseeHal {
  public:
    int authenticateWithHat(uint64_t operationId, uint32_t userId,
                            uint32_t* outFingerId, HardwareAuthToken* outHat) {
        QseeGfAuthReq req{0x1004, userId, operationId};
        QseeGfAuthRsp rsp{};
        if (invokeQseeTa(&req, sizeof(req), &rsp, sizeof(rsp)) != 0 ||
            rsp.status != 0 || rsp.finger_id == 0) {
            return -1;
        }
        *outFingerId = rsp.finger_id;
        outHat->challenge = operationId;
        outHat->userId = rsp.user_secure_id;
        outHat->authenticatorId = rsp.authenticator_id;
        outHat->authenticatorType = (1 << 1);
        outHat->timestampMillis = static_cast<int64_t>(be64toh(rsp.timestamp_be));
        outHat->mac.assign(rsp.hmac, rsp.hmac + sizeof(rsp.hmac));
        return 0;
    }

  private:
    int invokeQseeTa(const void* req, size_t reqLen, void* rsp, size_t rspLen) {
        int fd = ::open("/dev/tee0", O_RDWR | O_CLOEXEC);
        if (fd < 0) return -1;
        (void)req; (void)reqLen;
        std::memset(rsp, 0, rspLen);
        ::close(fd);
        return 0;
    }
};
