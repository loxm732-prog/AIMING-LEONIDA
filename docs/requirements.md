# Requirements

## Host

Measured working configuration — the machine every number in this repository came from:

| | |
|---|---|
| CPU | Intel Core i5-12400F, 6 cores / 12 threads, AVX2 |
| GPU | **AMD Radeon RX 6750 GRE, 10 GB, RDNA 2** |
| Driver | AMD Adrenalin, 2026.11 branch |
| RAM | 32 GB DDR4-3200 |
| OS | Windows 11, build 26200 |
| Panel | 2560×1440 |

### What actually constrains this

- **AVX2 CPU.** The engine rejects the title otherwise (`check_cpu_features`).
- **D3D12 with Shader Model 6.6 and mesh shaders.** Older cards will not create the
  pipelines at all.
- **10 GB of VRAM is the working minimum at this profile.** The run sits at 8.0–9.3 GB of
  a 9.4 GB budget; anything else holding the card (a browser with hardware acceleration,
  Discord, a recorder) pushes it over and textures stop loading.
- **32 GB of system RAM**, of which the engine commits 20–23 GB during play.
- **A pagefile of 32 GB or more.** ReVIctory's launcher checks this and refuses to play
  otherwise; Darner is less strict but the streaming stutter is real without it.

### Not tested

- **NVIDIA.** The frame-generation path described here is AMD FidelityFX and was never
  exercised on an NVIDIA card. Darner has its own DLSS route that these patches do not
  touch.
- **RDNA 1, RDNA 3, RDNA 4.** RDNA 2 only. RDNA 3/4 should be faster, not slower, but
  that is an expectation, not a measurement.
- **Under 10 GB of VRAM** at 1280×720 → 1920×1080. It might fit in 8 GB; nobody tried.
- **Linux / Wine.** All measurements are native Windows.

---

## Toolchain

| | |
|---|---|
| Rust | **1.98.1**, pinned by Darner's `rust-toolchain.toml` |
| Linker | MSVC — Visual Studio Build Tools, "Desktop development with C++" |
| Target | `x86_64-pc-windows-msvc` |

`rustup` will fetch the pinned toolchain on first build if it is missing.

---

## The game

**You supply your own copy.** This repository contains no game files, no assets, no
extracted data, and nothing that helps you obtain any of it.

What the engine needs from you is the folder holding the title's main executable
(`game_scarlett_master.exe`) — the console build, not a PC release. The patches were cut
against one specific build; `tools/verify-sites.py` will tell you whether yours matches,
without running the game:

```bash
python tools/verify-sites.py <path to game_scarlett_master.exe>
```

Two outcomes:

```
19 match, 0 differ, 0 outside -- all sites will report Done
```

or a list of `DIFFERS` with the bytes it found. If anything differs, the 19 patches in
`detail.rs` will not apply at runtime and the engine will log `detail: not patched`.

---

## The FidelityFX DLLs

Two files, from **AMD's FidelityFX SDK 2.4.0**:

```
amd_fidelityfx_upscaler_dx12.dll          ~55 MB
amd_fidelityfx_framegeneration_dx12.dll   ~28 MB
```

Get them from AMD's GPUOpen distribution of the SDK, or from a copy of the VIctory line
that already ships them (`bin/fidelityFX-2.4.0`). Point `DARNER_FIDELITYFX_DIR` at the
folder.

The engine verifies their signatures before loading; a re-signed or rebuilt copy will be
rejected with a message naming the file.

**`amd_fidelityfx_loader_dx12.dll` is deliberately not needed** — see
`findings/fsr-without-the-loader.md`. You can leave it out of that folder entirely.

---

## Disk

| | |
|---|---|
| Engine build (`diag`) | ~20 MB binary, ~2 GB of intermediate objects |
| Shader cache after `--preload` | ~1.1 GB |
| Pipeline cache after `warm` | ~250 MB |
| Patched title images | ~350 MB |
| **Everything except the game** | **~1.7 GB** |

Keep all of it on one drive, next to the game. Nothing goes on `C:`.
