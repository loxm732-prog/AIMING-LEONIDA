"""Frame-time budget analysis over every play-*.log.

Answers three questions the handoff does not:
  1. How much of a frame is CPU (preparing + copying back) vs the card?
  2. Does CPU time actually enter the critical path (regression coefficient)?
  3. How big is run-to-run drift with the same binary and the same switches?
"""

import re
import statistics as st
import glob
import os
from collections import defaultdict

LOGDIR = os.environ.get("LOG_DIR") or (sys.argv[1] if len(sys.argv) > 1 else r"<your engine log folder>")

RE_FRAME = re.compile(
    r"^(?P<ts>\S+)\s+INFO\s+\S+:\s+(?P<fps>[\d.]+) fps, (?P<ms>[\d.]+) ms/frame "
    r"\((?P<prep>[\d.]+) preparing.*?copies (?P<cop>[\d.]+) ms (?P<copmb>[\d.]+) MB, "
    r"textures (?P<tex>[\d.]+) ms (?P<texmb>[\d.]+) MB; (?P<gpu>[\d.]+) on the GPU; "
    r"(?P<back>[\d.]+) copying back (?P<backmb>[\d.]+) MB\).*? "
    r"(?P<dr>[\d,]+) draws/frame"
)
RE_CLOCK = re.compile(
    r"nothing of ours queued (?P<idle>[\d.]+) ms \(the card about (?P<busy>[\d.]+)% busy by this count\), "
    r"(?P<work>[\d.]+) ms of that while the submitting thread was working.*?"
    r"stood waiting for the card (?P<wait>[\d.]+) ms"
)
RE_LOD = re.compile(r'detail: patched site=0x\S+ what="world LOD scale" value="(?P<s>[\d.]+) \((?P<m>\d+) m\)"')
RE_CULL = re.compile(r'detail: patched site=0x\S+ what="small-object cull threshold" value="(?P<v>[\d.]+)"')
RE_VEH = re.compile(r'detail: patched site=0x\S+ what="vehicle LOD bias" value="(?P<v>[\d.]+)"')
RE_SHD = re.compile(r'detail: patched site=0x\S+ what="shadow map resolution" value="(?P<v>\d+)px"')
RE_CAS = re.compile(r'detail: patched site=0x\S+ what="shadow cascade count" value="(?P<v>\d+)"')


def loads():
    out = []
    for path in sorted(glob.glob(os.path.join(LOGDIR, "play-*.log"))):
        cfg = {"lod": 1.0, "metres": 1000, "cull": 1.0, "veh": 0.0, "shd": None, "cas": None}
        frames = []
        cur = None
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = RE_LOD.search(line)
                if m:
                    cfg["lod"] = float(m.group("s"))
                    cfg["metres"] = int(m.group("m"))
                    continue
                m = RE_CULL.search(line)
                if m:
                    cfg["cull"] = float(m.group("v"))
                    continue
                m = RE_VEH.search(line)
                if m:
                    cfg["veh"] = float(m.group("v"))
                    continue
                m = RE_SHD.search(line)
                if m:
                    cfg["shd"] = int(m.group("v"))
                    continue
                m = RE_CAS.search(line)
                if m:
                    cfg["cas"] = int(m.group("v"))
                    continue
                m = RE_FRAME.match(line)
                if m:
                    cur = {
                        "ts": m.group("ts"),
                        "ms": float(m.group("ms")),
                        "prep": float(m.group("prep")),
                        "cop": float(m.group("cop")),
                        "tex": float(m.group("tex")),
                        "gpu": float(m.group("gpu")),
                        "back": float(m.group("back")),
                        "backmb": float(m.group("backmb")),
                        "dr": float(m.group("dr").replace(",", "")),
                        "idle": None, "busy": None, "work": None, "wait": None,
                    }
                    frames.append(cur)
                    continue
                m = RE_CLOCK.search(line)
                if m and cur is not None and cur["idle"] is None:
                    cur["idle"] = float(m.group("idle"))
                    cur["busy"] = float(m.group("busy"))
                    cur["work"] = float(m.group("work"))
                    cur["wait"] = float(m.group("wait"))
        name = os.path.basename(path)
        day = name[5:13]
        out.append({"name": name, "day": day, "cfg": cfg, "frames": frames})
    return out


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else float("nan")


def ols(X, y):
    """Plain normal equations, X already includes the intercept column."""
    import numpy as np
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    ss_res = float(resid @ resid)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot else float("nan")
    return beta, r2, resid


def main():
    runs = loads()
    print("=" * 96)
    print("A. 姣忔妸涓€鎶婁竴琛岋細閰嶇疆 + 涓栫晫鍐呭抚鐨?6k-8k 涓綅鏁?)
    print("=" * 96)
    print(f"{'log':<22}{'LOD':>6}{'m':>6}{'cull':>6}{'veh':>5}{'shd':>6}{'cas':>4}"
          f"{'n6k':>5}{'ms':>8}{'prep':>7}{'back':>7}{'idle':>6}{'busy':>6}{'dr':>7}")
    band = {}
    for r in runs:
        w = [f for f in r["frames"] if 6000 <= f["dr"] <= 8000]
        band[r["name"]] = w
        c = r["cfg"]
        if len(w) >= 3:
            print(f"{r['name'][5:24]:<22}{c['lod']:>6}{c['metres']:>6}{c['cull']:>6}{c['veh']:>5}"
                  f"{str(c['shd']):>6}{str(c['cas']):>4}{len(w):>5}"
                  f"{med([f['ms'] for f in w]):>8.1f}{med([f['prep'] for f in w]):>7.1f}"
                  f"{med([f['back'] for f in w]):>7.1f}{med([f['idle'] for f in w]):>6.1f}"
                  f"{med([f['busy'] for f in w]):>6.0f}{med([f['dr'] for f in w]):>7.0f}")

    print()
    print("=" * 96)
    print("B. 鍚岄厤缃唴 vs 璺ㄦ妸婕傜Щ锛堝悓涓€ exe銆佸悓涓€寮€鍏崇殑澶氭璺戯級")
    print("=" * 96)
    groups = defaultdict(list)
    for r in runs:
        w = band[r["name"]]
        if len(w) >= 3:
            c = r["cfg"]
            key = (r["day"], c["lod"], c["cull"], c["veh"], c["shd"], c["cas"])
            groups[key].append((r["name"], med([f["ms"] for f in w]), med([f["prep"] for f in w]), med([f["back"] for f in w])))
    for key, rows in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        if len(rows) >= 2:
            ms = [x[1] for x in rows]
            print(f"  day={key[0]} lod={key[1]} shd={key[4]} cas={key[5]}  n_runs={len(rows)}  "
                  f"ms spread {min(ms):.1f}..{max(ms):.1f} (螖{max(ms)-min(ms):.1f})  "
                  f"prep spread {min(x[2] for x in rows):.1f}..{max(x[2] for x in rows):.1f}  "
                  f"back spread {min(x[3] for x in rows):.1f}..{max(x[3] for x in rows):.1f}")

    print()
    print("=" * 96)
    print("C. 鍚堝苟鎵€鏈変笘鐣屽唴甯?(draws>=4000) 鐨勫洖褰掞細ms ~ prep + back + draws")
    print("=" * 96)
    rows = []
    for r in runs:
        for f in r["frames"]:
            if f["dr"] >= 4000:
                rows.append((r["day"], f))
    for label, sel in (
        ("鍏ㄩ儴", lambda d, f: True),
        ("12-02", lambda d, f: d.startswith("20261202")),
        ("12-03", lambda d, f: d.startswith("20261203")),
    ):
        sub = [f for d, f in rows if sel(d, f)]
        X = [[1.0, f["prep"], f["back"], f["dr"] / 1000.0] for f in sub]
        y = [f["ms"] for f in sub]
        beta, r2, _ = ols(X, y)
        print(f"  {label:<6} n={len(sub):<4} ms = {beta[0]:+.2f} "
              f"{beta[1]:+.3f}*prep {beta[2]:+.3f}*back {beta[3]:+.2f}*kdraws   R2={r2:.3f}")

    print()
    print("D. 鍗″繖涓庡抚鏃讹細busy% 鏄?'鎴戜滑鐨勪笢瑗垮湪鍗′笂鏈夋椿' 鐨勬瘮渚嬶紝涓嶆槸娓叉煋楗卞拰搴?)
    print("=" * 96)
    pairs = [(f["ms"], f["busy"], f["idle"], f["prep"], f["back"]) for _, f in rows if f["busy"] is not None]
    if pairs:
        import numpy as np
        a = np.array(pairs)
        print(f"  n={len(pairs)}  corr(ms, busy) = {np.corrcoef(a[:,0], a[:,1])[0,1]:+.3f}")
        print(f"  corr(ms, idle) = {np.corrcoef(a[:,0], a[:,2])[0,1]:+.3f}")
        print(f"  corr(ms, prep) = {np.corrcoef(a[:,0], a[:,3])[0,1]:+.3f}")
        print(f"  corr(ms, back) = {np.corrcoef(a[:,0], a[:,4])[0,1]:+.3f}")
        # how much of ms is accounted for
        acc = np.clip(1 - a[:,2] / a[:,0], 0, 1)
        print(f"  busy%, 鐢?idle/ms 鍙嶆帹: 涓綅 {np.median(acc)*100:.0f}%  (鏃ュ織鑷姤涓庝箣涓€鑷寸殑琛? "
              f"{np.mean(np.abs(acc*100 - a[:,1]) < 2)*100:.0f}%)")


if __name__ == "__main__":
    main()
