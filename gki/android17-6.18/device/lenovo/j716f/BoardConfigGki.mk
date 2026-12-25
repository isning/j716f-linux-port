#
# Lenovo Xiaoxin Pad Pro 2021 (TB-J716F / SM8250-AC) — Android 17 GKI (android17-6.18)
# Stock XBL/ABL supports Boot Image Header v2 (no dedicated vendor_boot partition).

BOARD_BOOT_HEADER_VERSION := 2
BOARD_KERNEL_BASE := 0x00000000
BOARD_KERNEL_PAGESIZE := 4096
BOARD_KERNEL_OFFSET := 0x00008000
BOARD_RAMDISK_OFFSET := 0x01000000
BOARD_TAGS_OFFSET := 0x00000100
BOARD_DTB_OFFSET := 0x01f00000

BOARD_KERNEL_CMDLINE := \
    console=ttyMSM0,115200n8 \
    earlycon=qcom_geni,0x998000 \
    androidboot.hardware=qcom \
    androidboot.console=ttyMSM0 \
    androidboot.memcg=1 \
    cgroup.memory=nokmem \
    ufshcd_core.poll_queues=0 \
    venus_dec.visible_capture_sizeimage=1 \
    firmware_class.path=/vendor/firmware_mnt/image,/vendor/firmware

BOARD_INCLUDE_DTB_IN_BOOTIMG := true
BOARD_MKBOOTIMG_ARGS += --header_version $(BOARD_BOOT_HEADER_VERSION)
BOARD_MKBOOTIMG_ARGS += --dtb_offset $(BOARD_DTB_OFFSET)

BOARD_SUPER_PARTITION_GROUPS := lenovo_dynamic_partitions
BOARD_LENOVO_DYNAMIC_PARTITIONS_PARTITION_LIST := \
    system system_ext product vendor system_dlkm vendor_dlkm
BOARD_VENDOR_DLKMIMAGE_FILE_SYSTEM_TYPE := erofs
TARGET_COPY_OUT_VENDOR_DLKM := vendor_dlkm

BOARD_VENDOR_RAMDISK_KERNEL_MODULES := \
    $(KERNEL_MODULES_OUT)/qcom-rpmh-regulator.ko \
    $(KERNEL_MODULES_OUT)/pinctrl-sm8250.ko \
    $(KERNEL_MODULES_OUT)/gcc-sm8250.ko \
    $(KERNEL_MODULES_OUT)/dispcc-sm8250.ko \
    $(KERNEL_MODULES_OUT)/phy-qcom-qmp-ufs.ko \
    $(KERNEL_MODULES_OUT)/ufs-qcom.ko \
    $(KERNEL_MODULES_OUT)/phy-qcom-qmp-combo.ko \
    $(KERNEL_MODULES_OUT)/phy-qcom-snps-femto-v2.ko \
    $(KERNEL_MODULES_OUT)/panel-raydium-rm69380.ko \
    $(KERNEL_MODULES_OUT)/msm.ko

BOARD_VENDOR_KERNEL_MODULES := \
    $(KERNEL_MODULES_OUT)/qcom_smbx.ko \
    $(KERNEL_MODULES_OUT)/qcom_smb1390.ko \
    $(KERNEL_MODULES_OUT)/hl6111r_charger.ko \
    $(KERNEL_MODULES_OUT)/bq27xxx_battery_i2c.ko \
    $(KERNEL_MODULES_OUT)/tcpm.ko \
    $(KERNEL_MODULES_OUT)/qcom_pmic_typec.ko \
    $(KERNEL_MODULES_OUT)/nb7vpq904m.ko \
    $(KERNEL_MODULES_OUT)/fsa4480.ko \
    $(KERNEL_MODULES_OUT)/goodix_ts.ko \
    $(KERNEL_MODULES_OUT)/lenovo_hall_switch.ko \
    $(KERNEL_MODULES_OUT)/i2c-hid-of.ko \
    $(KERNEL_MODULES_OUT)/goodix_fp_spi.ko \
    $(KERNEL_MODULES_OUT)/qseecomtee.ko \
    $(KERNEL_MODULES_OUT)/fastrpc.ko \
    $(KERNEL_MODULES_OUT)/qcom_q6v5_pas.ko \
    $(KERNEL_MODULES_OUT)/ath11k_pci.ko \
    $(KERNEL_MODULES_OUT)/hci_uart.ko \
    $(KERNEL_MODULES_OUT)/snd-soc-cs35l41-i2c.ko \
    $(KERNEL_MODULES_OUT)/snd-soc-es7210.ko \
    $(KERNEL_MODULES_OUT)/snd-soc-lpass-va-macro.ko \
    $(KERNEL_MODULES_OUT)/snd-soc-lpass-tx-macro.ko \
    $(KERNEL_MODULES_OUT)/snd-soc-sm8250.ko \
    $(KERNEL_MODULES_OUT)/qcom-camss.ko \
    $(KERNEL_MODULES_OUT)/venus-core.ko \
    $(KERNEL_MODULES_OUT)/venus-dec.ko \
    $(KERNEL_MODULES_OUT)/venus-enc.ko \
    $(KERNEL_MODULES_OUT)/ov13b10.ko \
    $(KERNEL_MODULES_OUT)/dw9714.ko \
    $(KERNEL_MODULES_OUT)/gc5035.ko \
    $(KERNEL_MODULES_OUT)/s5k4h7.ko \
    $(KERNEL_MODULES_OUT)/radio-rtc6226.ko
