# INSTALL.md — by hand

The same steps as `AGENTS.md`, written for a person. If you are an AI assistant, use
`AGENTS.md` instead; it has the verification commands inline.

Total wall time on the reference machine: **~25 minutes plus the pipeline warm**.

---

## 0 · Check you have what is needed

Read `docs/requirements.md`. Two things decide whether this works at all:

- **an AMD GPU.** The frame-generation path here is AMD FidelityFX. It was never tested on
  NVIDIA.
- **your own copy of the game**, in a folder that holds `game_scarlett_master.exe`.
  Nothing in this repository obtains one.

---

## 1 · Get Darner at the right commit

```bash
git clone https://codefloe.com/TrustNo1/Darner darner
cd darner
git checkout 28ef3dd
git rev-parse --short HEAD      # must print 28ef3dd
```

If `codefloe.com` is gone, stop. The patches are diffs against that tree; without it
there is nothing to apply them to, and this repository deliberately does not carry a
copy of someone else's source.

---

## 2 · Apply the patches

```bash
P=/path/to/this/repo/patches
git apply --check $P/01-fsr-without-the-loader.patch
git apply --check $P/02-frame-generation-without-dlss.patch
git apply --check $P/03-detail-rs-for-darner.patch
```

**The three `--check` calls must all succeed before you apply anything.** A failure means
the checkout is not `28ef3dd`. Do not force it, do not hand-edit hunks.

```bash
git apply $P/01-fsr-without-the-loader.patch
git apply $P/02-frame-generation-without-dlss.patch
git apply $P/03-detail-rs-for-darner.patch
git status --porcelain          # six files
```

The six: `apps/darner/src/play.rs`, `apps/darner/src/run.rs`,
`crates/darner-gpu/src/streamline.rs`, `crates/darner-gpu/src/streamline/fsr.rs`,
`crates/darner-loader/src/lib.rs`, `crates/darner-loader/src/detail.rs` (new, 733 lines).

---

## 3 · Build

```bash
export CARGO_HOME=<same drive>/cargo
export RUSTUP_HOME=<same drive>/rustup
cargo build --profile diag -p darner --target-dir <same drive>/build
```

3–5 minutes. Output: `<target-dir>/diag/darner.exe`, about 20 MB.

`diag` inherits `release` and is the build every number in this repository was measured
with. Use it while setting up; you can build `--release` later for playing.

---

## 4 · Lay out the folders

Make one folder for the whole thing — say `D:\AIMING-LEONIDA` — and set these before the
first run:

```
DARNER_HOME            D:\AIMING-LEONIDA\home
DARNER_CACHE_DIR       D:\AIMING-LEONIDA\cache
DARNER_DATA_DIR        D:\AIMING-LEONIDA\data
DARNER_GAME_DIR        <folder with game_scarlett_master.exe>
DARNER_FIDELITYFX_DIR  <folder with the two AMD FidelityFX DLLs>
```

Rewrite `<target-dir>` to sit on the same drive. **Nothing on `C:`** — the engine defaults
to `%LOCALAPPDATA%` and will happily fill it with a 1.7 GB cache otherwise.

`docs/requirements.md` covers where the FidelityFX DLLs come from.

---

## 5 · Translate the shaders — once, ~5 minutes

```bash
darner.exe play "<game>/game_scarlett_master.exe" --preload
```

Roughly 25 800 shaders. The last line should say how many went into the cache and how
many did not translate; a handful is fine, hundreds means the game build is not the one
these patches expect.

---

## 6 · Warm the pipelines — once, 15–60 minutes

```bash
darner.exe warm
```

**The cache files will not grow while this runs. That is not a hang.** Long-lived worker
processes keep compiled pipelines in RAM and write the library once at the end. Watch CPU
instead:

```powershell
Get-Process darner | Measure-Object CPU -Sum        # climbs every second
```

When it finishes, `warm-bad.txt` in `DARNER_CACHE_DIR\pipelines` must be **0 bytes**.
Anything else means some pipelines failed to compile and you will see `pipe=N making`
while playing.

---

## 7 · Play

```bat
darner.exe play "<game>\game_scarlett_master.exe" ^
  --series-s --dlss off --fps 30 --framegen 2 --fg-type fsr ^
  --set DARNER_MNK=1 ^
  --set DARNER_NATIVE_MOUSE=1 ^
  --set DARNER_BINDINGS_ONLY=1 ^
  --set DARNER_MNK_BINDINGS=<this repo>\bindings.ini ^
  --set DARNER_LOD_SCALE=0.35 ^
  --set DARNER_SMALL_CULL=2.5 ^
  --set DARNER_VEHICLE_LOD_BIAS=0.5 ^
  --set DARNER_LOW_SHADOWS=512 ^
  --set DARNER_SHADOW_CASCADES=3
```

`PLAY.bat` in this repository does the same thing with the game path read from a file, so
you only type it once.

### The one trap

**`--set` and a shell `export` are not interchangeable here.** The launcher deletes every
`DARNER_*` variable it does not keep from the environment, *then* writes its own settings
map back. An exported variable is gone; a `--set` is in that map and survives.

Symptom: everything looks configured, nothing takes effect.

---

## 8 · Confirm it worked

Search the log (`DARNER_HOME\logs\darner-play-*.log`) for:

```
native mouse camera hook installed
FidelityFX frame generation: signed SDK libraries loaded
our swap chain is FidelityFX's frame interpolation swap chain width=1920
N of N frames generated
detail: patched site=0x224360a what="world LOD scale" value="0.35 (382 m)"
22.9 fps, 43.7 ms/frame ...
```

Target: **22–23 rendered fps → 45–46 shown**, `pipe=0 making`, `dropped` in the low
hundreds.

---

## If something is wrong

| What you see | What it is |
|---|---|
| `Error: 4K PC upscaling requires Series X mode` | patch 02 not applied |
| `0x80000003 at +0x2219650` at the boot screens | patch 01 not applied — the title lost its upscaler |
| device removed, 3–5 min in, `0x887A0005` | joined submissions; on ReVIctory it is `JOIN_PARTS`, on Darner report it |
| one 700 ms frame | software page table (ReVIctory only) — `-NoSoftPages` |
| switches do nothing | exported instead of `--set` |
| `pipe=1138 making` forever | step 6 was skipped |
