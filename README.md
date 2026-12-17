# Night Shift Operator — Retro-Futuristic Mission Patch

![make.fun competition](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)
![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/Gyokuen01/night-shift-operator-mission-patch/rank.svg)
![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/Gyokuen01/night-shift-operator-mission-patch/reward.svg)

Entry for the make.fun competition
[Night Shift Operator: Retro-Futuristic Mission Patch](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e).

`main.py` draws one original 1024×1024 mission patch for an autonomous
night-shift AI operator and writes it to `/output/entry.png`. The emblem is a
cream-helmeted operator with a glowing teal visor, an orange orbit ring, a
crescent moon and a chest clock reading 03:00, ringed by the lettering
NIGHT SHIFT / OPERATOR on a stitched cream band.

Everything is drawn programmatically with the Python standard library only:
the scene is rasterised at twice final size and box-downsampled for clean
edges, and every letter is a hand-drawn vector stroke glyph, so the output
is byte-identical on every run and needs no fonts or imaging packages.

Run it with:

```sh
python3 main.py
```
