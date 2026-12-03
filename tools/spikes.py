import re, glob, os, statistics as st
LOGDIR = os.environ.get("LOG_DIR") or (sys.argv[1] if len(sys.argv) > 1 else r"<your engine log folder>")
p = max(glob.glob(os.path.join(LOGDIR, "darner-play-*.log")), key=os.path.getmtime)
R = re.compile(r"(?P<fps>[\d.]+) fps, (?P<ms>[\d.]+) ms/frame \((?P<prep>[\d.]+) preparing: copies (?P<cop>[\d.]+) ms (?P<copmb>[\d.]+) MB, textures (?P<tex>[\d.]+) ms (?P<texmb>[\d.]+) MB; (?P<gpu>[\d.]+) on the GPU; (?P<back>[\d.]+) copying back (?P<backmb>[\d.]+) MB\).*?(?P<dr>[\d,]+) draws/frame")
rows = []
for line in open(p, encoding="utf-8", errors="replace"):
    m = R.search(line)
    if m:
        rows.append({k: float(m.group(k).replace(",", "")) if k != "dr" else float(m.group("dr").replace(",", "")) for k in ("fps","ms","prep","cop","tex","gpu","back","dr")})
print("log:", os.path.basename(p), " frames:", len(rows))
if not rows: raise SystemExit
ms = sorted(r["ms"] for r in rows)
n = len(ms)
def q(f): return ms[min(n-1, int(n*f))]
print(f"  ms    p50 {q(.5):6.1f}  p90 {q(.9):6.1f}  p95 {q(.95):6.1f}  p99 {q(.99):6.1f}  max {ms[-1]:6.1f}")
for k in ("prep","dr","cop","tex"):
    v = sorted(r[k] for r in rows)
    print(f"  {k:<5} p50 {v[n//2]:7.1f}  p95 {v[int(n*.95)]:7.1f}  max {v[-1]:7.1f}")
spikes = [r for r in rows if r["ms"] > 55]
print(f"\nframes over 55 ms: {len(spikes)} of {n}  ({100*len(spikes)/n:.1f}%)")
print(f"{'#':>4} {'ms':>7} {'prep':>7} {'draws':>7} {'cop':>6} {'tex':>6} {'back':>6}")
for i, r in enumerate(spikes[:25]):
    print(f"{i:>4} {r['ms']:7.1f} {r['prep']:7.1f} {r['dr']:7.0f} {r['cop']:6.1f} {r['tex']:6.1f} {r['back']:6.1f}")
if spikes:
    norm = [r for r in rows if r["ms"] <= 45]
    print(f"\nmean draws  normal {st.mean([r['dr'] for r in norm]):7.0f}   spike {st.mean([r['dr'] for r in spikes]):7.0f}")
    print(f"mean prep   normal {st.mean([r['prep'] for r in norm]):7.1f}   spike {st.mean([r['prep'] for r in spikes]):7.1f}")
