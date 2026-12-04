# AIMING-LEONIDA

Tuning work for running an **Xbox Series title natively on Windows** through the
[Darner](https://codefloe.com/TrustNo1/Darner) port layer, on a **10 GB RDNA 2 card**.
Target: the Series S profile with PC FidelityFX FSR 3.1 upscaling and FSR 3 frame
generation, measured end to end.

> **This repository contains no game files, code or assets, and no engine binaries.**
> You need your own copy of the game. Nothing here helps you obtain one. The project is
> not affiliated with or endorsed by the game's developer or publisher.

## Quick start — no compiling

**[Download `AIMING-LEONIDA-v1.0.zip` (61.5 MB)](https://github.com/loxm732-prog/AIMING-LEONIDA/releases/download/v1.0/AIMING-LEONIDA-v1.0.zip)**

Unzip it anywhere except `C:`, double-click **`PLAY.bat`**, drag your game's
`game_scarlett_master.exe` into the window once. It translates the game's shaders
(~5 minutes) and compiles pipelines (15–60 minutes, once only), then plays:
**22–23 rendered / 45–46 shown** at 1280×720 → 1920×1080 with 382 m of geometry.

The zip carries a prebuilt `darner.exe` (upstream `e6245bf5` + patches 01–03), the
AMD FidelityFX DLLs, the key layout and the launcher. **It does not carry the game.**

### Or build it yourself

If you want to compile, or you are on NVIDIA, the patches and the full walkthrough are
below: `INSTALL.md` by hand, `AGENTS.md` if you are an AI assistant, `docs/nvidia.md`
for the DLSS path.
- [What is here](#what-is-here)
- [Built on what](#built-on-what)
- [Measured on what](#measured-on-what)
- [What each profile gives](#what-each-profile-gives)
- [Deploying it](#deploying-it)
- [On NVIDIA, with DLSS](docs/nvidia.md)
- [Findings](#findings)
- [Patches](#patches)
- [Credits and licence](#credits-and-licence)

---

## What is here

```
patches/      four diffs, each byte-exact against the commits named below
findings/     the log lines and measurements behind each one
tools/        the scripts that produced those numbers
docs/         deployment notes: host requirements, configuration, troubleshooting
bindings.ini  a GTA-V-style keyboard and mouse layout for Darner
PLAY.bat      launcher template (paths are placeholders, edit one line)
AGENTS.md     the same deployment steps written for an AI coding assistant
INSTALL.md    the same steps written for a person
```

**No binaries.** The engine, the FidelityFX DLLs and the warmed caches are not here 鈥?the caches are 1.7 GB and, more importantly, are derived from the game. Build them
yourself with the steps below.

---

## Built on what

Everything here was measured against these exact revisions. A different commit will
need the patches rebased; the findings may or may not still hold.

| Component | Revision | Licence |
|---|---|---|
| **Darner** (engine the patches are for) | `28ef3dd` 鈥?TrustNo1's fork of the VIctory line | GPL-3.0-or-later |
| **ReVIctory** (second engine, studied and patched) | `631b2ed` + PR #11 + PR #19 merged | GPL-3.0-or-later |
| **AMD FidelityFX SDK** | 2.4.0 (`amd_fidelityfx_upscaler_dx12.dll`, `amd_fidelityfx_framegeneration_dx12.dll`) | MIT |
| **Rust** | `1.98.1`, pinned by Darner's `rust-toolchain.toml` | MIT/Apache-2.0 |
| **MSVC build tools** | Desktop development with C++ (for the linker) | 鈥?|

Both engines are forks of [VIctory](https://github.com/Marvisak/VIctory) and carry its
history. The patches in `patches/` are derivative works of them and are therefore
GPL-3.0-or-later as well.

---

## Measured on what

One machine, one copy of the game, every number in this repository:

```
CPU    Intel Core i5-12400F            6 cores / 12 threads, 3.98 GHz
GPU    AMD Radeon RX 6750 GRE          10 GB, RDNA 2, driver 2026.11
RAM    32 GB DDR4-3200
OS     Windows 11 build 26200
Panel  2560x1440
```

The engine's own reference machine is a Ryzen 9 9950X3D with an RX 9070 XT 16 GB at the
Series X profile, which reports about twice these frame rates. **Nothing here was
measured on NVIDIA.** The frame-generation path described below does not need DLSS and
was only exercised on AMD.

---

## What each profile gives

All figures are medians from the engine's own frame-time line, `-Log`, one run each
unless noted. `rendered` is what the game computes; `shown` is what reaches the screen
after frame generation.

| Engine | Profile | Rendered 鈫?shown | Detail (LOD) | Rendered fps | **Shown fps** | Submit prep | Device removals |
|---|---|---|---|---|---|---|---|
| **Darner** | Series S | 1280脳720 鈫?1920脳1080 | 382 m | **22.9** | **45.8** | 26 ms | none in 15 min |
| ReVIctory | Series S | 1280脳720 鈫?1920脳1080 | 382 m | 14鈥?6 | 28鈥?2 | 27鈥?0 ms | none in 15 min |
| ReVIctory | Series S | 1280脳720 鈫?1920脳1080 | 857 m | 13.6鈥?9.4 | 鈥?(no FG) | 23鈥?2 ms | every 3鈥? min 鉁?|
| ReVIctory | Series X | 2560脳1440 鈫?3840脳2160 | 857 m | 11.6鈥?6.9 | 23鈥?4 | 14鈥?8 ms | not long-tested |
| ReVIctory 0.1.0 | Series S | 1920脳1080 鈫?3840脳2160 | 288 m | 15.5 | 31 | 33 ms | none over many runs |

Notes that matter more than the table:

- **`prep` is not the wall.** A regression over 792 frames puts its transfer coefficient
  at **0.29** 鈥?three quarters of the submit thread's work hides behind the card. The
  term that reaches the frame is `copying back` at **0.94**. See `findings/`.
- **Draw count sets the ceiling.** Every 1000 draws costs 2.76 ms. The city runs
  8 000鈥?3 900 draws against 2 500 in the open; that is the whole of the variance.
- **RDNA 2 needs `-NoSoftPages` and no `VICTORY_JOIN_PARTS`.** Without both, the run ends
  in a device removal 3鈥? minutes in (see findings 2 and 3).
- Frame generation adds about one frame of latency. At 22.9 rendered fps that is ~87 ms
  end to end; turn it off if you want the smaller number instead of the larger one.

---

## Deploying it

Two routes, same result. Pick one:

- **With an AI assistant:** hand it `AGENTS.md`. It is written as an ordered task list
  with a verification command after each step and a table of the failures you will hit.
- **By hand:** follow `INSTALL.md`. Same steps, same commands, more prose.

Either way you supply:

1. **Your own copy of the game** 鈥?the folder holding `game_scarlett_master.exe`.
   Nothing in this repository obtains one for you.
2. **A Rust toolchain** matching `rust-toolchain.toml` (1.98.1) and the MSVC linker.
3. **The AMD FidelityFX SDK 2.4.0 DLLs** 鈥?from AMD's own SDK, or from the folder the
   VIctory line ships. `docs/requirements.md` lists the two files that matter.

Rough time budget on the machine above: **clone 1 min, build 4 min, shader translate
5 min, pipeline warm 15鈥?0 min, first play 3 min.** The warm step is the long one and
only happens once.

---

## Findings

Five, each with its evidence in `findings/`:

1. **FSR frame generation does not need AMD's loader** 鈥?and loading it beside the
   title is what takes the title's own upscaler away. Both DLLs export the same five
   symbols; the loader is redundant. [`findings/fsr-without-the-loader.md`](findings/fsr-without-the-loader.md)
2. **`VICTORY_JOIN_PARTS=8` removes the GPU device on RDNA 2**, and the launcher kept
   setting it. [`findings/join-parts-device-removal.md`](findings/join-parts-device-removal.md)
3. **The software page table copies a page in 4.6 ms under load** and stops
   DirectStorage entirely; `-NoSoftPages` removes the 718 ms stall.
   [`findings/soft-pages-stall.md`](findings/soft-pages-stall.md)
4. **Keeping the HUD out of interpolation costs 10鈥?7 ms a frame** 鈥?and that cost
   belongs to the device-removal fix, not to the HUD-less copy.
   [`findings/hudless-cost.md`](findings/hudless-cost.md)
5. **Only one CPU term reaches the frame** (prep 0.29, copying back 0.94), from a
   regression over 792 frames. [`tools/budget.py`](tools/budget.py)

---

## Patches

| Patch | Against | Adds | Removes | What it does |
|---|---|---|---|---|
| `01-fsr-without-the-loader.patch` | Darner `28ef3dd` | 25 | 9 | reach FidelityFX through the effect DLL alone; never load the loader |
| `02-frame-generation-without-dlss.patch` | Darner `28ef3dd` | 39 | 7 | drop the "needs DLSS upscaling" gate; keep the switches `play.rs` would otherwise strip |
| `03-detail-rs-for-darner.patch` | Darner `28ef3dd` | 702 | 0 | port the 19 picture-detail sites to Darner's loader (it has no `resolution::Site`) |
| `04-revictory-play-ps1.patch` | ReVIctory `631b2ed`+PR#11+#19 | 23 | 3 | remove `JOIN_PARTS`, detail 382 m, sun shadows 2048, `-NoSoftPages`, keyboard and mouse |

```bash
git apply --check patches/01-fsr-without-the-loader.patch   # verify first
git apply         patches/01-fsr-without-the-loader.patch
```

Each patch carries only the hunks it needs; apply them in order.

---

## Credits and licence

- **TrustNo1 / Darner** 鈥?the engine. Its `mousehook.rs` (native 1:1 camera), its
  `detail` switches and its device-removal work are the foundation of patches 01鈥?3.
- **ReTerryDavis / ReVIctory** 鈥?v0.2.0, and **PR #11** (SAVillena) and **PR #19**
  (YamoriCou), whose findings 2 and 4 build directly on their work.
- **Marvisak / VIctory** and the forks in ReVIctory's credits 鈥?the loader, the D3D12
  back end, the shader recompiler, and the `detail.rs` site table that patch 03 ports.
- The frame-time analysis, the PE export check, the site verification and the pixel
  measurements in `findings/` were made here.

**Licence: GPL-3.0-or-later**, as both engines are. See `LICENSE`.

The only file not covered by it is `bindings.ini`, which is a key layout written for
this project.
