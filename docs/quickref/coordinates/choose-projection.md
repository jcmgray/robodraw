# Choose a 3D projection

Use [`Drawing(projection="isometric")`](#Drawing) for an isometric diagram. Use
`("orthographic", azimuth, elevation)` to set a camera angle or
`("axonometric", a, b)` to set the projected axis angles, in degrees.
See [3D Projections](../../3d-projections.ipynb) for examples.

```python
from robodraw import Drawing

d = Drawing(projection=("orthographic", 25, 35))
d.cube((0, 0, 0))
```
