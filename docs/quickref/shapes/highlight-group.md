# Highlight a group of points

Use [`patch_around`](#Drawing.patch_around) to draw a padded convex outline. Set `facecolor`,
`edgecolor`, and `linestyle` for a solid shape. The convex hull spans any
inward corners. To keep those corners, pass the outline to [`shape`](#Drawing.shape) or
[`patch`](#Drawing.patch).

```python
from robodraw import Drawing

d = Drawing()
d.patch_around(
    [(0, 0), (1, 0), (0, 1)],
    radius=0.3,
    facecolor="skyblue",
    edgecolor="black",
    linestyle="-",
)
```
