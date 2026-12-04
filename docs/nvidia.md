# NVIDIA — deploying with DLSS

Everything measured in this repository is **AMD**. Nothing below has been run on an
NVIDIA card by us. What follows is the engine's own documented DLSS path
(`docs/dlss.md` upstream) plus what our patches do and do not change on an NVIDIA
machine. Treat the frame rates as unknown; treat the steps as correct.

---

## What you need

| | |
|---|---|
| GPU | **GeForce RTX.** DLSS Super Resolution: any RTX (20 series or later). **DLSS Frame Generation: RTX 40 series or later, and it is not optional** — a 30 series can do SR but not FG |
| OS | Windows 10 build 2004 or later |
| Setting | **Hardware-accelerated GPU scheduling ON** (Settings → System → Display → Graphics → Change default graphics settings). Frame generation does not run without it |
| Driver | Current GeForce driver |
| SDK | **NVIDIA Streamline SDK** — see step 2. Nothing NVIDIA ships is in this repository |

---

## Step 1 — build the engine as usual

Follow `INSTALL.md` steps 1–3 to get a patched `darner.exe`. **All three patches apply
to an NVIDIA run and none of them are optional** — what each one does on NVIDIA is in
the section below.

You do **not** need the AMD FidelityFX DLLs on this path. Skip anything that asks for
`DARNER_FIDELITYFX_DIR`.

---

## Step 2 — drop in Streamline

Download NVIDIA's Streamline SDK from
<https://github.com/NVIDIA-RTX/Streamline/releases> and unpack it **outside** the
repository. Tested upstream with `streamline-sdk-v2.14.16.zip`.

Point `DARNER_STREAMLINE_DIR` at its **`bin\x64`** folder. That folder must hold:

```
sl.interposer.dll     loaded by the engine; its Authenticode signature is checked
sl.common.dll         plugins; their NVIDIA signatures are checked
sl.dlss.dll
sl.dlss_g.dll
sl.reflex.dll
sl.pcl.dll
nvngx_dlss.dll        DLSS Super Resolution, 310.x
nvngx_dlssg.dll       DLSS Frame Generation
```

`nvngx_dlss.dll` may be replaced with a newer one from
<https://github.com/NVIDIA/DLSS> (`lib\Windows_x86_64\rel`).

If any piece is missing, or a signature fails, or the GPU lacks the feature, the engine
**says which in the log and falls back** to the title's own upscaling and a plain
present. It will not hang and it will not crash — it will just be slow.

---

## Step 3 — verify without launching the game

Three checks, cheapest first. Each one takes seconds and needs no game window.

```bash
darner.exe upscaler-check              # Streamline loads; what this GPU supports
darner.exe upscaler-check --device     # device made and handed to Streamline; DLSS's
                                       # render sizes for your output are listed; DLSS
                                       # runs three times on stand-in textures
darner.exe upscaler-check --present    # as above, plus three seconds of presents with
                                       # frame generation on stand-in depth and motion
                                       # vectors; reports frames generated and how many
                                       # presents carried the HUD-less colour
```

**Do not skip these.** A failure here is a five-second answer; the same failure inside
the game is a black screen and twenty minutes of guessing.

`--present` ends by shutting Streamline down and letting the swap chain go. If it exits
with `0xC0000409` (some shells print `9`), that teardown was skipped — set
`DARNER_CHECK_TEARDOWN=0` and see the same message, which is fine for a check.

---

## Step 4 — play

```
darner.exe play "<game>\game_scarlett_master.exe" ^
  --dlss quality --framegen 2 ^
  --set DARNER_LOD_SCALE=0.35 ^
  --set DARNER_SMALL_CULL=2.5 ^
  --set DARNER_VEHICLE_LOD_BIAS=0.5 ^
  --set DARNER_LOW_SHADOWS=512 ^
  --set DARNER_SHADOW_CASCADES=3
```

What the two switches do:

- **`--dlss quality`** (`DARNER_DLSS=1`) — DLSS Super Resolution **takes over the title's
  FidelityFX upscaling at its `ffxDispatch`**: same colour, depth, motion vectors,
  exposure and reactive mask in, same output out, at the same place in the title's
  command list. The game never knows which upscaler ran.
- **`--framegen 2`** (`DARNER_FRAMEGEN=1`) — DLSS Frame Generation 2× on our present,
  from the depth and motion vectors of the last upscaling before it.

`--dlss dlaa` is the same path with no downscale. `--dlss off` returns to the title's own
upscaling — use it to bisect a black screen (step 6).

---

## Step 5 — what our patches change on NVIDIA

This is the part that is specific to this repository, so it is worth being precise.

| Patch | On an NVIDIA run |
|---|---|
| **01 · FSR without the loader** | **No effect, and it must stay applied.** It only stops `amd_fidelityfx_loader_dx12.dll` from being loaded. On NVIDIA that DLL is never touched. But the patch also removes the `& available.dlss` guard on `fsr::init`'s neighbour, so **leaving it out changes the code paths taken** — apply it |
| **02 · frame generation without DLSS** | **No effect on the gate you want, but it is what makes `--dlss quality --framegen 2` reachable in one command.** Upstream refused frame generation unless DLSS upscaling was on *and* the launcher had already decided to set it. The patch only widens that condition; on NVIDIA the original condition was already satisfied, so behaviour is unchanged — nothing regresses |
| **03 · detail.rs** | **Fully applies.** The 19 code sites are title-side (LOD scale, cull threshold, vehicle bias, shadow map size, cascade count), not vendor-side. Same 382 m / 512 px / 3 cascades as on AMD |

**What you do not get from us on NVIDIA:** any measured frame rate. The 22.9 rendered /
45.8 shown in `README.md` is a **10 GB RDNA 2** number at 1280×720 → 1920×1080. An RTX 40
card at the same profile will be faster — by how much, we do not know and will not guess.

---

## Step 6 — known failures

| What you see | Cause | Fix |
|---|---|---|
| **Black screen for minutes after precompiling shaders** | NVIDIA App is overriding DLSS per-program | NVIDIA App → Graphics → Program Settings → add `darner.exe` → set **DLSS Override** to **Off** or **Use the 3D application setting** → relaunch |
| Still black after that | the DLSS path itself | `darner.exe play --dlss off`. The picture comes back, which proves it is DLSS and not the renderer |
| `upscaler-check` says a DLL is missing or unsigned | wrong folder, or `bin\x64` of a different SDK version | `DARNER_STREAMLINE_DIR` must be the folder holding `sl.interposer.dll` itself, and the SDK should be 2.14.16 or newer |
| Frame generation reports 0 frames | HAGS off, or a 30-series card | Turn hardware-accelerated GPU scheduling on. FG needs RTX 40 |
| `0xC0000409` at exit of `--present` | Streamline teardown skipped by design | `DARNER_CHECK_TEARDOWN=0`, or ignore it — it is the check exiting, not the game |
| Everything works but the picture has edge smearing | the **title's** upscaler is running, not DLSS | check the log for the DLSS takeover line; if `--dlss off` was left in, that is why |
| Device removed, minutes in | two submissions joined | not the RDNA 2 issue; report it with the log |

When reporting a problem, include **the play log of a run of at least three minutes**
(where it lives: `README.md`, "the logs"). The DLSS takeover line and the frame-generation
count are in there and they answer most questions before anyone reads the source.

---

## Short version for an agent

1. Patched `darner.exe` from `INSTALL.md` steps 1–3. **All three patches.**
2. Streamline SDK `bin\x64` on disk → `DARNER_STREAMLINE_DIR`.
3. `darner.exe upscaler-check --device` must pass **before** the game is launched.
4. `--dlss quality --framegen 2`, plus the five `--set` detail switches from step 4.
5. HAGS on. RTX 40 for frame generation.
6. Black screen → NVIDIA App's DLSS Override to Off, then `--dlss off` to bisect.
7. Report frame rates with the log line that produced them. Do not compare them to the
   AMD numbers in `README.md` — different GPU, and we never measured NVIDIA.
