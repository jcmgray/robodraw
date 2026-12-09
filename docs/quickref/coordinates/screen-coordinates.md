# Place an element in screen coordinates

Call `d.project(coo)` to get a point's screen coordinates. Pass those
coordinates to element methods such as `line`, `circle`, `cup`, or `text`
with `project=False` to skip projection, translation, and scaling.

The 3D polyhedra (`cube`, `tetrahedron`, `octahedron`, `dodecahedron`,
`icosahedron`) do not accept `project=False`. For a cup between 3D points,
see [Cups with 3D endpoints](../lines/cups-in-3d.md).

`project()` and `project=False` are available since v0.1.1.

```python
from robodraw import Drawing

d = Drawing(projection="isometric")
point = (1, 2, 3)
d.circle(point)
x, y = d.project(point)
d.text((x, y + 0.4), "A", project=False)
```
