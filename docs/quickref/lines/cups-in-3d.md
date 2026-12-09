# Cups with 3D endpoints

[`cup`](#Drawing.cup) only accepts 2D endpoints. Passing 3D coordinates raises
`ValueError: cup only supports 2D coordinates, project 3D endpoints first and pass project=False.`
For a 3D diagram, project the endpoints first and pass them to `cup` with
`project=False` (since v0.1.1).

```python
from robodraw import Drawing

d = Drawing()
a = d.project((0, 0, 0))
b = d.project((1, 1, 1))
d.cup(a, b, project=False)
```
