# Size the figure to fit the drawing

Call [`scale_figsize(scale)`](#Drawing.scale_figsize) after adding all elements and grids. It sets
the figure size in inches from the drawing's width and height in screen
coordinates, multiplied by `scale`. If you pass your own axes, it resizes
the whole figure. See [text bounds](../layout/text-bounds.md) for how labels
affect the saved size.

```python
from robodraw import Drawing

d = Drawing()
d.circle((0, 0))
d.circle((2, 1))
d.grid(ticklabels=False)
d.scale_figsize(2)
```
