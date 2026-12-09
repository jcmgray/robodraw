# Choose a color by hue, saturation or lightness

Use [`color_oklch(l, c, h)`](#color_oklch) for lightness, chroma and hue. Hue comes
first in [`color_okhsl(h, s, l)`](#color_okhsl) and [`color_okhsv(h, s, v)`](#color_okhsv). All three
take values from 0 to 1 and return RGB colors for matplotlib (since v0.1.1).

```python
from robodraw import Drawing, color_okhsl

d = Drawing()
d.circle((0, 0), color=color_okhsl(0.65, 0.7, 0.6))
```
