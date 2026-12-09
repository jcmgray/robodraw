# Reuse a color for each label

[`color_hash`](#color_hash) maps a label to the same RGBA color each time,
using OKHSL by default for uniform lightness across hues (since v0.1.1).
Labels can be strings, ints, tuples, lists, sets, dicts, or objects with a
fixed string form. [`hash_to_color`](#hash_to_color) gives the same color as a
hex string. Pass `h`, `s`, `l` as `(lo, hi)` ranges or single floats to pin a
channel, `alpha` to set transparency, `seed` to change the palette, or
`space="okhsv" | "oklch" | "hsv"`. Hue wraps, so `h=(0.9, 1.1)` crosses zero.

Use [`color_darken`](#color_darken) (alias `darken_color`) for a darker
outline, or see
[Mix, average, and modify colors](mix-and-modify.md) to blend or adjust
colors.

```python
from robodraw import Drawing, color_darken, color_hash

d = Drawing()
color = color_hash(("site", 0))
d.circle((0, 0), facecolor=color, edgecolor=color_darken(color))
d.circle((1, 0), facecolor=color, edgecolor=color_darken(color))
```
