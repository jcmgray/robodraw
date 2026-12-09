# Rectangle with 3D coordinates raises a ValueError

[`rectangle`](#Drawing.rectangle) takes the 2D endpoints of a thick line with square ends.
Passing 3D endpoints raises
`ValueError: rectangle only supports 2D coordinates, project a 3D point first and pass project=False, or use shape with 3D corners.`
For a screen-aligned square at a 3D point, project the center and
pass it as both endpoints with `project=False`. For a box in a 3D plane,
pass its four 3D corners to [`shape`](#Drawing.shape).

```python
from robodraw import Drawing

d = Drawing()
center = d.project((1, 1, 1))
d.rectangle(center, center, radius=0.3, project=False)
```
