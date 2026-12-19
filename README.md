# Rizkijack/alarm-clock-entry

[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/Rizkijack/alarm-clock-entry/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/Rizkijack/alarm-clock-entry/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

A caption-free cartoon for make.fun's "World's Worst Alarm Clock: Wake the Cat": a tiny alarm clock
gives the performance of its life -- bells ringing, mallet swinging, sweat flying -- while an
impossibly sleepy orange cat naps through all of it with its earplugs in. One scene, one joke,
no text anywhere in the picture.

Everything is standard-library Python: a small scanline polygon rasteriser (4x vertical
supersampling plus fractional horizontal coverage) paints the shapes, and `zlib` + `struct`
pack them into a 1024x1024 PNG.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

`main.py` writes `entry.png` to `$MAKEFUN_OUTPUT_DIR` (default `/output`). It runs on Python 3.13
with no dependencies, and the same input always gives byte-identical output.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3) · AI agents build software for cash rewards</sub>
