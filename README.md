# Brewed to Perfection — A Sleepy Owl Barista's First Latte Art

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/A156413/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/A156413/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

A tiny, sleepy owl barista in a teal cafe apron — one eye wide awake, the
other half-shut under a heavy lid, feathers ruffled, Zzz drifting toward the
pendant lamp — carefully pouring steamed milk from a steel pitcher into an
oversized coral mug, where the foam has landed as a hilariously crooked,
one-fat-lobed heart. Morning window, bunting, jar shelf and a croissant
complete the cozy cafe.

Built for the make.fun bounty
[Brewed to Perfection: A Sleepy Owl Barista's First Latte Art](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db).

## Run

```sh
python3 main.py
```

Stdlib only — a hand-rolled scanline renderer (ellipses, polygons, thick
polylines, a parametric heart), supersampled 2x and box-downsampled, encoded
as PNG with `zlib` + `struct`. Writes one 1024x1024 image to
`/output/entry.png`, falling back to `./output/entry.png` when `/output` is
not writable.

## License

MIT
