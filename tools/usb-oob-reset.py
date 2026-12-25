#!/usr/bin/env python3
"""Trigger out-of-band emergency_restart() on TB-J716F Linux 6.18 over USB CDC-ACM EP0 (wValue=0x716f)."""
import ctypes, fcntl, glob, os, struct

USBDEVFS_CONTROL        = 0xC0185500  # _IOWR('U', 0, struct usbdevfs_ctrltransfer) on x86_64
USBDEVFS_CLAIMINTERFACE = 0x8004550F  # _IOR('U', 15, unsigned int)
USBDEVFS_DISCONNECT     = 0x00005516  # _IO('U', 22)
USBDEVFS_IOCTL          = 0xC0105512  # _IOWR('U', 18, struct usbdevfs_ioctl) on x86_64

for dev in sorted(glob.glob('/sys/bus/usb/devices/*')):
    vid_p, pid_p = f'{dev}/idVendor', f'{dev}/idProduct'
    if not (os.path.exists(vid_p) and os.path.exists(pid_p)):
        continue
    if open(vid_p).read().strip() == '17ef' and open(pid_p).read().strip() == '716f':
        busnum = int(open(f'{dev}/busnum').read().strip())
        devnum = int(open(f'{dev}/devnum').read().strip())
        path = f'/dev/bus/usb/{busnum:03d}/{devnum:03d}'
        fd = os.open(path, os.O_RDWR)
        # Detach kernel cdc_acm from interface 2 so usbfs check_ctrlrecip() permits USB_RECIP_INTERFACE
        ioctl_arg = struct.pack('iiP', 2, USBDEVFS_DISCONNECT, 0)
        try:
            fcntl.ioctl(fd, USBDEVFS_IOCTL, ioctl_arg)
        except OSError:
            pass
        fcntl.ioctl(fd, USBDEVFS_CLAIMINTERFACE, struct.pack('I', 2))
        # CDC_REQ_SEND_BREAK (0x23) to ACM control interface (wIndex=2), magic wValue=0x716f
        ctrl = struct.pack('BBHHH4xI8x', 0x21, 0x23, 0x716f, 2, 0, 1000)
        try:
            fcntl.ioctl(fd, USBDEVFS_CONTROL, ctrl)
        except OSError as e:
            print(f'Sent 0x716f OOB reset to {path} (expected USB disconnect during emergency_restart: {e})')
        else:
            print(f'Sent 0x716f OOB reset to {path}')
        os.close(fd)
        break
else:
    raise SystemExit('TB-J716F (17ef:716f) not found on USB bus')
