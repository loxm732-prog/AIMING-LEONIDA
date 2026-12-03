"""Verify every detail.rs site against the real title image, without running it.

`Site.at` is an image offset (RVA). This maps each RVA to a file offset through
the PE section table and compares the bytes. A site that matches here is a site
that will report `Done` at load; a site that does not is one that would be left
alone (and is a bug in the table, not in the title).
"""

import struct
import sys

EXE = sys.argv[1] if len(sys.argv) > 1 else r"<your game>\game_scarlett_master.exe"

# (name, rva, expected bytes)  -- copied from crates/darner-loader/src/detail.rs
SITES = [
    ("world LOD scale", 0x224360A,
     "c5 fa 10 86 d4 00 00 00 c5 fa 11 05 e6 ab f1 07"),
    ("small-object cull", 0x2243651,
     "c5 fa 10 86 0c 01 00 00 c5 fa 11 05 eb 61 60 04"),
    ("vehicle LOD bias", 0x2243720,
     "c5 fa 10 86 84 01 00 00 e8 13 bc ca 03"),
    ("shadow map resolution", 0x1CE8BB0,
     "56 57 53 48 83 ec 20 be 00 04 00 00 83 fa 03 77 0d 89 d0 4c 8d 15 2e 64 6f 04 "
     "41 8b 34 82 48 8b 7c 24 60"),
    ("shadow cascade count", 0x5705B63,
     "c7 05 cb 72 dd 02 04 00 00 00"),
    ("extended shadow distance", 0x5AD09FD,
     "c5 fa 10 86 c4 01 00 00"),
    ("4-cascade shadow distance", 0x5AD0A66,
     "c5 fa 10 86 bc 00 00 00"),
    ("grass shadows", 0x22436F4,
     "8b 8e 54 01 00 00 e8 11 81 68 03"),
    ("alpha/particle shadows", 0x5AD0A73,
     "8a 8e 50 01 00 00 e8 f2 4e 53 fa 88 05 a1 c3 a0 02 45 31 c9 8a 86 59 01 00 00 "
     "88 05 a1 c3 a0 02"),
    ("volumetric res", 0x1C9BEA0,
     "31 c0 85 c9 b9 80 00 00 00 c6 05 c4 8b 8b 06 01 0f 9f c0 c4 e2 79 f7 c9 89 05 "
     "82 57 8b 06 83 c0 07 89 0d 61 57 8b 06 89 05 5f 57 8b 06 c3"),
    ("volumetrics raymarch", 0x22436C7,
     "8b 8e 94 01 00 00 c5 f8 77 e8 cb 44 c9 03"),
    ("volumetrics lighting", 0x22436D5,
     "8b 8e 90 01 00 00 e8 d0 44 c9 03"),
    ("tree tessellation", 0x22436E9,
     "8a 8e 7c 01 00 00 e8 8c 82 c7 03"),
    ("tree quality (primary)", 0x22436FF,
     "8b 8e 78 01 00 00 e8 66 41 c7 03"),
    ("tree quality (secondary)", 0x2243715,
     "8b 8e 78 01 00 00 e8 70 82 c7 03"),
    ("foliage distance tier", 0x224370A,
     "8b 8e 80 01 00 00 e8 bb 41 c7 03"),
    ("tessellation & deepsurface", 0x2243738,
     "8b 8e 80 00 00 00 8b 96 b8 00 00 00 e8 b7 42 3c 00"),
    ("subsystem iteration tier", 0x2243767,
     "8b 4e 60 8b 96 d0 00 00 00 e8 4b 58 79 03"),
    ("world LOD distance scale", 0x4FD06CB,
     "c5 fa 10 0d 51 37 48 02 48 8b 07 c5 f2 59 c9 c5 f2 59 c8 c5 fa 11 08 c5 fa 10 0d "
     "3e 37 48 02 c5 f2 59 c9 c5 f2 59 c8 c5 fa 11 48 04 c5 fa 10 0d 2d 37 48 02 c5 f2 "
     "59 c9 c5 f2 59 c0 c5 fa 11 40 08"),
]


def sections(d):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    if d[pe:pe + 4] != b"PE\0\0":
        raise SystemExit("not a PE image")
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    opt_size = struct.unpack_from("<H", d, pe + 20)[0]
    opt = pe + 24
    magic = struct.unpack_from("<H", d, opt)[0]
    if magic != 0x20B:
        raise SystemExit(f"not PE32+ (magic {magic:#x})")
    image_base = struct.unpack_from("<Q", d, opt + 24)[0]
    sec = opt + opt_size
    out = []
    for i in range(nsec):
        s = sec + i * 40
        name = d[s:s + 8].rstrip(b"\0").decode("latin1")
        vsize, vaddr, rsize, raddr = struct.unpack_from("<IIII", d, s + 8)
        out.append((name, vaddr, max(vsize, rsize), raddr, rsize))
    return image_base, out


def main():
    d = open(EXE, "rb").read()
    image_base, secs = sections(d)
    print(f"image base {image_base:#x}, {len(secs)} sections, {len(d)} bytes on disk")
    print()
    ok = bad = outside = 0
    for name, rva, expected_hex in SITES:
        want = bytes.fromhex(expected_hex.replace(" ", ""))
        place = None
        for sname, vaddr, vsize, raddr, rsize in secs:
            if vaddr <= rva < vaddr + vsize:
                off = raddr + (rva - vaddr)
                if rva - vaddr + len(want) > rsize:
                    place = ("truncated", sname, off)
                else:
                    place = ("ok", sname, off)
                break
        if place is None:
            print(f"  OUTSIDE IMAGE   {name:<28} rva {rva:#x}")
            outside += 1
            continue
        kind, sname, off = place
        if kind == "truncated":
            print(f"  CROSSES SECTION {name:<28} rva {rva:#x} in {sname}")
            bad += 1
            continue
        got = d[off:off + len(want)]
        if got == want:
            print(f"  MATCH           {name:<28} rva {rva:#x} -> file {off:#x} ({sname})")
            ok += 1
        else:
            print(f"  DIFFERS         {name:<28} rva {rva:#x} -> file {off:#x} ({sname})")
            print(f"                  want {want.hex()}")
            print(f"                  got  {got.hex()}")
            bad += 1
    print()
    print(f"{ok} match, {bad} differ, {outside} outside -- "
          f"{'all sites will report Done' if bad == 0 and outside == 0 else 'some sites would be left alone'}")
    return 0 if bad == 0 and outside == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
