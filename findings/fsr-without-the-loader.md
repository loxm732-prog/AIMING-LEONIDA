# FSR frame generation without AMD's loader

## What the engine did

`crates/darner-gpu/src/streamline/fsr.rs`, `load()`:

```rust
// The effect first, by its full path: the loader then finds it in.
let framegen = open(FRAMEGEN)?;
let loader = open(LOADER)?;
let module = loader.0;          // ← the five entry points came from here
```

`LOADER` = `amd_fidelityfx_loader_dx12.dll`, `FRAMEGEN` = `amd_fidelityfx_framegeneration_dx12.dll`.

## Why the loader is not needed

Both files export the same five symbols. Dumped with `tools/peexports.py`:

```
amd_fidelityfx_framegeneration_dx12.dll  (5 exports)
    ffxConfigure
    ffxCreateContext
    ffxDestroyContext
    ffxDispatch
    ffxQuery
amd_fidelityfx_loader_dx12.dll           (5 exports)
    ffxConfigure
    ffxCreateContext
    ffxDestroyContext
    ffxDispatch
    ffxQuery
```

Signed FidelityFX SDK 2.4.0, the same files shipped beside `victory.exe` in the VIctory line.

## Why loading it is actively harmful

Darner's own notes on the frame-generation guard:

> Only with DLSS upscaling on …: it never runs without DLSS's upscaling, and made ready without it
> (**the title's FidelityFX then left with AMD's files**) the title stopped during the boot screens
> (0x80000003 at +0x2219650, or exit code 3; #331, #459)

The parenthesised clause is the whole problem: putting a loader of ours in the process took the
title's FidelityFX away. On an AMD card there is no DLSS to replace it, so the scene falls back to
output size and the title stops.

The crash was therefore never about FSR 3 frame generation. It was about the scene losing its
upscaler.

## The change

```rust
let framegen = open(FRAMEGEN)?;
let module = framegen.0;        // the effect alone; the loader is never loaded
```

Three lines, plus removing the `_loader` field from `struct Ffx`.

## How to verify

1. `python tools/peexports.py amd_fidelityfx_framegeneration_dx12.dll` — five exports, as above.
2. Run with `--set DARNER_FSR_FRAMEGEN=1` and no DLSS. The log should show
   `FidelityFX frame generation: signed SDK libraries loaded`, then
   `our swap chain is FidelityFX's frame interpolation swap chain width=1920`.
3. `frame generation: N of N frames generated` with `0 prepare dispatches failed`.

Measured with this in place, on an RX 6750 GRE at the Series S profile:
`render=[1280, 720]`, `output=[1920, 1080]`, `provider="4.1.2"`.
