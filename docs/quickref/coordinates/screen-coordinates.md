# Place an element in screen coordinates

Call [`d.project(coo)`](#Drawing.project) to get a point's screen coordinates. Pass those
coordinates to element methods such as [`line`](#Drawing.line), [`circle`](#Drawing.circle), [`cup`](#Drawing.cup), or [`text`](#Drawing.text)
with `project=False` to skip projection, translation, and scaling.

The 3D polyhedra ([`cube`](#Drawing.cube), [`tetrahedron`](#Drawing.tetrahedron), [`octahedron`](#Drawing.octahedron), [`dodecahedron`](#Drawing.dodecahedron),
[`icosahedron`](#Drawing.icosahedron)) do not accept `project=False`. For a cup between 3D points,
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
