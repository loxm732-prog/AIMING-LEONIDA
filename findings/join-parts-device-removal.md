# `VICTORY_JOIN_PARTS=8` removes the device on RDNA 2

## What happens

ReVIctory 0.2.0, Series S, FSR 3 + frame generation, RX 6750 GRE 10 GB. The run ends 3–5 minutes in,
always in the same place:

```
[gpu] host GPU device removed after 3 submissions sent ahead (VICTORY_RELAY=1) of 17 lists
      device removed: 应用程序进行了无效的调用 (0x887A0001)
[play] victory.exe exited with 0x887A0005 (the host GPU device was lost)
```

`0x887A0001` is `DXGI_ERROR_INVALID_CALL`, not a timeout: something was submitted that the runtime
refused.

## Where it comes from

Upstream PR #19 (YamoriCou, RX 6800 XT) traced this family of failures and named the switch:

> **3. `VICTORY_JOIN_PARTS=8`: the actual crash.** Every run with it removed the device.
> Without it, none did. Removed from NOT_SAFE.

The PR's launcher change did not reach `scripts/play.ps1`, which still applied it on every run that
did not pass `-Safe`:

```powershell
if ($Safe) {
    $settings.VICTORY_UNDER_WIDE = '0'; $settings.VICTORY_LAND_ECHO = '0'
} else {
    $settings.VICTORY_THIN = '1'; $settings.VICTORY_JOIN_PARTS = '8'; $settings.VICTORY_UPLOAD_AHEAD = '1'
}
```

## The change

`patches/04-revictory-play-ps1.patch` drops `$settings.VICTORY_JOIN_PARTS` from that branch (and
keeps a comment saying why it must not come back).

## Result

| | before | after |
|---|---|---|
| device removals | every run, 3–5 min in | none |
| longest run | ~5 min | 15+ min, ended by hand |
| frames over 150 ms | one at 717.7 ms | none in 192 s |

The other three items PR #19 lists (`VICTORY_JOIN_SEND`, `VICTORY_CARD_AWAKE=0`,
`VICTORY_PLANE_NOW=0`) are worth keeping as well; only the `JOIN_PARTS` line was left in the
launcher, so it is the one that had to go.
