#!/usr/bin/env python3
"""Pure-Python Post-Processor for Lenovo TB-J716F Extracted Stock Blobs & Partitions."""
import argparse, json, pathlib, re, shutil, struct, tarfile

ATH11K_BOARD_MAGIC = b"QCA-ATH11K-BOARD\x00\x00\x00\x00"
ATH11K_BD_IE_BOARD = 0
ATH11K_BD_IE_BOARD_NAME = 0
ATH11K_BD_IE_BOARD_DATA = 1

def align4(n: int) -> int:
    return (n + 3) & ~3

def pad4(buf: bytes) -> bytes:
    rem = len(buf) % 4
    return buf if rem == 0 else buf + (b"\x00" * (4 - rem))

def squash_mdt_to_mbn(mdt_path: pathlib.Path, out_path: pathlib.Path) -> bool:
    mdt = mdt_path.read_bytes()
    if len(mdt) < 52 or mdt[:4] != b"\x7fELF":
        return False
    ei_class, ei_data = mdt[4], mdt[5]
    endian = "<" if ei_data == 1 else ">"
    if ei_class == 1:
        e_phoff = struct.unpack_from(f"{endian}I", mdt, 28)[0]
        e_phentsize, e_phnum = struct.unpack_from(f"{endian}HH", mdt, 42)
    elif ei_class == 2:
        e_phoff = struct.unpack_from(f"{endian}Q", mdt, 32)[0]
        e_phentsize, e_phnum = struct.unpack_from(f"{endian}HH", mdt, 54)
    else:
        return False
    if e_phnum == 0 or e_phoff + e_phentsize * e_phnum > len(mdt):
        return False

    parent, prefix = mdt_path.parent, mdt_path.with_suffix("").name
    phdrs, max_end = [], 0
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        if ei_class == 1:
            p_type, p_offset, _, _, p_filesz, _, p_flags, _ = struct.unpack_from(f"{endian}8I", mdt, off)
        else:
            p_type, p_flags, p_offset, _, _, p_filesz, _, _ = struct.unpack_from(f"{endian}2I6Q", mdt, off)
        phdrs.append((i, p_type, p_flags, p_offset, p_filesz))
        if p_filesz > 0:
            max_end = max(max_end, p_offset + p_filesz)
    if max_end == 0 or max_end > 256 * 1024 * 1024:
        return False

    image = bytearray(max_end)
    mdt_cursor = 0
    for i, p_type, p_flags, p_offset, p_filesz in phdrs:
        if p_filesz == 0:
            continue
        bfile = parent / f"{prefix}.b{i:02d}"
        pool_type = (p_flags >> 24) & 0x7
        if bfile.exists():
            seg = bfile.read_bytes()
        elif i == 0:
            seg = mdt[:p_filesz]
        elif pool_type == 2 or p_type == 0:
            if mdt_cursor == 0:
                mdt_cursor = e_phoff + e_phentsize * e_phnum
            seg = mdt[mdt_cursor:mdt_cursor + p_filesz]
            mdt_cursor += p_filesz
        else:
            return False
        if len(seg) < p_filesz:
            seg = seg + b"\x00" * (p_filesz - len(seg))
        image[p_offset:p_offset + p_filesz] = seg[:p_filesz]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes(image))
    return True

def slice_goodix_cfg_group(bin_bytes: bytes):
    if len(bin_bytes) < 18:
        raise ValueError(f"goodix_cfg_group.bin too short ({len(bin_bytes)} bytes)")
    bin_len, head_csum = struct.unpack_from("<IB", bin_bytes, 0)
    pkg_num = bin_bytes[9]
    if bin_len != len(bin_bytes):
        raise ValueError(f"Goodix header bin_len={bin_len} != actual={len(bin_bytes)}")
    calc_csum = sum(bin_bytes[5:]) & 0xFF
    if calc_csum != head_csum:
        raise ValueError(f"Goodix container checksum mismatch: 0x{head_csum:02x} != 0x{calc_csum:02x}")
    if pkg_num == 0 or 16 + 2 * pkg_num > len(bin_bytes):
        raise ValueError(f"Invalid Goodix pkg_num={pkg_num}")

    offsets = [struct.unpack_from("<H", bin_bytes, 16 + 2 * i)[0] for i in range(pkg_num)]
    pkgs = []
    for i, off1 in enumerate(offsets):
        off2 = offsets[i + 1] if i + 1 < pkg_num else len(bin_bytes)
        if off2 <= off1 or (off2 - off1) <= 121:
            raise ValueError(f"Invalid Goodix package #{i} bounds")
        ic_type = bin_bytes[off1 + 4:off1 + 19].split(b"\x00", 1)[0].decode("ascii", "replace")
        cfg_type, sensor_id = bin_bytes[off1 + 19], bin_bytes[off1 + 20]
        hw_pid = bin_bytes[off1 + 21:off1 + 29].split(b"\x00", 1)[0].decode("ascii", "replace")
        reg_base = off1 + 56
        cfg_addr = struct.unpack_from("<H", bin_bytes, reg_base + 7 * 4)[0]
        coor_addr = struct.unpack_from("<H", bin_bytes, reg_base + 10 * 4)[0]
        payload = bin_bytes[off1 + 121:off2]
        sum8 = sum(payload) & 0xFF
        x_res = struct.unpack_from("<H", payload, 6)[0] if len(payload) >= 10 else 0
        y_res = struct.unpack_from("<H", payload, 8)[0] if len(payload) >= 10 else 0
        pkgs.append({
            "sensor_id": sensor_id, "cfg_type": cfg_type, "ic_type": ic_type, "hw_pid": hw_pid,
            "cfg_addr": cfg_addr, "coor_addr": coor_addr, "x_res": x_res, "y_res": y_res,
            "payload": payload, "sum8_ok": (sum8 == 0),
        })
    return pkgs

def encode_ath11k_board2_bin(entries: list[tuple[str, bytes]]) -> bytes:
    inner = bytearray()
    for bname, bdata in entries:
        nb = bname.encode("ascii")
        inner += struct.pack("<II", ATH11K_BD_IE_BOARD_NAME, len(nb)) + pad4(nb)
        inner += struct.pack("<II", ATH11K_BD_IE_BOARD_DATA, len(bdata)) + pad4(bdata)
    return bytes(bytearray(ATH11K_BOARD_MAGIC) + struct.pack("<II", ATH11K_BD_IE_BOARD, len(inner)) + pad4(bytes(inner)))

def verify_ath11k_board2_lookup(blob: bytes, target_name: str) -> bytes | None:
    if not blob.startswith(ATH11K_BOARD_MAGIC):
        return None
    pos, rem = len(ATH11K_BOARD_MAGIC), len(blob) - len(ATH11K_BOARD_MAGIC)
    while rem > 8:
        ie_id, ie_len = struct.unpack_from("<II", blob, pos)
        pos += 8; rem -= 8
        if rem < align4(ie_len):
            return None
        if ie_id == ATH11K_BD_IE_BOARD:
            bpos, brem, matched = pos, ie_len, False
            while brem > 8:
                bid, blen = struct.unpack_from("<II", blob, bpos)
                bpos += 8; brem -= 8
                if brem < align4(blen):
                    return None
                bval = blob[bpos:bpos + blen]
                if bid == ATH11K_BD_IE_BOARD_NAME and bval == target_name.encode("ascii"):
                    matched = True
                elif bid == ATH11K_BD_IE_BOARD_DATA and matched:
                    return bval
                step = align4(blen)
                bpos += step; brem -= step
        step = align4(ie_len)
        pos += step; rem -= step
    return None

def parse_fdt_to_dts(data: bytes) -> str:
    if len(data) < 40:
        return ""
    magic, _, off_struct, off_strings = struct.unpack_from(">4I", data, 0)
    _, sz_struct = struct.unpack_from(">2I", data, 32)
    if magic != 0xD00DFEED:
        return ""
    def cstr(off):
        end = data.find(b"\x00", off)
        return data[off:end].decode("utf-8", errors="replace")
    out, stack = [], []
    p, end = off_struct, min(len(data), off_struct + sz_struct)
    while p + 4 <= end:
        tok = struct.unpack_from(">I", data, p)[0]
        p += 4
        if tok == 1:
            name = cstr(p) or "/"
            p = align4(data.find(b"\x00", p) + 1)
            out.append("\t" * len(stack) + f"{name} {{")
            stack.append(name)
        elif tok == 2:
            if stack:
                stack.pop()
            out.append("\t" * len(stack) + "};")
        elif tok == 3:
            if p + 8 > end:
                break
            plen, noff = struct.unpack_from(">2I", data, p)
            p += 8
            val = data[p:p + plen]
            p += align4(plen)
            pname = cstr(off_strings + noff)
            if plen == 0:
                out.append("\t" * len(stack) + f"{pname};")
            elif val[-1:] == b"\x00" and val[0] != 0 and all(32 <= b < 127 or b == 0 for b in val[:-1]):
                s = '", "'.join(x.decode() for x in val[:-1].split(b"\x00") if x)
                out.append("\t" * len(stack) + f'{pname} = "{s}";')
            elif plen % 4 == 0:
                cells = " ".join(f"0x{x:x}" for x in struct.unpack(f">{plen // 4}I", val))
                out.append("\t" * len(stack) + f"{pname} = <{cells}>;")
            else:
                raw_hex = " ".join(f"{b:02x}" for b in val)
                out.append("\t" * len(stack) + f"{pname} = [{raw_hex}];")
        elif tok == 9:
            break
    return "\n".join(out)

def recover_dtbo_hardware(dtbo_img: pathlib.Path, out_dir: pathlib.Path) -> dict:
    info = {"dtbo_entries": 0, "hall_gpio": None, "pogo_boost_gpio": None, "pogo_cradle_gpio": None, "rtc6226_fmint_gpio": None, "actuators": []}
    if not dtbo_img.exists():
        return info
    blob = dtbo_img.read_bytes()
    dtbo_dump = out_dir / "dtbo-decompiled"
    dtbo_dump.mkdir(parents=True, exist_ok=True)
    pos, idx, combined = 0, 0, []
    while True:
        off = blob.find(b"\xd0\x0d\xfe\xed", pos)
        if off == -1 or off + 40 > len(blob):
            break
        tsize = struct.unpack_from(">I", blob, off + 4)[0]
        ver = struct.unpack_from(">I", blob, off + 20)[0]
        if 64 < tsize <= len(blob) - off and ver == 17:
            dts = parse_fdt_to_dts(blob[off:off + tsize])
            (dtbo_dump / f"dtbo_{idx:02d}.dts").write_text(dts)
            combined.append(dts)
            idx += 1; pos = off + tsize
        else:
            pos = off + 4
    info["dtbo_entries"] = idx
    full_text = "\n".join(combined)
    m_hall = re.search(r"hall[_-]switch[^{]*\{[^}]*?linux,gpio-int\s*=\s*<0x[0-9a-f]+\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)>", full_text, re.I | re.S)
    if m_hall:
        info["hall_gpio"] = int(m_hall.group(1), 16)
    for key, prop in [("pogo_boost_gpio", r"qcom,gpio_boost_en"), ("pogo_cradle_gpio", r"qcom,gpio_cradle"), ("rtc6226_fmint_gpio", r"fmint-gpio")]:
        m = re.search(rf"{prop}\s*=\s*<0x[0-9a-f]+\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)>", full_text)
        if m:
            info[key] = int(m.group(1), 16)
    dtsi_lines = ["// SPDX-License-Identifier: GPL-2.0-only", "/* Auto-recovered board GPIO properties */", ""]
    if info["hall_gpio"] is not None:
        dtsi_lines += ["&hall_sensor {", f"\tgpios = <&tlmm {info['hall_gpio']} GPIO_ACTIVE_LOW>;", "};", ""]
    (out_dir / "j716f-dtbo-recovered.dtsi").write_text("\n".join(dtsi_lines) + "\n")
    return info

def find_all(raw_root: pathlib.Path, pattern: str) -> list[pathlib.Path]:
    return sorted(p for p in raw_root.rglob(pattern) if p.is_file())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=pathlib.Path, required=True)
    ap.add_argument("--backups", type=pathlib.Path, required=True)
    ap.add_argument("--fallback-goodix", type=pathlib.Path, default=None)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    args = ap.parse_args()

    rootfs = args.out / "rootfs"
    gki_vendor = args.out / "vendor-gki-blobs"
    if rootfs.exists(): shutil.rmtree(rootfs)
    if gki_vendor.exists(): shutil.rmtree(gki_vendor)

    board_fw = rootfs / "lib/firmware/qcom/sm8250/LENOVO/J716F"
    qcom_fw = rootfs / "lib/firmware/qcom"
    ath_fw = rootfs / "lib/firmware/ath11k/QCA6390/hw2.0"
    qca_fw = rootfs / "lib/firmware/qca"
    cirrus_fw = rootfs / "lib/firmware/cirrus"
    goodix_fw = rootfs / "lib/firmware/goodix"
    qsee_fw = rootfs / "lib/firmware/qsee"
    ssc_share = rootfs / "usr/share/qcom/sm8250/LENOVO/J716F"
    persist_var = rootfs / "var/lib/lenovo-j716f/persist"
    for d in [board_fw, qcom_fw, ath_fw, qca_fw, cirrus_fw, goodix_fw, qsee_fw, ssc_share, persist_var]:
        d.mkdir(parents=True, exist_ok=True)

    report = {"squashed_pil": [], "squashed_qsee": [], "goodix_configs": [], "ath11k_boards": [], "wlan_mac": None,
              "cs35l41_dsp_files": [], "cs35l41_cali_r": {}, "slpi_sensor_configs": 0, "slpi_registry_files": 0,
              "fastrpc_dsp_libs": 0, "camera_bins": [], "dtbo": {}}

    for stem, dst in {"adsp": board_fw / "adsp.mbn", "cdsp": board_fw / "cdsp.mbn", "slpi": board_fw / "slpi.mbn",
                      "a650_zap": board_fw / "a650_zap.mbn", "venus": board_fw / "venus.bin"}.items():
        direct = find_all(args.raw, dst.name)
        if direct:
            shutil.copy2(direct[0], dst); report["squashed_pil"].append(dst.name); continue
        for mdt in find_all(args.raw, f"{stem}.mdt"):
            if squash_mdt_to_mbn(mdt, dst):
                report["squashed_pil"].append(dst.name); break

    for gpu_fw in ["a650_sqe.fw", "a650_gmu.bin"]:
        found = find_all(args.raw, gpu_fw)
        if found: shutil.copy2(found[0], qcom_fw / gpu_fw)

    for ta in ["cmnlib", "cmnlib64", "goodixfp64", "goodixfp", "keymaster64", "gatekeeper64", "widevine", "haventkn"]:
        for f in find_all(args.raw, f"{ta}.*"): shutil.copy2(f, qsee_fw / f.name)
        mdt, mbn = qsee_fw / f"{ta}.mdt", qsee_fw / f"{ta}.mbn"
        if mdt.exists() and not mbn.exists() and squash_mdt_to_mbn(mdt, mbn):
            report["squashed_qsee"].append(mbn.name)

    cfg_groups = find_all(args.raw, "goodix_cfg_group.bin")
    wrote_goodix = False
    if cfg_groups:
        shutil.copy2(cfg_groups[0], goodix_fw / "goodix_cfg_group.bin")
        for pkg in slice_goodix_cfg_group(cfg_groups[0].read_bytes()):
            sname = f"j716f_sid{pkg['sensor_id']}_type{pkg['cfg_type']}_cfg.bin"
            (goodix_fw / sname).write_bytes(pkg["payload"])
            report["goodix_configs"].append({"file": sname, "len": len(pkg["payload"]), "sum8_ok": pkg["sum8_ok"]})
            if pkg["cfg_type"] == 1 and pkg["sum8_ok"] and not wrote_goodix:
                (goodix_fw / "j716f_cfg.bin").write_bytes(pkg["payload"]); wrote_goodix = True
    if not wrote_goodix and args.fallback_goodix and args.fallback_goodix.exists():
        shutil.copy2(args.fallback_goodix, goodix_fw / "j716f_cfg.bin")

    for wf in ["amss.bin", "m3.bin", "regdb.bin"]:
        matches = find_all(args.raw, wf)
        if matches: shutil.copy2(matches[0], ath_fw / wf)
    if not (ath_fw / "amss.bin").exists():
        wmdsp = find_all(args.raw, "wlanmdsp.mbn")
        if wmdsp: shutil.copy2(wmdsp[0], ath_fw / "amss.bin")
        else:
            for mdt in find_all(args.raw, "wlanmdsp.mdt"):
                if squash_mdt_to_mbn(mdt, ath_fw / "amss.bin"): break

    bdf_entries, default_bdf = [], None
    for bdf in find_all(args.raw, "bdwlan*"):
        bdata = bdf.read_bytes()
        if len(bdata) < 1024: continue
        m_ext = re.match(r"bdwlan\.([eb])([0-9a-fA-F]+)$", bdf.name)
        if m_ext:
            bid = int(m_ext.group(2), 16)
            for n in [f"bus=pci,qmi-chip-id=0,qmi-board-id={bid}",
                      f"bus=pci,vendor=17cb,device=1101,subsystem-vendor=17cb,subsystem-device=0108,qmi-chip-id=0,qmi-board-id={bid}"]:
                bdf_entries.append((n, bdata))
            report["ath11k_boards"].append(f"{bdf.name} -> qmi-board-id={bid}")
            if default_bdf is None: default_bdf = bdata
        elif bdf.name in ("bdwlan.bin", "bdwlan.b00"):
            default_bdf = bdata
            bdf_entries.append(("bus=pci,qmi-chip-id=0,qmi-board-id=255", bdata))
            report["ath11k_boards"].append(f"{bdf.name} -> default")
    if default_bdf is not None:
        for cid in (0, 1, 2): bdf_entries.append((f"bus=pci,qmi-chip-id={cid}", default_bdf))
        (ath_fw / "board-2.bin").write_bytes(encode_ath11k_board2_bin(bdf_entries))
        (ath_fw / "board.bin").write_bytes(default_bdf)

    for btf in ["htbtfw20.tlv", "htnv20.bin"]:
        matches = find_all(args.raw, btf)
        if matches: shutil.copy2(matches[0], qca_fw / btf)

    for wmac in find_all(args.raw, "wlan_mac.bin"):
        shutil.copy2(wmac, persist_var / "wlan_mac.bin")
        m_mac = re.search(r"Intf0MacAddress\s*=\s*([0-9A-Fa-f]{12})", wmac.read_text(errors="ignore"))
        if m_mac:
            raw_hex = m_mac.group(1).lower()
            mac_colon = ":".join(raw_hex[i:i + 2] for i in range(0, 12, 2))
            report["wlan_mac"] = mac_colon
            net_dir = rootfs / "etc/systemd/network"; net_dir.mkdir(parents=True, exist_ok=True)
            (net_dir / "10-j716f-wlan.link").write_text(
                f"[Match]\nDriver=ath11k_pci\n\n[Link]\nMACAddress={mac_colon}\nNamePolicy=keep kernel database onboard slot path\n"
            )
            break

    for pat in ("*cs35l41*", "*CS35L41*"):
        for f in find_all(args.raw, pat):
            if f.suffix.lower() in (".wmfw", ".bin", ".txt", ".cal"):
                shutil.copy2(f, cirrus_fw / f.name.lower())
                report["cs35l41_dsp_files"].append(f.name.lower())
    wmfw_cands = sorted(cirrus_fw.glob("*spk*.wmfw")) or sorted(cirrus_fw.glob("*.wmfw"))
    bin_cands = sorted(cirrus_fw.glob("*spk*.bin")) or sorted(cirrus_fw.glob("*.bin"))
    if wmfw_cands:
        for ln in ["cs35l41-dsp1-spk-prot-j716f.wmfw", "cs35l41-dsp1-spk-prot.wmfw"]:
            if not (cirrus_fw / ln).exists(): (cirrus_fw / ln).symlink_to(wmfw_cands[0].name)
    if bin_cands:
        for ln in ["cs35l41-dsp1-spk-prot-j716f.bin", "cs35l41-dsp1-spk-prot.bin"]:
            if not (cirrus_fw / ln).exists(): (cirrus_fw / ln).symlink_to(bin_cands[0].name)

    audio_persist = persist_var / "audio"; audio_persist.mkdir(parents=True, exist_ok=True)
    cali_values = []
    for p in args.raw.rglob("*"):
        if p.is_file() and ("persist/audio" in p.as_posix() or "j716f_persist/audio" in p.as_posix()):
            shutil.copy2(p, audio_persist / p.name)
            txt = p.read_text(errors="ignore")
            for m in re.finditer(r"(?:cali?_?r|r0|re)[_0-9]*\s*[:=]\s*([0-9]{4,5})", txt, re.I):
                cali_values.append(int(m.group(1)))
            if not cali_values and re.fullmatch(r"\s*[0-9]{4,5}(?:\s+[0-9]{4,5}){0,3}\s*", txt):
                cali_values.extend(int(x) for x in txt.split())
    if cali_values:
        env_lines = ["# Factory Cirrus CS35L41 speaker impedance calibration"]
        for idx, prefix in enumerate(["TL", "BL", "TR", "BR"]):
            val = cali_values[idx] if idx < len(cali_values) else cali_values[-1]
            report["cs35l41_cali_r"][prefix] = val
            env_lines.append(f"CS35L41_{prefix}_CALI_R={val}")
        (audio_persist / "cs35l41-cal.env").write_text("\n".join(env_lines) + "\n")

    sns_cfg_dst = ssc_share / "sensors/config"; sns_cfg_dst.mkdir(parents=True, exist_ok=True)
    sns_reg_dst = persist_var / "sensors/registry/registry"; sns_reg_dst.mkdir(parents=True, exist_ok=True)
    for j in find_all(args.raw, "*.json"):
        if "sensors" in j.as_posix(): shutil.copy2(j, sns_cfg_dst / j.name); report["slpi_sensor_configs"] += 1
    for rc in ("sns_reg_config", "hals.conf"):
        for f in find_all(args.raw, rc): shutil.copy2(f, ssc_share / "sensors" / f.name)
    for p in args.raw.rglob("*"):
        if p.is_file() and "sensors/registry" in p.as_posix():
            shutil.copy2(p, sns_reg_dst / p.name); report["slpi_registry_files"] += 1
    for sub in ("adsp", "cdsp", "sdsp"): (ssc_share / "dsp" / sub).mkdir(parents=True, exist_ok=True)
    for p in args.raw.rglob("*.so"):
        ap_str = p.as_posix()
        if "/dsp/adsp/" in ap_str or "/dsp/sdsp/" in ap_str:
            shutil.copy2(p, ssc_share / "dsp/adsp" / p.name)
            shutil.copy2(p, ssc_share / "dsp/sdsp" / p.name)
            report["fastrpc_dsp_libs"] += 1
        elif "/dsp/cdsp/" in ap_str:
            shutil.copy2(p, ssc_share / "dsp/cdsp" / p.name); report["fastrpc_dsp_libs"] += 1

    etc_sensors = rootfs / "etc/sensors"; etc_sensors.parent.mkdir(parents=True, exist_ok=True)
    etc_sensors.symlink_to("/usr/share/qcom/sm8250/LENOVO/J716F/sensors")

    dtbo_candidates = sorted(args.backups.glob("dtbo*.img"))
    if dtbo_candidates:
        report["dtbo"] = recover_dtbo_hardware(dtbo_candidates[0], args.out)
    else:
        (args.out / "j716f-dtbo-recovered.dtsi").write_text("/* Live DT already synced into sm8250-lenovo-j716f.dts */\n")

    cam_persist = persist_var / "camera"; cam_persist.mkdir(parents=True, exist_ok=True)
    for pat in ("com.qti.sensormodule.*.bin", "com.qti.tuned.*.bin"):
        for f in find_all(args.raw, pat): shutil.copy2(f, cam_persist / f.name); report["camera_bins"].append(f.name)

    lc_dir = rootfs / "usr/share/libcamera/ipa/simple"; lc_dir.mkdir(parents=True, exist_ok=True)
    for sy, bl in [("ov13b10.yaml", 4096), ("gc5035.yaml", 1024), ("s5k4h7.yaml", 4096)]:
        (lc_dir / sy).write_text(f"%YAML 1.1\n---\nversion: 1\nalgorithms:\n  - BlackLevel:\n      black_level: {bl}\n  - Awb:\n  - Agc:\n...\n")

    gki_copy_pairs = []
    for src_dir, dst_rel in [(board_fw, "vendor/firmware"), (qcom_fw, "vendor/firmware"), (cirrus_fw, "vendor/firmware"),
                             (goodix_fw, "vendor/firmware/goodix"), (qsee_fw, "vendor/firmware"),
                             (qca_fw, "vendor/bt_firmware/image"), (ath_fw, "vendor/firmware/ath11k/QCA6390/hw2.0"),
                             (sns_cfg_dst, "vendor/etc/sensors/config")]:
        for fp in sorted(src_dir.glob("*")):
            if fp.is_file() and not fp.is_symlink():
                rel_out = f"proprietary/{dst_rel}/{fp.name}"
                out_p = gki_vendor / rel_out; out_p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(fp, out_p)
                gki_copy_pairs.append((rel_out, f"$(TARGET_COPY_OUT_VENDOR)/{dst_rel[len('vendor/'):]}/{fp.name}"))
    mk_lines = ["# Auto-generated for Android 17 GKI (android17-6.18)", "PRODUCT_COPY_FILES += \\"]
    for i, (sr, dv) in enumerate(gki_copy_pairs):
        mk_lines.append(f"    vendor/lenovo/j716f/{sr}:{dv}" + (" \\" if i + 1 < len(gki_copy_pairs) else ""))
    gki_vendor.mkdir(parents=True, exist_ok=True)
    (gki_vendor / "j716f-vendor-blobs.mk").write_text("\n".join(mk_lines) + "\n")

    tar_path = args.out / "j716f-linux-firmware-rootfs.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tf:
        for item in sorted(rootfs.iterdir()): tf.add(item, arcname=item.name)
    (args.out / "extraction-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    main()
