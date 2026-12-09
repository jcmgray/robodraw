# Place an equation to the left of a drawing

Draw the geometry first, then use [`bounds()`](#Drawing.bounds) to find its left edge and
vertical midpoint. Right-align the equation to leave a gap at that edge.
The bounds are in screen coordinates, so pass `project=False`.

```python
from robodraw import Drawing

d = Drawing()
d.circle((1, 2, 0))
xmin, _, ymin, ymax = d.bounds()
d.text((xmin - 0.2, (ymin + ymax) / 2), "$A =$",
       horizontalalignment="right", project=False)
```
