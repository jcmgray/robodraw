# Mix, average, and modify colors

Use [`color_mix(a, b, f=0.5)`](#color_mix) to blend two colors from `a`
(`f=0`) to `b` (`f=1`) in OKLab space by default (or `space="linear"` /
`space="srgb"`). To get a pale version of a color that stays solid, mix it
toward `"white"` rather than lowering its alpha. Use
[`color_average(colors, weights=None)`](#color_average) to combine more than
two colors, [`color_darken(color, factor)`](#color_darken) to scale RGB
channels toward black, or [`color_modify(color, ...)`](#color_modify) for
perceptual OKLCH lightness, chroma, hue, and alpha adjustments (all since
v0.1.1).

```python
from robodraw import (
    Drawing,
    color_average,
    color_get,
    color_mix,
    color_modify,
)

d = Drawing()
blue = color_get("blue")
pale = color_mix(blue, "white", 0.6)
muted = color_modify(blue, l_shift=0.1, c_scale=0.6)
mid = color_average([blue, color_get("orange")], weights=[2, 1])

d.circle((0, 0), facecolor=pale, edgecolor=blue)
d.circle((1, 0), facecolor=muted, edgecolor=blue)
d.circle((2, 0), facecolor=mid)
```
