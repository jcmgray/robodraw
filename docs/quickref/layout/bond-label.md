# Offset a bond label

For a label on the bond, use [`text_between`](#Drawing.text_between). For a small offset, add a
trailing newline, as in [`d.line(a, b, text="label\n")`](#Drawing.line). The empty second
line leaves the visible text above the bond. For an exact gap, project
the endpoints and move the label perpendicular to the bond.

```python
from math import hypot
from robodraw import Drawing

d = Drawing()
a, b = (0, 0, 0), (1, 1, 1)
d.line(a, b)
xa, ya = d.project(a)
xb, yb = d.project(b)
dx, dy = xb - xa, yb - ya
offset = 0.15 / hypot(dx, dy)
d.text(
    ((xa + xb) / 2 - dy * offset, (ya + yb) / 2 + dx * offset),
    "D",
    project=False,
)
```
