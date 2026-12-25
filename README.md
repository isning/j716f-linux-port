# Lenovo TB-J716F — Linux 6.18.68 LTS & Android 17 GKI Full Port

Target kernel: **Linux `6.18.68-j716f-lts`** (`linux-6.18.y`), aligned with **Android 17 GKI (`android17-6.18`)** and verified end-to-end on physical Lenovo Xiaoxin Pad Pro 2021 (`TB-J716F`, Snapdragon 870 / `SM8250-AC`) hardware running **Debian 13.8 (Trixie) `arm64` + KDE Plasma `6.3.6` Wayland** at **`2560x1600 @ 90.00 Hz` & `60.00 Hz`** (`200%` HiDPI).

Full git kernel tree (`linux-6.18-lts` branch): <https://github.com/isning/android_kernel_lenovo_sm8250/tree/linux-6.18-lts>

## File Tree

```text
j716f-linux-6.18-lts-full/
├── build-6.18-lts.sh                       # Downloads Linux 6.18.68, applies 25 patches (--fuzz=0), builds Image.gz + DTB + modules
├── dts/
│   └── sm8250-lenovo-j716f.dts             # Complete board Device Tree (XPU carveout, cont_splash_mem, Dual-DSI, OTG, CPU7 3.1872 GHz)
├── configs/
│   ├── j716f-6.18-lts.config               # Exact live-verified Linux 6.18.68-j716f-lts kernel .config
│   ├── j716f-6.18-lts.fragment             # Kconfig fragment for arm64 defconfig & GKI vendor_dlkm merges
│   ├── J716F-HiFi-ucm2.conf                # ALSA UCM2 profile (4x CS35L41 + LPASS VA DMIC hw:0,3)
│   ├── ov13b10-libcamera.yaml              # Rear 13MP OV13B10 + DW9714 VCM libcamera SoftISP profile
│   ├── gc5035-libcamera.yaml               # Rear 5MP GC5035 ultrawide libcamera SoftISP profile
│   └── s5k4h7-libcamera.yaml               # Front 8MP S5K4H7 libcamera SoftISP profile
├── firmware/
│   └── goodix/j716f_cfg.bin                # Live-extracted 444-byte GT7385P touch + MPP 1.51 stylus config (0x8050..0x820B, sum8=0)
├── patches/
│   ├── series                              # 25 zero-fuzz (--fuzz=0) patches against vanilla Linux 6.18.68
│   ├── 0001-regulator-rpmh-pm8150a-ldoc.patch
│   ├── 0002-power-qcom-smbx-pm8150b-smb5-fastcharge-pogo.patch
│   ├── 0003-power-smb1390-and-hl6111r-chargers.patch
│   ├── 0004-drm-msm-rm69380-dual-dsi-90hz.patch
│   ├── 0005-input-goodix-gt738x-mpp-pen-and-hid.patch
│   ├── 0006-asoc-qcom-sm8250-cs35l41-dmic-es7210.patch
│   ├── 0007-media-venus-cameras-vcm-ir-and-rtc6226-fm.patch
│   ├── 0008-bluetooth-qca6390-bluez587-ext-scan-fix.patch
│   ├── 0009-input-misc-goodix-fp-and-lenovo-hall.patch
│   ├── 0010-tee-qseecom-bridge.patch
│   ├── 0011-arm64-dts-qcom-sm8250-lenovo-j716f-complete.patch
│   ├── 0012-drm-msm-dsi-phy-7nm-fix-dual-dsi-pll-bias-enable.patch
│   ├── 0013-wifi-ath11k-qca6390-l0s-reset-and-lockup-recovery.patch
│   ├── 0014-asoc-qcom-q6asm-24bit-and-j716f-mi2s-24bit.patch
│   ├── 0015-drm-msm-dpu-cmd-ctlstart-leak-and-rm69380-init-retry.patch
│   ├── 0016-drm-rm69380-60hz-dispcc-camera-orient-s5k4h7-bq27xxx.patch
│   ├── 0017-mmc-sdhc2-s2idle-venus-opp-es7210-hl6111r.patch
│   ├── 0018-j716f-pon-oneshot-cpu7-3p2ghz-smbx-aicl-otg-ihid.patch
│   ├── 0019-media-ov13b10-selection-and-mdss-cont-splash-iommu.patch
│   ├── 0020-usb-typec-dp-altmode-qmp-fsa4480-sbu-and-redriver-vcc.patch
│   ├── 0021-usb-dwc3-utmi-clk-qmp-dp-restore-vbus-boost-and-smbx-dpdm.patch
│   ├── 0022-drm-msm-dpu-ubwc4-and-dp-4k-sub120hz-modes.patch
│   ├── 0023-drm-msm-dpu-dispcc-sm8250-mdp-turbo-690mhz-and-4k120.patch
│   ├── 0024-drm-msm-dp-dpu-dsc12-fec-4k144-4k160.patch
│   └── 0025-drm-msm-dp-typec-and-adreno650-gfx-mem-4k160-fixes.patch
├── tools/
│   ├── adb-extract-all-j716f.sh            # Host-side ADB cold partition backup + blob extraction + rootfs/GKI packager
│   ├── postprocess-j716f-blobs.py          # Pure-Python ELF PIL/QSEE squasher, Goodix 444B slicer, ath11k board-2.bin encoder & DTBO parser
│   ├── extract-j716f-vendor-blobs.sh       # On-device extraction helper for locally mounted partitions
│   ├── parse-j716f-dtbo.py                 # Standalone FDT DTBO & CamX sensormodule inspector
│   └── usb-oob-reset.py                    # Host-side USB EP0 vendor 0x716f out-of-band emergency_restart() trigger
├── userspace/linux/
│   ├── reboot-linux                        # Zero-bootloop hardware one-shot Linux->Linux reboot helper (PM8150 PON_SOFT_RB_SPARE)
│   ├── 99-j716f-fast-reboot.conf           # Caps systemd DefaultTimeoutStopSec=10s for 10s clean reboot turnaround
│   ├── j716f-usb-gadget.sh                 # ConfigFS composite USB gadget (NCM + 2x CDC-ACM) & UDC binder
│   ├── j716f-usb-gadget.service
│   ├── 99-j716f-udc-rebind.rules           # Udev rule re-binding ConfigFS gadget onto a600000.usb after OTG host->device switch
│   ├── j716f-fsa4480-bind.service          # Binds 15-0043 FSA4480 Type-C audio switch/mux post-audio after DRM AUX bridge init
│   ├── j716f-iio-resume.service            # Re-arms iio-sensor-proxy across s2idle wake so SLPI ALS & accelerometer stream immediately
│   ├── 99-j716f-lid.conf                   # Suspends on magnetic cover close on battery while ignoring lid close on external USB-C power
│   ├── 99-j716f-powerkey.conf              # Maps short power-key press to Wayland DPMS/lock management
│   ├── 51-j716f-camss-v4l2.conf            # WirePlumber/libcamera CamSS V4L2 camera policy
│   ├── j716f-oled-dimmer.py                # Perceptual Band-2 anti-Mura OLED dimmer + standalone DRM GAMMA_LUT helper
│   ├── j716f-oled-dimmer.service
│   ├── j716f-toggle-qdcm                   # Live sysfs A/B toggle for kernel DSPP_0+DSPP_1 factory QDCM Mode 13 10-bit LUT
│   ├── 10-j716f-wayland.conf               # SDDM pure-Wayland kwin_wayland autologin config
│   ├── 90-j716f-wayland-input.rules        # Udev WL_OUTPUT=DSI-1 touch/stylus rotation sync & video-group backlight access
│   ├── j716f-kscreen-hidpi.sh              # First-login 2560x1600@90Hz + 200% HiDPI KScreen initializer
│   ├── j716f-thermal-power-daemon.py       # Coupled CPU7 3.1872 GHz + Adreno 670 MHz + Software JEITA + SMB1390 governor
│   ├── j716f-thermal-power.service
│   ├── j716f-pogo-watchdog.py              # Recovers wedged 17EF:610B Pogo MCU via sysfs pogo_reset
│   ├── j716f-pogo-watchdog.service
│   ├── j716f-cs35l41-cal-apply.sh          # Loads per-unit CS35L41 voice-coil cali_r=9096 into ALSA before Halo DSP preload
│   ├── j716f-cs35l41-cal.service
│   ├── j716f-perf-tune.sh                  # Wayland 4K@160Hz A77 IRQ pinning, cgroup uclamp, KWin SCHED_FIFO & 587 MHz GPU floor
│   ├── j716f-perf-tune.service
│   ├── j716f-perf-tune.timer
│   ├── 99-j716f-dp-perf.rules
│   └── j716f-sensors-ssc-setup.sh          # Configures hexagonrpcd-sdsp + libssc + iio-sensor-proxy
└── gki/android17-6.18/device/lenovo/j716f/
    ├── BoardConfigGki.mk                   # Boot Header v2 GKI config + Stage-1 ramdisk / vendor_dlkm module split
    └── aidl/
        ├── biometrics/GoodixQseeFingerprintHat.cpp
        ├── sensors/SlpiSscSensorsHal.cpp
        └── power/CoupledBoostPowerHal.cpp
```

## Execution Stages & Verified Subsystem Architecture

### 1. Bootloader Hand-Off & Zero-Bootloop Hardware One-Shot Boot (`0011`, `0018`, `0019`)
1. ZUI 15 ABL reads PM8150 `PON_SOFT_RB_SPARE` (`0x088f`) on reset, clears the one-shot recovery bit in hardware, and loads `recovery_a` (`/dev/sda9`) without touching `boot_a`, `super`, `userdata`, or `recovery_b`.
2. `/dev/sda3` (`misc`) stays zeroed (`0x00`) at all times; any kernel panic, watchdog bite, or `usb-oob-reset.py` out-of-band EP0 reset (`bRequest=0x7f, wValue=0x716f` in `f_acm.c`) falls straight back to Android `boot_a` on the first reset.
3. `/usr/local/sbin/reboot-linux` verifies `/dev/sda3` is zeroed and runs `systemctl --no-block reboot --reboot-argument=recovery`, invoking built-in `qcom-pon` (`CONFIG_POWER_RESET_QCOM_PON=y`, `mode-recovery = <0x1>`, `mode-bootloader = <0x2>`) for a 10-second Linux-to-Linux reboot.
4. `cont_splash_mem` reserves `0x9c000000..0x9e2fffff` (`no-map`) and installs a 1:1 `iommu-addresses` mapping on `&mdss` in `IOMMU_DOMAIN_DMA` (`t=0.30s..1.56s`); `dispcc-sm8250` keeps `disp_cc_mdss_mdp_clk_src` unparked (`clk_rcg2_shared_no_init_park_ops`) until `msm_dpu` attaches its private `IOMMU_DOMAIN_UNMANAGED` ~45ms before pipe reset.

### 2. Dual-DSI RM69380 2560x1600@90Hz/60Hz OLED, UBWC 4.0, 4K@120/144/160Hz DP DSC 1.2 + FEC & Adreno 650 (`0004`, `0012`, `0015`, `0016`, `0022`, `0023`, `0024`, `0025`)
- `panel-raydium-rm69380.c` drives master (`ae94000.dsi`) and slave (`ae96000.dsi`) Command-Mode links with `2560x1600@90Hz` (DDIC Page `0x40` reg `0xbd = 0x01`) and `2560x1600@60Hz` (`0xbd = 0x05`), preserving perceptual CIE gamma 2.25 anti-Mura brightness across live `kscreen-doctor` refresh-rate switches and DPMS cycles (`0` DSI `-110` TE timeouts).
- `dsi_phy_7nm.c` & `dsi_phy.c` program `PLL_SYSTEM_MUXES (0x28) = 0xc0` and mirror the master 7nm PHY `CLK_CFG0` post-divider onto the slave shared-PLL pathway; `dpu_encoder_phys_cmd.c` disables autorefresh across both master and slave encoders cleanly without `CTL_START` IRQ leaks.
- `dpu_crtc.c` & `dpu_hw_dspp.c` allocate dual DSPP blocks (`DSPP_0` + `DSPP_1`) and program Lenovo's factory 3x1024 10-bit `QDCM Mode 13` `GAMMA_LUT` (`j716f-toggle-qdcm`).
- `adreno 3d00000.gpu` runs Freedreno OpenGL `4.6` / GLES `3.2` and Turnip Vulkan `1.3` with factory-signed `a650_zap.mbn`, paired with `qcom-venus` V6 (`444 MHz`) V4L2 M2M hardware 1080p60 H.264/VP9 decode in Wayland Firefox ESR.
- `0022` enables `DRM_FORMAT_MOD_QCOM_COMPRESSED` (UBWC 4.0: `highest_bank_bit=16`, `ubwc_swizzle=6`, `macrotile_mode=1`) across DPU planes and synthesizes sub-120Hz 4K CVT-RBv2 timings (`90/96/100Hz`) for 4-lane HBR3 Adaptive-Sync monitors.
- `0023` adds factory `disp_cc_pll1` `552/600/690 MHz` entries and `MMCX NOM_L1/TURBO` (`552/600 MHz`) MDP OPPs to drive native uncompressed `3840x2160@120Hz` (`1056.48 MHz` pixel clock, `528.24 MHz` Widebus `dp_pixel_clk`) and full `880.40 MHz` `100Hz`.
- `0024` adds `MMCX TURBO_L1` (`690 MHz` `MDP_CLK`), implements full `msm_dp` + `dpu1` DisplayPort 1.4 integer `3:1` DSC 1.1/1.2 (`24 -> 8.0 bpp` at `8 bpc` matching SM8250 DPU 6.0 DSC 1.1 + DP HW v1.2 silicon, `line_buf_depth = 9`, `4x960x16` slices across dual hardware DSC encoders, `REG_DP_MAINLINK_LEVELS = 0x00000a08` TU FIFO watermark + `DP_MAINLINK_FB_BOUNDARY_SEL` for `Hblank = 160` CVT-RB modes, 128-byte PPS SDP + `1/3` DTO + TU + Widebus `MVID/NVID` + active-high `(0,0)` sync polarity + `REG_DP_CONFIGURATION_CTRL` BPC sync + RW1C `DP_DSC_STATUS` `0x020f` clear + `IRQ_HPD` link-maintenance DSC restore) + FEC (`DP_FEC_READY`, `FEC_EN | FEC_SEQ_MODE | SDE_PERIPH_UPDATE`) with 1:1 `DSC_2/DSC_3 <-> PINGPONG_2/PINGPONG_3` dual-display pairing across `3840x2160@120Hz CTA / 144Hz / 160Hz` (plus native uncompressed `10-bpc` `30 bpp` up to `4K@96Hz` and uncompressed `8-bpc` `24 bpp` at `4K@100Hz`), wires DP 1.4 HDR10 (`MMSS_DP_VSCEXT` CTA-861.G `0x87` DRM InfoFrame + `MMSS_DP_GENERIC0` VESA-range `BT2020_RGB`/`DCI-P3` VSC SDP + `max bpc` `8..10` + non-DSC/DSC `DPU_CTL_PERIPH_FLUSH`), exposes all eight 10-bit RGB formats (`ARGB2101010`/`ABGR2101010`/`XRGB2101010`/`XBGR2101010` UBWC 4.0 & linear + `1010102` linear) across DMA/VIG/WB_2 planes with `XBGR2101010`/`XRGB2101010` UBWC opaque alpha fix, adds 10-bit `ITU-R BT.2020` VIG YCbCr CSC, enables PingPong 10-to-8-bit spatial dithering in 8-bpc modes, and bypasses dithering at `10 bpc`.

- `0025` wires the Adreno 650 `gfx-mem` interconnect (`MASTER_GRAPHICS_3D -> SLAVE_EBI_CH0`, `opp-peak-kBps` up to `10944000 kB/s` / `43.8 GB/s` 4-ch LPDDR5 peak bandwidth), sequences Type-C `dp_altmode_notify()` + SBU switch closure before `drm_connector_oob_hotplug_event()` with boot-attached OOB HPD retry, and hardens `msm_dp` AUX/IRQ reset recovery and PM pairing across repeated `4K@160Hz` dock hotplugs.

### 3. Snapdragon 870 CPU7 3.1872 GHz, PM8150B 27W/4.20A PD Fast Charger, `s2idle`, Full USB-C OTG & DP+USB Dock (`0002`, `0003`, `0011`, `0017`, `0018`, `0020`, `0021`)
- `&cpu7_opp_table` exposes `opp-3187200000` (`3.1872 GHz`, `opp-peak-kBps = <8368000 51609600>`), managed alongside Adreno and `SMB1390` JEITA limits by `j716f-thermal-power-daemon.py`.
- `qcom_smbx.c` & `sm8250-lenovo-j716f.dts` program `SMB5_USBIN_ADAPTER_ALLOW_5V_TO_12V` (`0x1360 = 0x0c` bracketed by `USBIN_SUSPEND`), `4.20A` `FAST_CHARGE_CURRENT_CFG` (`0x1061`, `constant-charge-current-max-microamp = <4200000>`), `9V/3A` (`27W`, keeping `Vin < 10V` within single-master `smb1390@10` window) USB-PD pass-through dock fast charging, 3-bit SMB5 status enum (`0..7`), `usb_online`-gated IIO voltage/current reads, `SMB5_JEITA_EN_MASK`, and `AICL_RERUN_TIME_CFG = 0x3` with `0 IRQs/s` steady-state `usbin-icl-change` while `bq27xxx_battery.c` reports accurate `DISCHARGING` state on negative current.
- `usb_1_dwc3` operates in full `dr_mode = "otg"` (`usb-role-switch`, `role-switch-default-mode = "peripheral"`, `port@0 <-> pm8150b_hs_in`), with `dwc3_qcom_legacy_glue_ops` toggling QSCRATCH `HS_PHY_CTRL` VBUS overrides (guarded by `!qcom->is_suspended` across `s2idle`) and `99-j716f-udc-rebind.rules` reattaching ConfigFS `g1` upon `host` (`xhci-hcd.2.auto` USB 2.0 + USB 3.1 SuperSpeed hubs) to `device` transitions.
- `usb-c-connector` wires `port@1` (`SS`) through `nb7vpq904m` (`4-0019`, `vcc-supply = <&vreg_l16a_3p3>`) to `usb_1_qmpphy` (`mode-switch; orientation-switch;`) and `port@2` (`SBU`) to `fsa4480` (`15-0043`, `vcc-supply = <&vreg_l16a_3p3>; vio-supply = <&vreg_l8c_1p8>`), closing `SBU1/SBU2` (`DP_AUX`) and switching the QMP Combo PHY for 4-lane HBR3 (`8.1 Gbps`) DisplayPort Alt-Mode (`0020`). `0021` switches `DWC3` `QSCRATCH_GENERAL_CFG` to `PIPE_UTMI_CLK_SEL | PIPE3_PHYSTATUS_SW` whenever all 4 Combo PHY lanes drive DP (`QMPPHY_MODE_DP_ONLY`), replays deferred `DP_ONLY -> USB3_ONLY` mux transitions inside `qmp_combo_dp_power_off()` on cable unplug, refcounts shared 5V boost (`PM8150B GPIO 2`, `vdd_5v_boost`) across `&pm8150b_vbus` and `&pm8150b_charger`, and disables PM8150B HVDCP/APSD `D+/D-` pulsing for concurrent 4K DP + USB 2.0/OTG dock operation.

### 4. Audio, Wi-Fi 6 / BT 5.1, Input, Sensors, Cameras & Compute (`0005..0010`, `0013`, `0014`, `0016..0019`)
- **Audio**: 4x `CS35L41` (`cali_r=9096`) over 24-bit/32-bit `Q6ASM` + LPASS `VA DMIC` (`hw:0,3`) stereo internal microphone capture under PipeWire ALSA UCM2 `HiFi`.
- **Wireless**: `QCA6390` Wi-Fi 6 (`ath11k_pci` with L0s/lockup recovery and upstream `sforshee`-signed `regulatory.db` packed into `initramfs` for `1080.6 MBit/s` 80 MHz HE-MCS 10) + Bluetooth 5.1 (`hci_qca` extended scan fix).
- **Input & Sensors**: Goodix `GT7385P` touch + 4096-level 12-bit MPP 1.51 stylus, Pogo `17EF:610B` HID keyboard/touchpad (`i2c-hid-core.c` `-ENXIO` downgraded to `dev_dbg` when detached), Goodix `GF3626` SPI fingerprint (`/dev/goodix_fp` + `QSEECOM` `/dev/tee0`), ROHM `BU52053NVX` Hall sensor, and Hexagon `SLPI` (`libssc` + `iio-sensor-proxy` ALS/accelerometer) + `CDSP` (`/dev/fastrpc-cdsp` 4x128B HVX).
- **Cameras**: Rear `OV13B10` (`20-0036` + `DW9714` VCM, full `get_selection` `NATIVE_SIZE`/`CROP_BOUNDS`/`CROP_DEFAULT`/`CROP`), rear `GC5035` (`20-003f`), and front `S5K4H7` (`21-0010`, hardware exposure/gain/VBLANK `s_ctrl` + `get_selection`) verified with `0` V4L2 errors under `libcamera` `cam -l`.
