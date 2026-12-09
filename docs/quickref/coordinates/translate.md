# Translate before or after projection

Use `translate(dx, dy, dz)` to move geometry before projection and scaling,
or `translate_screen(dx, dy)` to move elements in 2D screen space after
projection.

Both work the same way: calling either directly sets a lasting offset
(since v0.1.1), while a `with` block restores the previous offset on exit.
Repeated calls and nested `with` blocks add together.

```python
from robodraw import Drawing

d = Drawing()
d.translate(1, 0)
d.circle((0, 0))
with d.translate_screen(2, 0):
    d.circle((0, 0))
```
