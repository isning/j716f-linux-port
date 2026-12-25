#!/usr/bin/env python3
"""
Lenovo TB-J716F Dual-RM69380 Anti-Black-Crush, Anti-Mura & Sub-Floor OLED Daemon
================================================================================
Embeds Lenovo's exact factory QDCM Mode 13 (sRGB_standard) 3x1024 10-bit DSPP PGC
LUT extracted directly from this TB-J716F's /vendor/etc/qdcm_calib_data_rm69380...xml
(entry[0]=0 -> entry[1]=(R=41, G=37, B=36) in 10-bit, D65 whitepoint 1023:967:931),
combined with Band-2 (DBV=40, ~10.2 nits) anti-Mura sub-floor dimming down to 0.35 nits.
"""
import argparse, base64, ctypes, fcntl, glob, os, signal, struct, sys, time, zlib

DRM_IOCTL_BASE = ord('d')
DPU_GAMMA_LUT_SIZE = 1024
FACTORY_QDCM_MODE13_ZLIB_B64 = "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"

def _unpack_factory_qdcm():
    vals = struct.unpack("<3072H", zlib.decompress(base64.b64decode(FACTORY_QDCM_MODE13_ZLIB_B64)))
    return vals[:1024], vals[1024:2048], vals[2048:3072]

FACTORY_R10, FACTORY_G10, FACTORY_B10 = _unpack_factory_qdcm()

def _IO(nr: int) -> int:
    return (DRM_IOCTL_BASE << 8) | nr

def _IOWR(nr: int, size: int) -> int:
    return (3 << 30) | (size << 16) | (DRM_IOCTL_BASE << 8) | nr

DRM_IOCTL_SET_MASTER = _IO(0x1E)
DRM_IOCTL_DROP_MASTER = _IO(0x1F)

class DrmModeCardRes(ctypes.Structure):
    _fields_ = [
        ("fb_id_ptr", ctypes.c_uint64), ("crtc_id_ptr", ctypes.c_uint64),
        ("connector_id_ptr", ctypes.c_uint64), ("encoder_id_ptr", ctypes.c_uint64),
        ("count_fbs", ctypes.c_uint32), ("count_crtcs", ctypes.c_uint32),
        ("count_connectors", ctypes.c_uint32), ("count_encoders", ctypes.c_uint32),
        ("min_width", ctypes.c_uint32), ("max_width", ctypes.c_uint32),
        ("min_height", ctypes.c_uint32), ("max_height", ctypes.c_uint32),
    ]

class DrmModeObjGetProperties(ctypes.Structure):
    _fields_ = [
        ("props_ptr", ctypes.c_uint64), ("prop_values_ptr", ctypes.c_uint64),
        ("count_props", ctypes.c_uint32), ("obj_id", ctypes.c_uint32), ("obj_type", ctypes.c_uint32),
    ]

class DrmModeGetProperty(ctypes.Structure):
    _fields_ = [
        ("values_ptr", ctypes.c_uint64), ("enum_blob_ptr", ctypes.c_uint64),
        ("prop_id", ctypes.c_uint32), ("flags", ctypes.c_uint32),
        ("name", ctypes.c_char * 32), ("count_values", ctypes.c_uint32), ("count_enum_blobs", ctypes.c_uint32),
    ]

class DrmModeCreateBlob(ctypes.Structure):
    _fields_ = [("data", ctypes.c_uint64), ("length", ctypes.c_uint32), ("blob_id", ctypes.c_uint32)]

class DrmModeDestroyBlob(ctypes.Structure):
    _fields_ = [("blob_id", ctypes.c_uint32)]

class DrmModeObjSetProperty(ctypes.Structure):
    _fields_ = [
        ("value", ctypes.c_uint64), ("prop_id", ctypes.c_uint32),
        ("obj_id", ctypes.c_uint32), ("obj_type", ctypes.c_uint32),
    ]

class DrmColorCtm(ctypes.Structure):
    _fields_ = [("matrix", ctypes.c_uint64 * 9)]

class DrmColorLut(ctypes.Structure):
    _fields_ = [
        ("red", ctypes.c_uint16), ("green", ctypes.c_uint16),
        ("blue", ctypes.c_uint16), ("reserved", ctypes.c_uint16),
    ]

DrmGammaLutArray = DrmColorLut * DPU_GAMMA_LUT_SIZE
DRM_MODE_OBJECT_CRTC = 0xCCCCCCCC
DRM_IOCTL_MODE_GETRESOURCES = _IOWR(0xA0, ctypes.sizeof(DrmModeCardRes))
DRM_IOCTL_MODE_GETPROPERTY = _IOWR(0xAA, ctypes.sizeof(DrmModeGetProperty))
DRM_IOCTL_MODE_OBJ_GETPROPERTIES = _IOWR(0xB9, ctypes.sizeof(DrmModeObjGetProperties))
DRM_IOCTL_MODE_OBJ_SETPROPERTY = _IOWR(0xBA, ctypes.sizeof(DrmModeObjSetProperty))
DRM_IOCTL_MODE_CREATEPROPBLOB = _IOWR(0xBD, ctypes.sizeof(DrmModeCreateBlob))
DRM_IOCTL_MODE_DESTROYPROPBLOB = _IOWR(0xBE, ctypes.sizeof(DrmModeDestroyBlob))

def float_to_s31_32(val: float) -> int:
    sign = (1 << 63) if val < 0.0 else 0
    mag = int(round(min(max(abs(val), 0.0), 4.0) * (1 << 32)))
    return sign | mag

def build_diagonal_ctm(gain_r: float, gain_g: float, gain_b: float) -> DrmColorCtm:
    ctm = DrmColorCtm()
    for idx in range(9):
        ctm.matrix[idx] = 0
    ctm.matrix[0] = float_to_s31_32(gain_r)
    ctm.matrix[4] = float_to_s31_32(gain_g)
    ctm.matrix[8] = float_to_s31_32(gain_b)
    return ctm

def dbv_to_nits(dbv: int) -> float:
    if dbv <= 0:
        return 0.0
    if dbv <= 2047:
        return 2.0 + 428.0 * (dbv - 1.0) / 2046.0
    return 430.0 + 170.0 * (min(dbv, 4095) - 2047.0) / 2048.0

def estimate_rm69380_toe_lift_8bit(hw_dbv: int, lift_scale: float = 1.0) -> float:
    nits = dbv_to_nits(hw_dbv)
    if nits <= 0.0:
        return 0.0
    if nits <= 10.0:
        base = 15.0 - 5.5 * min(max((nits - 2.0) / 8.0, 0.0), 1.0)
    elif nits <= 100.0:
        base = 9.5 - 6.0 * (min(max((nits - 10.0) / 90.0, 0.0), 1.0) ** 0.65)
    else:
        base = 3.5 - 1.7 * min((nits - 100.0) / 330.0, 1.0)
    return min(max(base * lift_scale, 0.0), 26.0)

def eval_hermite_anti_crush_curve(x: float, toe_norm: float, knee_norm: float = 0.25,
                                  ceiling_norm: float = 1.0, init_slope: float = 0.65) -> float:
    if x <= 0.0:
        return 0.0
    x = min(x, 1.0)
    knee = min(max(knee_norm, 0.12), 0.50)
    ceil_v = min(max(ceiling_norm, 0.08), 1.0)
    knee_y = knee * ceil_v
    toe_eff = min(max(toe_norm, 0.0), knee_y * 0.72)
    if x >= knee:
        return ceil_v if knee >= 1.0 else knee_y + (ceil_v - knee_y) * ((x - knee) / (1.0 - knee))
    u = x / knee
    end_slope = ceil_v * knee
    delta = knee_y - toe_eff
    m1 = min(end_slope, 2.6 * delta) if delta > 0 else 0.0
    m0 = min(init_slope * end_slope, 2.2 * delta) if delta > 0 else 0.0
    u2, u3 = u * u, u * u * u
    y = (2.0 * u3 - 3.0 * u2 + 1.0) * toe_eff + (u3 - 2.0 * u2 + u) * m0 + (-2.0 * u3 + 3.0 * u2) * knee_y + (u3 - u2) * m1
    return min(max(y, toe_eff), ceil_v)

def build_anti_crush_gamma_lut(hw_dbv: int, lum_gain: float = 1.0, lift_scale: float = 1.0,
                               knee_8bit: int = 64, night_warmth: float = 0.0,
                               curve_mode: str = "qdcm-factory", keep_d65_wp: bool = True) -> DrmGammaLutArray:
    lut = DrmGammaLutArray()
    ceiling_norm = (min(max(lum_gain, 0.02), 1.0)) ** (1.0 / 2.2)
    blue_scale = 1.0 - night_warmth * (1.0 - min(lum_gain, 1.0))
    lut[0].red = lut[0].green = lut[0].blue = lut[0].reserved = 0
    prev_r = prev_g = prev_b = 0

    if curve_mode == "qdcm-factory":
        extra_toe = max(0.0, (estimate_rm69380_toe_lift_8bit(hw_dbv, lift_scale) - 9.5) / 255.0)
        wp_g = 1.0 if keep_d65_wp else (1023.0 / max(FACTORY_G10[1023], 1))
        wp_b = 1.0 if keep_d65_wp else (1023.0 / max(FACTORY_B10[1023], 1))
        blend = min(max(lift_scale, 0.0), 1.5)
        for idx in range(1, DPU_GAMMA_LUT_SIZE):
            x = idx / 1023.0
            fr = min(FACTORY_R10[idx] / 1023.0, 1.0)
            fg = min((FACTORY_G10[idx] / 1023.0) * wp_g, 1.0)
            fb = min((FACTORY_B10[idx] / 1023.0) * wp_b, 1.0)
            if blend <= 1.0:
                yr, yg, yb = x + blend * (fr - x), x + blend * (fg - x), x + blend * (fb - x)
            else:
                yr = fr + (blend - 1.0) * max(fr - x, 0.0)
                yg = fg + (blend - 1.0) * max(fg - x, 0.0)
                yb = fb + (blend - 1.0) * max(fb - x, 0.0)
            if extra_toe > 0.0 and x < 0.25:
                w = (1.0 - x / 0.25) ** 2
                yr, yg, yb = yr + extra_toe * w, yg + extra_toe * 0.91 * w, yb + extra_toe * 0.88 * w
            vr = min(max(int(round(min(yr, 1.0) * ceiling_norm * 65535.0)), prev_r), 65535)
            vg = min(max(int(round(min(yg, 1.0) * ceiling_norm * 65535.0)), prev_g), 65535)
            vb = min(max(int(round(min(yb, 1.0) * ceiling_norm * blue_scale * 65535.0)), prev_b), 65535)
            lut[idx].red, lut[idx].green, lut[idx].blue, lut[idx].reserved = vr, vg, vb, 0
            prev_r, prev_g, prev_b = vr, vg, vb
        return lut

    toe_norm = estimate_rm69380_toe_lift_8bit(hw_dbv, lift_scale) / 255.0
    knee_norm = min(max(knee_8bit / 255.0, 0.12), 0.50)
    for idx in range(1, DPU_GAMMA_LUT_SIZE):
        x = idx / float(DPU_GAMMA_LUT_SIZE - 1)
        y = eval_hermite_anti_crush_curve(x, toe_norm=toe_norm, knee_norm=knee_norm, ceiling_norm=ceiling_norm)
        vr = min(max(int(round(y * 65535.0)), prev_r), 65535)
        vb = min(max(int(round(y * blue_scale * 65535.0)), prev_b), 65535)
        lut[idx].red, lut[idx].green, lut[idx].blue, lut[idx].reserved = vr, vr, vb, 0
        prev_r, prev_g, prev_b = vr, vr, vb
    return lut

def compute_hybrid_state(level: int, floor_dbv: int = 40, min_target_nits: float = 0.35, gamma_exp: float = 2.25):
    if level <= 0:
        return 0, 1.0
    norm = min(max(level / 2047.0, 0.0), 1.0)
    target_nits = min_target_nits + (430.0 - min_target_nits) * (norm ** gamma_exp)
    floor_nits = dbv_to_nits(floor_dbv)
    if target_nits >= floor_nits:
        hw_dbv = int(round(1.0 + (target_nits - 2.0) * 2046.0 / 428.0))
        return min(max(hw_dbv, floor_dbv), 2047), 1.0
    return floor_dbv, max(min(target_nits / floor_nits, 1.0), 0.02)

class DpuColorController:
    def __init__(self):
        self.fd = -1
        self.gamma_targets, self.ctm_targets = [], []
        self.active_gamma_blob = self.active_ctm_blob = 0
        self._discover()

    def _discover(self):
        for card in sorted(glob.glob("/dev/dri/card*")):
            try:
                fd = os.open(card, os.O_RDWR | os.O_CLOEXEC)
            except OSError:
                continue
            res = DrmModeCardRes()
            try:
                fcntl.ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, res)
                if res.count_crtcs == 0:
                    os.close(fd)
                    continue
                crtcs = (ctypes.c_uint32 * res.count_crtcs)()
                fbs = (ctypes.c_uint32 * max(res.count_fbs, 1))()
                conns = (ctypes.c_uint32 * max(res.count_connectors, 1))()
                encs = (ctypes.c_uint32 * max(res.count_encoders, 1))()
                res.crtc_id_ptr = ctypes.addressof(crtcs)
                res.fb_id_ptr = ctypes.addressof(fbs) if res.count_fbs else 0
                res.connector_id_ptr = ctypes.addressof(conns) if res.count_connectors else 0
                res.encoder_id_ptr = ctypes.addressof(encs) if res.count_encoders else 0
                fcntl.ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, res)
                g_found, c_found = [], []
                for crtc_id in crtcs:
                    gp = DrmModeObjGetProperties(obj_id=crtc_id, obj_type=DRM_MODE_OBJECT_CRTC)
                    fcntl.ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, gp)
                    if gp.count_props == 0:
                        continue
                    pids = (ctypes.c_uint32 * gp.count_props)()
                    pvals = (ctypes.c_uint64 * gp.count_props)()
                    gp.props_ptr, gp.prop_values_ptr = ctypes.addressof(pids), ctypes.addressof(pvals)
                    fcntl.ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, gp)
                    for pid in pids:
                        meta = DrmModeGetProperty(prop_id=pid)
                        fcntl.ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, meta)
                        if meta.name == b"GAMMA_LUT":
                            g_found.append((int(crtc_id), int(pid)))
                        elif meta.name == b"CTM":
                            c_found.append((int(crtc_id), int(pid)))
                if g_found or c_found:
                    self.fd, self.gamma_targets, self.ctm_targets = fd, g_found, c_found
                    return
            except OSError:
                pass
            os.close(fd)

    def _set_blob_targets(self, targets, payload, prev_blob: int) -> int:
        if self.fd < 0 or not targets:
            return prev_blob
        cb = DrmModeCreateBlob(data=ctypes.addressof(payload), length=ctypes.sizeof(payload))
        try:
            fcntl.ioctl(self.fd, DRM_IOCTL_MODE_CREATEPROPBLOB, cb)
        except OSError:
            return prev_blob
        ok = False
        acquired_master = False
        try:
            fcntl.ioctl(self.fd, DRM_IOCTL_SET_MASTER, 0)
            acquired_master = True
        except OSError:
            pass
        try:
            for crtc_id, prop_id in targets:
                sp = DrmModeObjSetProperty(value=cb.blob_id, prop_id=prop_id, obj_type=DRM_MODE_OBJECT_CRTC, obj_id=crtc_id)
                try:
                    fcntl.ioctl(self.fd, DRM_IOCTL_MODE_OBJ_SETPROPERTY, sp)
                    ok = True
                except OSError:
                    pass
        finally:
            if acquired_master:
                try:
                    fcntl.ioctl(self.fd, DRM_IOCTL_DROP_MASTER, 0)
                except OSError:
                    pass
        if not ok:
            try:
                fcntl.ioctl(self.fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, DrmModeDestroyBlob(blob_id=cb.blob_id))
            except OSError:
                pass
            return prev_blob
        if prev_blob:
            try:
                fcntl.ioctl(self.fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, DrmModeDestroyBlob(blob_id=prev_blob))
            except OSError:
                pass
        return cb.blob_id

    def apply(self, hw_dbv: int, lum_gain: float, lift_scale: float = 1.0, knee_8bit: int = 64,
              night_warmth: float = 0.0, curve_mode: str = "qdcm-factory", keep_d65_wp: bool = True) -> bool:
        if self.fd < 0:
            return False
        if self.gamma_targets:
            lut = build_anti_crush_gamma_lut(hw_dbv, lum_gain, lift_scale, knee_8bit, night_warmth, curve_mode, keep_d65_wp)
            new_b = self._set_blob_targets(self.gamma_targets, lut, self.active_gamma_blob)
            self.active_gamma_blob = new_b
            return new_b != 0
        if self.ctm_targets:
            ctm = build_diagonal_ctm(lum_gain, lum_gain, lum_gain * (1.0 - night_warmth * (1.0 - lum_gain)))
            new_b = self._set_blob_targets(self.ctm_targets, ctm, self.active_ctm_blob)
            self.active_ctm_blob = new_b
            return new_b != 0
        return False

    def close(self):
        if self.fd >= 0:
            if self.gamma_targets:
                ident = build_anti_crush_gamma_lut(2047, 1.0, 0.0, curve_mode="hermite-auto")
                self.active_gamma_blob = self._set_blob_targets(self.gamma_targets, ident, self.active_gamma_blob)
            if self.ctm_targets and self.active_ctm_blob:
                self.active_ctm_blob = self._set_blob_targets(self.ctm_targets, build_diagonal_ctm(1.0, 1.0, 1.0), self.active_ctm_blob)
            os.close(self.fd)
            self.fd = -1

def find_rm69380_paths():
    bl_path = None
    for cand in sorted(glob.glob("/sys/class/backlight/*")):
        if os.path.exists(os.path.join(cand, "brightness")):
            bl_path = cand
            if "ae94000" in cand or "rm69380" in cand:
                break
    floor_sysfs = next(iter(sorted(glob.glob("/sys/bus/mipi-dsi/devices/*/anti_mura_floor_dbv"))), None)
    return bl_path, floor_sysfs

def write_sysfs(path, val: str):
    if path:
        try:
            with open(path, "w") as f:
                f.write(val + "\n")
        except OSError:
            pass

def main():
    ap = argparse.ArgumentParser(description="TB-J716F RM69380 Factory QDCM DSPP 1024-LUT Anti-Black-Crush & Anti-Mura Daemon")
    ap.add_argument("--curve-mode", choices=["qdcm-factory", "hermite-auto"], default="qdcm-factory")
    ap.add_argument("--raw-whitepoint", action="store_true")
    ap.add_argument("--floor-dbv", type=int, default=40)
    ap.add_argument("--min-nits", type=float, default=0.35)
    ap.add_argument("--lift-scale", type=float, default=1.0)
    ap.add_argument("--knee-rgb", type=int, default=64)
    ap.add_argument("--night-warmth", type=float, default=0.05)
    ap.add_argument("--poll-ms", type=int, default=40)
    args = ap.parse_args()

    bl_dir, floor_sysfs = find_rm69380_paths()
    if not bl_dir:
        sys.exit(1)
    ctrl = DpuColorController()
    write_sysfs(floor_sysfs, str(args.floor_dbv))
    running = True
    def _cleanup(_s, _f):
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, _cleanup)
    signal.signal(signal.SIGINT, _cleanup)

    last_key = (-1, -1.0)
    br_file = os.path.join(bl_dir, "brightness")
    try:
        while running:
            try:
                level = int(open(br_file).read().strip())
            except (OSError, ValueError):
                time.sleep(0.25)
                continue
            hw_dbv, lum_gain = compute_hybrid_state(level, args.floor_dbv, args.min_nits)
            if abs(hw_dbv - last_key[0]) >= 2 or abs(lum_gain - last_key[1]) >= 0.003:
                if ctrl.apply(hw_dbv, lum_gain, args.lift_scale, args.knee_rgb, args.night_warmth, args.curve_mode, not args.raw_whitepoint):
                    last_key = (hw_dbv, lum_gain)
                else:
                    # Wayland compositor holds DRM Master; kernel dpu_crtc maintains DSPP_0+DSPP_1 factory Mode 13 LUT
                    time.sleep(2.0)
            time.sleep(args.poll_ms / 1000.0)
    finally:
        write_sysfs(floor_sysfs, "1")
        ctrl.close()

if __name__ == "__main__":
    main()
