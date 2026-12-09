# Stop a line at a marker edge

Set `shorten_screen` (since v0.1.1) to the marker radius to stop the line at
its visible edge. To stop a bond at the surface of a 3D sphere, use `shorten`
with the sphere's radius in 3D coordinates. Both options accept a pair of
distances, one for each end. A negative distance extends that end.
`shorten=(0.2, 0)` shortens only the start.

```python
from robodraw import Drawing

d = Drawing()
a, b = (0, 0, 0), (1, 1, 1)
d.circle(a, radius=0.15)
d.circle(b, radius=0.15)
d.line(a, b, shorten_screen=0.15)
```
