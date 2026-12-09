# Add gridlines

After drawing your elements, use [`grid()`](#Drawing.grid) for 2D or [`grid3d()`](#Drawing.grid3d) for 3D.
Set `margin` to leave space around the drawing. The grid labels show
integer coordinates. Use `ticklabels=False` to hide them or
`subdivisions=()` to draw only integer gridlines.

```python
from robodraw import Drawing

d = Drawing(projection="isometric")
d.line((0, 0, 0), (2, 1, 1))
d.grid3d(ticklabels=False, subdivisions=())
```

After adding the grid, you can [size the figure to fit](figure-size.md).
