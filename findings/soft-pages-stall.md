# The software page table stalls the pipeline in the city

## Symptom

One frame of 717.7 ms in an otherwise 40–90 ms run, in the city with 10 609 draws:

```
[gpu] 1.4 fps | 717.7ms (prep 631.9ms, gpu 62.5ms, readback 19.6ms) | draws=10609 | pipe=0 making, 382 dropped
```

`prep 631.9 ms` with no pipeline compiling (`pipe=0 making`) — the time is in preparation, not in
compilation.

## Where it goes

Two lines from the same second name it.

```
[mem] page-mapping system calls: 192 unmappings, 74 cuts and joins, 227 mappings, 2 commits, 4612.00 a page copied
```

**4 612 µs — 4.6 milliseconds — per page copied.** A page is 64 KiB. A few hundred mappings at that
rate is several hundred milliseconds.

```
[stream] dstorage: last 9.9 s requests=13646 per_s=1381 running=11
[stream] dstorage: last 5.8 s requests=1     per_s=0    running=11
```

The request rate falls from 1 381/s to **zero** while 11 requests sit unfinished. The streaming
pipeline is not slow, it is stopped, and the frame waits for it.

## The change

Launch with `-NoSoftPages`: the 2026-11-27 11:55 streaming path, which the engine keeps as a
fallback (README, "Streaming"). It confirms itself in the log:

```
[mem] streaming as at 2026-11-27 11:55: the page copier, the title's maps, DirectStorage and textures copied back of that build
```

## Result

| | soft page table | `-NoSoftPages` |
|---|---|---|
| frames over 150 ms | 1 × 717.7 ms in 3 min | **none in 192 s** |
| frames over 90 ms | seen | 1 × 91.7 ms |
| DirectStorage | stops, 5.8 s with no request | 2 311–2 812 requests/s throughout |

The cost of the change is `readback`, which rose from 11–15 ms to 11–19 ms — but the stall, which
is what a player feels, is gone.

## Not tried

Raising the thresholds inside the soft page table (its own switches) instead of switching path
entirely. If it can be made to copy pages faster, this becomes a tuning question rather than a
choice of path.
