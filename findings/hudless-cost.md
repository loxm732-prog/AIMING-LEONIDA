# What keeping the HUD out of interpolation costs

## Background

ReVIctory PR #11 (SAVillena) keeps the subtitle band, phone and minimap out of generated frames. On
Series S the title draws its interface on a **separate display plane**, and the presenter composes
the two; so the PR hands frame generation the base plane — which is the picture without the UI —
instead of a captured copy.

Without it the log reads `0 of them with the HUD-less picture` and the HUD is interpolated: it
flickers and smears. With it, `N of N` every window.

## What it costs on this card

Measured on an RX 6750 GRE at 1280×720 → 1920×1080, 14–20 rendered fps, `draws` 3 700–11 500.

| `VICTORY_FRAMEGEN_HUDLESS` | `readback` per frame | frame | HUD |
|---|---|---|---|
| `1` (on) | **10–17 ms** | 63–74 ms | clean |
| `0` (off) | 9–16 ms | 63–92 ms | subtitles and minimap flicker |

Source runs: `play-...-194242` (on), `play-...-202234` (off) on the same machine and profile.

## What the numbers say

Turning the HUD-less picture **off did not recover the time.** The 9–16 ms stays, which means the
readback is not the base-plane copy.

It is the separate `ExecuteCommandLists` call PR #19 introduced for the card compare — the change
that stopped the device removals. That is the trade: **10–17 ms of readback a frame buys a run that
does not lose its device**, and the HUD-less picture rides along on the same path for free.

The engine's author measured 18–19 rendered fps with the same PR on an RX 6700 XT; the extra time
here is most likely the 10 GB card's tighter memory, not the PR.

## Recommendation

Leave `VICTORY_FRAMEGEN_HUDLESS` on. Off costs the same and looks worse.
