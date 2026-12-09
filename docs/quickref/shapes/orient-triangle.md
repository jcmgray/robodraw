# Point a triangle along a bond

Project both endpoints to find the bond's angle on screen.
[`regular_polygon`](#Drawing.regular_polygon) measures `orientation` in radians from vertical, so
subtract `pi / 2` from the angle returned by `atan2`.

```python
from math import atan2, pi
from robodraw import Drawing

d = Drawing()
a, b = (0, 0, 0), (1, 1, 1)
xa, ya = d.project(a)
xb, yb = d.project(b)
d.regular_polygon(a, n=3, orientation=atan2(yb - ya, xb - xa) - pi / 2)
```
