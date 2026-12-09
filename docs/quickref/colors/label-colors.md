# Reuse a color for each label

[`hash_to_color`](#hash_to_color) gives the same label the same color each time.
Use [`darken_color`](#darken_color) for a darker outline, or [`robodraw.schematic.average_color`](#robodraw.schematic.average_color)
to blend colors.

```python
from robodraw import Drawing, darken_color, hash_to_color

d = Drawing()
color = hash_to_color("left")
d.circle((0, 0), facecolor=color, edgecolor=darken_color(color))
d.circle((1, 0), facecolor=color, edgecolor=darken_color(color))
```
