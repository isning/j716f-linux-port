#!/usr/bin/env python3
import argparse, pathlib, re, struct

def parse_fdt_nodes(data):
    magic, _, off_struct, off_strings = struct.unpack(">4I", data[:16])
    _, sz_struct = struct.unpack(">2I", data[32:40])
    if magic != 0xD00DFEED: return ""
    out, stack, p, end = [], [], off_struct, off_struct + sz_struct
    def cstr(buf, off):
        return buf[off:buf.find(b"\x00", off)].decode("utf-8", errors="replace")
    while p < end:
        tok = struct.unpack(">I", data[p:p + 4])[0]; p += 4
        if tok == 1:
            name = cstr(data, p) or "/"
            p = (data.find(b"\x00", p) + 4) & ~3
            out.append("  " * len(stack) + f"{name} {{"); stack.append(name)
        elif tok == 2:
            if stack: stack.pop()
            out.append("  " * len(stack) + "};")
        elif tok == 3:
            plen, noff = struct.unpack(">2I", data[p:p + 8]); p += 8
            val = data[p:p + plen]; p = (p + plen + 3) & ~3
            pname = cstr(data, off_strings + noff)
            if plen == 0: out.append("  " * len(stack) + f"{pname};")
            elif val[-1:] == b"\x00" and all(32 <= b < 127 or b == 0 for b in val[:-1]) and val[0] != 0:
                out.append("  " * len(stack) + f'{pname} = "' + '", "'.join(s.decode() for s in val[:-1].split(b"\x00") if s) + '";')
            elif plen % 4 == 0:
                out.append("  " * len(stack) + f"{pname} = <" + " ".join(f"0x{x:x}" for x in struct.unpack(f">{plen // 4}I", val)) + ">;")
            else:
                out.append("  " * len(stack) + f"{pname} = [" + " ".join(f"{b:02x}" for b in val) + "];")
        elif tok == 9: break
    return "\n".join(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dtbo", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("./dtbo_dump"))
    args = ap.parse_args()
    if args.dtbo and args.dtbo.exists():
        blob = args.dtbo.read_bytes(); args.out.mkdir(parents=True, exist_ok=True)
        pos = idx = 0
        while True:
            off = blob.find(b"\xd0\x0d\xfe\xed", pos)
            if off == -1: break
            tsize = struct.unpack(">I", blob[off + 4:off + 8])[0]
            ver = struct.unpack(">I", blob[off + 20:off + 24])[0]
            if 64 < tsize <= len(blob) - off and ver == 17:
                (args.out / f"dtbo_{idx:02d}.dts").write_text(parse_fdt_nodes(blob[off:off + tsize]))
                idx += 1; pos = off + tsize
            else: pos = off + 4

if __name__ == "__main__":
    main()
