import struct, sys

def exports(path):
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    assert d[pe:pe+4] == b"PE\0\0"
    nsec = struct.unpack_from("<H", d, pe+6)[0]
    opt = pe + 24
    magic = struct.unpack_from("<H", d, opt)[0]
    dd = opt + (112 if magic == 0x20b else 96)
    edir_rva, edir_sz = struct.unpack_from("<II", d, dd)
    sec = opt + struct.unpack_from("<H", d, pe+20)[0]
    secs = []
    for i in range(nsec):
        s = sec + i*40
        name = d[s:s+8].rstrip(b"\0").decode("latin1")
        vsize, vaddr, rsize, raddr = struct.unpack_from("<IIII", d, s+8)
        secs.append((vaddr, max(vsize, rsize), raddr, name))
    def off(rva):
        for vaddr, size, raddr, name in secs:
            if vaddr <= rva < vaddr + size:
                return raddr + (rva - vaddr)
        raise ValueError(hex(rva))
    e = off(edir_rva)
    nnames = struct.unpack_from("<I", d, e+24)[0]
    names_rva = struct.unpack_from("<I", d, e+32)[0]
    out = []
    for i in range(nnames):
        r = struct.unpack_from("<I", d, off(names_rva)+4*i)[0]
        p = off(r)
        end = d.index(b"\0", p)
        out.append(d[p:end].decode("latin1"))
    return out

for p in [r"F:\leonida\ReVIctory-main\ReVIctory-main\bin\fidelityFX-2.4.0\amd_fidelityfx_framegeneration_dx12.dll",
          r"F:\leonida\ReVIctory-main\ReVIctory-main\bin\fidelityFX-2.4.0\amd_fidelityfx_loader_dx12.dll"]:
    try:
        names = exports(p)
        print(f"=== {p.split(chr(92))[-1]}  ({len(names)} exports)")
        for n in names:
            print("   ", n)
    except Exception as ex:
        print("!!", p, ex)
