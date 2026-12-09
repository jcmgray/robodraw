# Choose a color by hue, saturation or lightness

Use [`color_okhsl(h, s, l)`](#color_okhsl) as the primary color picker
(since v0.1.1). Specify hue `h` and perceptual lightness `l`, and `s` picks
that fraction of the maximum sRGB saturation available at that hue and
lightness, so every input in `[0, 1]` stays in-gamut with uniform lightness.

Approximate hues in `[0, 1]`: red `0.08`, yellow `0.31`, green `0.40`, blue
`0.73`. Use [`color_okhsv(h, s, v)`](#color_okhsv) when prioritizing vividness
over uniform lightness, or [`color_oklch(l, c, h)`](#color_oklch) when you want
explicit OKLCH chroma (note lightness comes first in `color_oklch`). All three
take an optional `alpha` and return RGBA tuples for matplotlib.

```python
from robodraw import Drawing, color_okhsl

d = Drawing()
d.circle((0, 0), color=color_okhsl(0.73, 0.7, 0.65))
d.circle((1, 0), color=color_okhsl(0.08, 0.7, 0.65))
```
