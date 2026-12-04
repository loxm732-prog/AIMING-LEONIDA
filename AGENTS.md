# AGENTS.md 鈥?set this up from scratch

You are helping someone run an **Xbox Series title natively on Windows** through the
Darner port layer, using the patches in this repository. Work the steps in order. Each
step ends with a command whose output tells you whether to continue.

**Do not skip the checks.** Three of the four patches exist because skipping the check
produced a crash that takes 20 minutes to diagnose and 3 minutes to avoid.

---

## Ground rules

1. **The user must already own the game.** You are not to obtain, download, locate or
   suggest ways to obtain it. If `game_scarlett_master.exe` is not on disk, stop and say
   so.
2. **Never write to `C:`.** Everything 鈥?clone, build, cache, data, logs 鈥?goes on the
   same drive as the game. The engine defaults to `%LOCALAPPDATA%` and must be pointed
   elsewhere with environment variables (step 4).
3. **One instance at a time.** Two engines or two copies running at once corrupts the
   pipeline cache, and rebuilding it costs an hour.
4. **Do not commit or upload caches.** They are 1.7 GB and derived from the game.

---

## Step 0 鈥?read the host requirements

`docs/requirements.md`. The short version: Windows 10/11 x64, an AVX2 CPU, a D3D12 GPU
with SM 6.6 and mesh shaders, 32 GB RAM, Rust 1.98.1, MSVC build tools.

**On an NVIDIA RTX card, stop and read docs/nvidia.md first.** It replaces steps 1 and 5-7 below: DLSS takes the upscaler's place, the AMD FidelityFX DLLs are not used, and frame generation needs RTX 40 plus hardware-accelerated GPU scheduling.

**Check the GPU vendor.** The frame generation path in patch 01 needs AMD's FidelityFX
DLLs. It was only measured on AMD RDNA 2. On NVIDIA the engine has its own DLSS path
that these patches do not touch.

---

## Step 1 鈥?clone and pin

```bash
git clone https://codefloe.com/TrustNo1/Darner darner
cd darner && git checkout 28ef3dd
```

> If `codefloe.com` is unreachable, the repository has been taken down. Stop and tell the
> user: the patches cannot be applied without it, and this repository intentionally does
> not redistribute it.

**Verify:**

```bash
git rev-parse --short HEAD      # must print 28ef3dd
```

---

## Step 2 鈥?apply the three Darner patches

```bash
git apply --check /path/to/patches/01-fsr-without-the-loader.patch
git apply --check /path/to/patches/02-frame-generation-without-dlss.patch
git apply --check /path/to/patches/03-detail-rs-for-darner.patch
```

**All three must pass `--check` before any `apply`.** If one fails, the checkout is not
`28ef3dd` 鈥?do not force it, do not `-3`, do not hand-edit the hunks.

Then apply them, in order, plain `git apply`.

**Verify:**

```bash
git status --porcelain        # exactly six files: play.rs, run.rs, streamline.rs, fsr.rs, lib.rs, detail.rs
git diff --stat               # ~810 insertions, 17 deletions
```

---

## Step 3 鈥?build

```bash
export CARGO_HOME=/path/on/the/same/drive/cargo
export RUSTUP_HOME=/path/on/the/same/drive/rustup
cargo build --profile diag -p darner --target-dir /path/on/the/same/drive/build
```

`diag` inherits `release` and is what every measurement in this repository was made
with. Expect **3鈥? minutes** and a ~20 MB binary at `<target-dir>/diag/darner.exe`.

**Verify:** the last line says `Finished` and that path exists.

---

## Step 4 鈥?point the engine at its folders

Set these before the first run. Every one of them keeps data off `C:`.

```
DARNER_HOME            = <pack>/home
DARNER_CACHE_DIR       = <pack>/cache        # shaders and pipelines, 1.7 GB when warm
DARNER_DATA_DIR        = <pack>/data         # saves
DARNER_GAME_DIR        = <folder holding game_scarlett_master.exe>
DARNER_FIDELITYFX_DIR  = <folder with amd_fidelityfx_upscaler_dx12.dll
                                  and amd_fidelityfx_framegeneration_dx12.dll>
```

`docs/requirements.md` says where the FidelityFX DLLs come from and how to check their
signatures. They are **not** in this repository.

---

## Step 5 鈥?translate the shaders (once, ~5 minutes)

```bash
"<target-dir>/diag/darner.exe" play "<game>/game_scarlett_master.exe" --preload
```

**Verify:** the log ends with a non-zero count and `0 do not translate` or a small
number. If it reports hundreds untranslatable, the game build does not match and the
patches will not work either.

---

## Step 6 鈥?warm the pipelines (once, 15鈥?0 minutes)

```bash
"<target-dir>/diag/darner.exe" warm
```

Long-lived worker processes compile pipelines in RAM and write the library once at the
end. **While it runs, the cache files do not grow 鈥?only CPU climbs.** Do not interrupt
it on the grounds that "nothing is happening"; check CPU time instead:

```powershell
Get-Process victory,darner | Measure-Object CPU -Sum     # should climb steadily
```

**Verify:** `warm-bad.txt` in `DARNER_CACHE_DIR/pipelines` should be **0 bytes**. A
non-zero size means some pipelines failed and the game will hit `pipe=N making` at
runtime.

---

## Step 7 鈥?play

```
darner.exe play "<game>/game_scarlett_master.exe" ^
  --series-s --dlss off --fps 30 --framegen 2 --fg-type fsr ^
  --set DARNER_MNK=1 ^
  --set DARNER_NATIVE_MOUSE=1 ^
  --set DARNER_BINDINGS_ONLY=1 ^
  --set DARNER_MNK_BINDINGS=<pack>/bindings.ini ^
  --set DARNER_LOD_SCALE=0.35 ^
  --set DARNER_SMALL_CULL=2.5 ^
  --set DARNER_VEHICLE_LOD_BIAS=0.5 ^
  --set DARNER_LOW_SHADOWS=512 ^
  --set DARNER_SHADOW_CASCADES=3
```

**`--set` is not the same as a shell `set`.** The launcher strips every `DARNER_*`
variable it does not keep, *then* writes its own map back. A variable exported in the
shell is deleted; a `--set` lands in that map and survives. This is the single most
common way this setup fails silently 鈥?the switches look right and do nothing.

**Verify, in the log:**

| Line | Means |
|---|---|
| `native mouse camera hook installed` | the 1:1 camera is in; without it the mouse is a smoothed stick |
| `FidelityFX frame generation: signed SDK libraries loaded` | patch 01 worked |
| `our swap chain is FidelityFX's frame interpolation swap chain width=1920` | frame generation owns presentation |
| `N of N frames generated` | it is actually generating |
| `detail: patched site=鈥 脳 5 | patch 03 applied all five sites |
| `x.x fps, y.y ms/frame` | target is **22鈥?3 fps rendered, 45鈥?6 shown** |

---

## Failure table

| Symptom | Cause | Fix |
|---|---|---|
| `Error: 4K PC upscaling requires Series X mode` | upstream gate, not our patch | patch 02 missing, or applied to the wrong commit |
| Starts, then exits at the boot screens with `0x80000003 at +0x2219650` | the title lost its upscaler | patch 01 not applied, or a loader DLL is still being loaded |
| `FidelityFX frame generation was asked for 鈥?but the run has no PC FSR upscaler` | `--fg-type fsr` without `--dlss off` handling, or patch 02 missing | re-check step 2 |
| Device removed, `0x887A0005` / `0x887A0001`, 3鈥? min in | two submissions joined | on ReVIctory: `JOIN_PARTS` still set (patch 04). On Darner: report it |
| One frame of 700 ms, then normal | software page table | `-NoSoftPages` (ReVIctory only) |
| Switches have no effect | exported instead of `--set` | see step 7 |
| `pipe=1138 making` forever, draws dropped | pipelines were never warmed | step 6 |
| Subtitle band and minimap flicker | HUD-less capture off | `VICTORY_FRAMEGEN_HUDLESS=1` (ReVIctory) |
| 10 fps, GPU at 100% | something else holds the card | close browsers, Discord, recorders |

---

## What to expect, and what not to

On the reference machine (`docs/requirements.md`): **22鈥?3 rendered, 45鈥?6 shown** at
1280脳720 鈫?1920脳1080 with 382 m detail. In the city, `draws` doubles and the rendered
rate drops to 14鈥?6; that is the geometry, not a bug.

Do not promise the user more than that. Do not tune `VICTORY_LOD_SCALE` upward to buy
picture 鈥?it is the one switch that costs frames directly.
