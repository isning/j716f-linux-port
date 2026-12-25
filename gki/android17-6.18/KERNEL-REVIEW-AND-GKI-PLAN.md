# Lenovo TB-J716F Linux 6.18.68 LTS 24-Patch Kernel Review & Android 17 GKI (`android17-6.18`) Migration Plan

Target hardware: Lenovo Xiaoxin Pad Pro 2021 (`TB-J716F`, Snapdragon 870 / `SM8250-AC`, Boot Image Header v2).
Baseline kernel: `Linux 6.18.68-j716f-lts #35` (`24` patches, `119` modified/added files, `patch -p1 --fuzz=0`, `0` bytes drift).

## 1. `#35` External Monitor 4K160 DSC + 10-bit HDR10 Pipeline Alignment Summary

1. `msm_dp_panel_get_dsc_bpc()` (`drivers/gpu/drm/msm/dp/dp_panel.c`) aligns DisplayPort DSC compression to SM8250 `DPU 6.0` (DSC 1.1) + `DP HW v1.2` (`0x10020003`) hardware capabilities (`8-bpc -> 8.0-bpp` integer `3:1` DSC with `1/3` DTO for modes exceeding 4-lane HBR3 bandwidth such as `3840x2160@120Hz CTA / 144Hz / 160Hz`), while keeping native uncompressed `10-bpc` (`30 bpp`) up to `3840x2160@96Hz` and `10-bit` `AR30`/`AB30` UBWC 4.0 plane scanout + `10/12-bit` LM blending + DPU `PingPong` 10-to-8-bit spatial dithering (`pingpong_2/3_dither = 0x1 / 0xaa`).
2. `msm_dp_ctrl_config_ctrl()` (`drivers/gpu/drm/msm/dp/dp_ctrl.c`) derives `REG_DP_CONFIGURATION_CTRL` BPC from active mode `bpc` so `CONFIGURATION_CTRL`, `MISC1_MISC0`, `VSC SDP`, and `PPS` match in both `8-bpc` DSC (`0x4177 / 0x4021`) and `10-bpc` uncompressed (`0x4277 / 0x4041`) modes.
3. `dpu_encoder_prepare_for_kickoff()` (`drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c`) triggers `DPU_CTL_PERIPH_FLUSH` on dynamic HDR10 (`MMSS_DP_VSCEXT` `0x87` ST2084 PQ) and WCG (`MMSS_DP_GENERIC0` `BT2020_RGB`) SDP updates in non-DSC modes as well as DSC modes.
4. Live hardware verification on `#35` confirms `DPCD 0x0205 = 0x01`, `DPCD 0x020f = 0x00`, `DPCD 0x2011 = 0x00`, `DPCD 0x0280 = 0x05` (`0` FEC errors, `0` symbol errors, `0` DPU underruns) across cold boot and `4K@160Hz <-> 4K@96Hz` transitions with HDR10 (`1405` nits peak / `911` nits max-average) active.

## 2. 24-Patch Series Inventory & GKI Target Partition Mapping

| Patch | Subsystem | Files | +/- Lines | Key Hardware Function | GKI Target (`android17-6.18`) |
| :--- | :--- | ---: | ---: | :--- | :--- |
| `0001` | Regulator | 1 | +35/-0 | PM8150A `ldoc` RPMh regulator descriptor | `vendor_ramdisk` (`qcom-rpmh-regulator.ko`) |
| `0002` | Power / PMIC | 2 | +389/-46 | `pm8150b.dtsi` + `qcom_smbx` SMB5 charger & Pogo VBUS | `DTB` + `vendor_dlkm` (`qcom_smbx.ko`) |
| `0003` | Power / FastCharge | 4 | +504/-0 | `qcom_smb1390` charge pump + `hl6111r` charger | `vendor_dlkm` (`qcom_smb1390.ko`, `hl6111r_charger.ko`) |
| `0004` | Display / Dual-DSI | 17 | +730/-92 | `RM69380` `2560x1600@90Hz` Dual-DSI + dual-DSPP QDCM LUT | `vendor_ramdisk` (`msm.ko`, `panel-raydium-rm69380.ko`) |
| `0005` | Input / Touch & HID | 5 | +513/-20 | Goodix `GT7385P` + MPP 1.51 stylus + Pogo `17EF:610B` / `04F3:3164` quirks | `vendor_dlkm` (`goodix_ts.ko`, `i2c-hid.ko`, `hid-lenovo-j716f.ko`) |
| `0006` | Audio / ASoC | 18 | +1853/-125 | 4x `CS35L41` + `ES7210` + LPASS `VA DMIC` + Q6DSP | `vendor_dlkm` (`snd-soc-*.ko`; move DPCM startup to `sm8250.c`) |
| `0007` | Media / CamSS & Venus | 11 | +2661/-3 | `OV13B10`, `S5K4H7`, `GC5035`, `CamSS`, `Venus` V6, `RTC6226` | `vendor_dlkm` (`ov13b10.ko`, `s5k4h7.ko`, `gc5035.ko`, `venus-*.ko`) |
| `0008` | Bluetooth | 2 | +7/-2 | `QCA6390` `HCI_QUIRK_BROKEN_EXT_SCAN` | `vendor_dlkm` (`hci_uart.ko` `le_features[1]` mask; drop `hci_core.h`) |
| `0009` | Input / FP & Hall | 5 | +927/-0 | Goodix `GF3626` SPI `/dev/goodix_fp` + `BU52053NVX` Hall | `vendor_dlkm` (`goodix_fp_spi.ko`, `lenovo_hall_switch.ko`) |
| `0010` | Security / QSEE TEE | 12 | +2646/-23 | `qseecom` `/dev/tee0` bridge, app loader, listener & whitelist SCM | `vendor_dlkm` (`qseecomtee.ko` direct SMCCC + `qcom_tzmem`) |
| `0011` | Device Tree | 2 | +2580/-0 | Base `sm8250-lenovo-j716f.dts` board topology & reserved memory | `boot.img` DTB (`--dtb_offset 0x1f00000`) |
| `0012` | Display / 7nm DSI PHY | 2 | +11/-16 | Dual-DSI 7nm PHY `PLL_SYSTEM_MUXES` & slave `CLK_CFG0` divider | `vendor_ramdisk` (`msm.ko`) |
| `0013` | Wi-Fi 6 / `ath11k` | 4 | +36/-15 | `QCA6390` PCIe L0s reset & WMI/MAC recovery | `vendor_dlkm` (`ath11k.ko`, `ath11k_pci.ko`) |
| `0014` | Audio / 24-bit Q6ASM | 6 | +187/-46 | `S24_LE`/`S24_3LE`/`S32_LE` Q6ASM & MI2S 24-bit playback | `vendor_dlkm` (`q6asm*.ko`, `snd-soc-sm8250.ko`) |
| `0015` | Display / DPU CMD | 3 | +19/-8 | Dual-DSI autorefresh disable & `CTL_START` IRQ leak fix | `vendor_ramdisk` (`msm.ko`, `panel-raydium-rm69380.ko`) |
| `0016` | Display / Clk / Cam / FG | 5 | +351/-124 | `RM69380` 60Hz, `dispcc` `no_init_park`, `S5K4H7` ctrls, `BQ27541` | `vendor_ramdisk` (`dispcc-sm8250.ko`) + `vendor_dlkm` |
| `0017` | PM / SDHCI / Venus | 8 | +110/-93 | `s2idle` SDHC2, Venus V6 OPP, `ES7210`/`HL6111R` suspend | `DTB` + `vendor_dlkm` (drop `f_acm.c` debug hook on GKI) |
| `0018` | Boot / OPP / OTG | 6 | +69/-12 | One-shot PON, `CPU7` `3.1872 GHz`, `SMBX` AICL, `DWC3` OTG | `DTB` + `vendor_ramdisk` (`pm8916-pon.ko`, `dwc3-qcom.ko`) |
| `0019` | IOMMU / Camera | 2 | +64/-0 | `cont_splash_mem` 1:1 `&mdss` `iommu-addresses` + `OV13B10` crop | `DTB` + `vendor_dlkm` (`ov13b10.ko`) |
| `0020` | Type-C / DP Alt-Mode | 3 | +56/-28 | `NB7VPQ904M` + `FSA4480` VCC/SBU + QMP 4-lane HBR3 Alt-Mode | `DTB` + `vendor_dlkm` (`nb7vpq904m.ko`, `fsa4480.ko`) |
| `0021` | USB / QMP / Dock | 6 | +287/-77 | `DWC3` UTMI clk switch, QMP unplug replay, shared 5V boost | `vendor_ramdisk` (`phy-qcom-qmp-combo.ko`, `dwc3-qcom.ko`) |
| `0022` | Display / UBWC 4.0 | 2 | +75/-3 | DPU `DRM_FORMAT_MOD_QCOM_COMPRESSED` + 4K `90/96/100Hz` modes | `vendor_ramdisk` (`msm.ko`) |
| `0023` | Display / MDP 600MHz | 3 | +15/-7 | `disp_cc_pll1` `552/600/690 MHz` + `4K@120Hz` clock validation | `DTB` + `vendor_ramdisk` (`dispcc-sm8250.ko`, `msm.ko`) |
| `0024` | Display / 3:1 DSC & HDR10 | 26 | +1295/-132 | 10-bit RGB/BT.2020 UBWC 4.0 planes, 4/8-slice, 10-bpc (`<=4K96`) + 3:1 DSC/dither + FEC `4K160`, HDR10 SDP | `DTB` + `vendor_ramdisk` (`msm.ko`) |

## 3. Core-Framework KMI Touchpoints & Zero-Patch GKI Refactoring Rules

Unmodified Google `android17-6.18` GKI `Image` enforces strict KMI symbol stability. Only 6 touchpoints across the 24 patches intersect built-in GKI files; each converts into a pure vendor module change:

1. **HID Clickpad `BTN_RIGHT` Filter (`0005` `drivers/hid/hid-multitouch.c`)**: Move the `04F3:3164` `BTN_RIGHT` bit clear into a standalone `hid-lenovo-j716f.ko` vendor HID module (`.input_configured` callback) paired with `/vendor/usr/idc/Vendor_04f3_Product_3164.idc`. Keep `i2c-hid` quirks in `i2c-hid.ko` (`CONFIG_I2C_HID_CORE=m`).
2. **ASoC DPCM Capture Startup (`0006` `sound/soc/soc-pcm.c`)**: Move backend DAPM/clock activation into `snd-soc-sm8250.ko` (`sound/soc/qcom/sm8250.c` `.startup`/`.prepare` DAI ops) and Android AudioHAL `mixer_paths.xml`, leaving `soc-pcm.c` untouched.
3. **QCA6390 Extended Scan Quirk (`0008` `include/net/bluetooth/hci_core.h`)**: Mask `hdev->le_features[1] &= ~HCI_LE_EXT_ADV` directly inside `qca_setup()` in `hci_uart.ko` (`drivers/bluetooth/hci_qca.c`) when `soc_type == QCA_QCA6390`, satisfying `ext_adv_capable(dev) == false` without altering `hci_core.h`.
4. **QSEECOM SCM Transport (`0010` `drivers/firmware/qcom/qcom_scm*.c`, `include/uapi/linux/tee.h`)**: Encapsulate `QSEECOM_TZ_OWNER_QSEE_OS` / `TZ_APPS` `arm_smccc_smc()` calls and `qcom_tzmem` pool allocation directly inside `qseecomtee.ko` (`drivers/tee/qseecom/`), keeping `TEE_IMPL_ID_QSEECOM` in a vendor UAPI header consumed by `GoodixQseeFingerprintHal`.
5. **USB CDC-ACM OOB Reset (`0017` `drivers/usb/gadget/function/f_acm.c`)**: Omit on Android GKI (`adbd` FunctionFS + Stage-1 `pm8916-pon.ko` hardware one-shot boot handle reboot recovery).
6. **DWC3 Legacy Role-Switch VBUS Override (`0018`, `0021` `drivers/usb/dwc3/core.{c,h}`)**: Register `dwc3-qcom` via `dwc3_probe(&probe_data)` passing `probe_data.glue_ops = &dwc3_qcom_legacy_glue_ops` (already supported by mainline Linux 6.18 `dwc3_core` KMI!) directly from `dwc3-qcom.ko`, leaving `drivers/usb/dwc3/core.{c,h}` untouched.
