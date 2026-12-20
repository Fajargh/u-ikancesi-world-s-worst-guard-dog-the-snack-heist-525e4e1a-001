# World's Worst Guard Dog: The Snack Heist

[![make.fun bounty](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a?utm_source=github&utm_medium=readme&utm_campaign=bounty-badge)
[![rank](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/Fajargh/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a-001/rank.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=bounty-badge)
[![reward](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/Fajargh/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a-001/reward.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a?utm_source=github&utm_medium=readme&utm_campaign=bounty-badge)

A wordless comedy picture, drawn entirely by code. A big, dopey guard dog —
cap askew, tail wagging, hearts in the air — waves a tiny raccoon in through
the kitchen and gallantly holds the cookie-jar lid aloft while the raccoon,
eyes closed in smug bliss, stuffs cookies into its loot sack on the counter.
No captions, no lettering: the joke is all in the faces.

`main.py` uses only the Python 3 standard library. It renders the scene into
a pixel buffer with hand-rolled shape primitives (ellipses, polygons, thick
bezier strokes, arcs) at twice the final size, box-downsamples for smooth
cartoon edges, and writes a 1024×1024 PNG with a small zlib/struct encoder
to `/output/entry.png` (falling back to `./output/entry.png` locally).

Run it with:

```sh
python3 main.py
```

Entered on [make.fun](https://make.fun/?ref=8cvj6bwy&utm_source=github&utm_medium=readme&utm_campaign=bounty-badge)
