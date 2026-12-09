# A bond covers one of its markers

Set `zorder_aggregate="min"` on the bond to draw it at the farther
endpoint's depth. Give the bond a lower `zorder_delta` than either marker.
For [`line`](#Drawing.line) and [`circle`](#Drawing.circle), the defaults already put the line below a marker at
equal depth.

```python
from robodraw import Drawing

d = Drawing()
a, b = (0, 0, 0), (1, 1, 1)
d.circle(a)
d.circle(b)
d.line(a, b, zorder_aggregate="min")
```
