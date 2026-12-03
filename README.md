# AIMING-LEONIDA

Tuning work for running **GTA VI (Xbox Series build)** on Windows through a port layer, targeting a **10 GB RDNA 2 card** (RX 6750 GRE) at the Series S profile.

This repository holds **patches, measurements and a keyboard layout — no game files, no engine source, no binaries.**

| | |
|---|---|
| Engine | [Darner](https://codefloe.com/TrustNo1/Darner) (TrustNo1's fork of the VIctory line), GPL-3.0-or-later |
| Second engine studied | [ReVIctory](https://github.com/ReTerryDavis/ReVIctory) v0.2.0, GPL-3.0-or-later |
| Target picture | 1280×720 rendered → 1920×1080 shown, PC FSR 3.1 upscaling, FSR 3 frame generation 2× |
| Measured result | **22–23 rendered fps → 45–46 shown**, 0 device removals |

---

## What is here

```
patches/
  01-fsr-without-the-loader.patch        the headline finding (see below)
  02-frame-generation-without-dlss.patch
  03-detail-rs-for-darner.patch
  04-revictory-play-ps1.patch
findings/
  fsr-without-the-loader.md
  join-parts-device-removal.md
  soft-pages-stall.md
  hudless-cost.md
tools/
  peexports.py       dump a PE export table (how the loader was proven redundant)
  verify-sites.py    check every code site against the title image, without running it
  budget.py          frame-time budget and regression over a log directory
  spikes.py          isolate frame-time spikes and their cause
bindings.ini         GTA V style keyboard and mouse for Darner
PLAY.bat             launcher used by the pack
```

The ready-to-run pack (engine binary, FidelityFX DLLs, warmed caches) is a **Release asset**, not part of this repository: it is 1.75 GB and contains no source.

---

## Findings

### 1. FSR frame generation does not need AMD's loader — and loading it breaks the game's own upscaler

Darner loaded `amd_fidelityfx_loader_dx12.dll` to reach the FidelityFX entry points, then took `ffxCreateContext / ffxDestroyContext / ffxConfigure / ffxDispatch / ffxQuery` from it.

Both DLLs export **the same five symbols**:

```
amd_fidelityfx_framegeneration_dx12.dll  (5 exports)
    ffxConfigure  ffxCreateContext  ffxDestroyContext  ffxDispatch  ffxQuery
amd_fidelityfx_loader_dx12.dll           (5 exports)
    ffxConfigure  ffxCreateContext  ffxDestroyContext  ffxDispatch  ffxQuery
```

(Dump them yourself: `python tools/peexports.py <dll>`.)

So the loader is redundant. Loading it is also what the engine's own notes describe as *"the title's FidelityFX then left with AMD's files"* — the title loses its own upscaler. `patches/01` loads the effect DLL alone and reaches the same five symbols from it.

**Why it matters:** FSR 3 frame generation reads the depth and motion vectors of whatever upscaling runs. On an AMD card with no DLSS, the title's own FidelityFX upscaling is that upscaling — and it only keeps working if the loader is not loaded beside it.

### 2. `VICTORY_JOIN_PARTS=8` removes the GPU device on RDNA 2, and the launcher still set it

ReVIctory's upstream PR #19 identified `VICTORY_JOIN_PARTS=8` as the cause of device removals on an RX 6800 XT, and removed it from the launcher — but `scripts/play.ps1:229` still applied it on every run that did not pass `-Safe`:

```powershell
} else {
    $settings.VICTORY_THIN = '1'; $settings.VICTORY_JOIN_PARTS = '8'; $settings.VICTORY_UPLOAD_AHEAD = '1'
}
```

Symptom with it on, on an RX 6750 GRE:

```
[gpu] host GPU device removed after 3 submissions sent ahead (VICTORY_RELAY=1) of 17 lists
device removed: 应用程序进行了无效的调用 (0x887A0001)
[play] victory.exe exited with 0x887A0005 (the host GPU device was lost)
```

With the line removed: 192 s, then 15+ min, no removals. `patches/04` contains the removal.

### 3. The software page table stalls the whole pipeline in the city

ReVIctory 0.2.0's default streaming path (`VICTORY_SOFT_PAGES=1`) copies each remapped page at **4.6 ms** under load, and DirectStorage stops issuing:

```
[mem]    page-mapping system calls: 192 unmappings, 74 cuts and joins, 227 mappings, 2 commits, 4612.00 a page copied
[stream] dstorage: last 9.9 s requests=13646 per_s=1381 running=11
[stream] dstorage: last 5.8 s requests=1     per_s=0    running=11     ← 5.8 s with nothing new
[gpu]    1.4 fps | 717.7ms (prep 631.9ms, ...)
```

`-NoSoftPages` (the 2026-11-27 path, kept as a fallback) removed it: no frame over 150 ms across a 192 s run.

### 4. Keeping the HUD out of interpolation costs 10–17 ms a frame

ReVIctory PR #11 keeps the subtitle band and minimap out of generated frames by handing frame generation the base display plane. Measured on this card:

| `VICTORY_FRAMEGEN_HUDLESS` | readback per frame | HUD |
|---|---|---|
| `1` (on) | **10–17 ms** | clean |
| `0` (off) | 9–16 ms | subtitles and minimap flicker |

Note the second row: turning it off did **not** recover the time — the cost is in PR #19's separate `ExecuteCommandLists` call, not in the HUD-less copy. It is the price of not losing the device.

### 5. Frame-time budget: only one CPU term reaches the frame

Regression over 792 frames from one configuration (18 runs):

```
ms = 33.07 + 0.293·prep + 0.943·back + 2.76·kdraws      R² = 0.391
```

- `prep` (submit-thread preparation) transfers at **0.29** — three quarters of it is hidden behind the card
- `copying back` transfers at **0.94** — almost one to one
- every 1000 draws costs **2.76 ms**

So the lever that looks biggest (preparation) is the one that moves the frame least; the copying back is the one that reaches it. Reproduce with `tools/budget.py`.

---

## Using the patches

Against the exact commits they were cut from:

```bash
# Darner, commit 28ef3dd
cd darner
git apply /path/to/patches/01-fsr-without-the-loader.patch
git apply /path/to/patches/02-frame-generation-without-dlss.patch
git apply /path/to/patches/03-detail-rs-for-darner.patch

# ReVIctory v0.2.0, commit 631b2ed with PR #11 and #19 merged
cd ReVIctory
git apply /path/to/patches/04-revictory-play-ps1.patch
```

`bindings.ini` goes beside the engine; `--set DARNER_MNK_BINDINGS=<path>` points at it.

---

## Credits

- **TrustNo1 / Darner** — the engine these patches are for. Its device-removal work, its `mousehook.rs` and its `detail` switches are the foundation.
- **ReTerryDavis / ReVIctory** — v0.2.0, and PRs #11 (SAVillena) and #19 (YamoriCou) whose findings 2 and 4 build on.
- **Marvisak / VIctory** and the forks named in ReVIctory's credits — the loader, the D3D12 back end, the shader recompiler.
- The `detail.rs` site table in `patches/03` originates in VIctory's `victory-loader`; what is new here is the port to Darner's loader structure (it has no `resolution::Site`), the two-prefix environment handling, and the keep-alive thread.

Licensed GPL-3.0-or-later, as both engines are. See `LICENSE`.

**This repository contains no game code, no game assets and no binaries of either engine.**
