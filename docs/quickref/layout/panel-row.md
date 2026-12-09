# Arrange panels in a row

Draw the first panel and measure its width with [`bounds()`](#Drawing.bounds). For equal-width
panels, use [`translate_screen`](#Drawing.translate_screen) to move one panel width plus a gap for each
step to the right.

```python
from robodraw import Drawing

d = Drawing()

def panel(d):
    d.circle((0, 0, 0))
    d.circle((1, 1, 0))

panel(d)
xmin, xmax, _, _ = d.bounds()
step = xmax - xmin + 0.5
for i in (1, 2):
    with d.translate_screen(i * step, 0):
        panel(d)
```
