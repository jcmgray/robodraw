# Axes limits stay fixed with my own axes

Pass `adjust_lims=True` when drawing on existing Matplotlib axes to update
their limits as you draw. By default, robodraw only tracks the drawing bounds.

```python
from matplotlib import pyplot as plt
from robodraw import Drawing

fig, ax = plt.subplots()
d = Drawing(ax=ax, adjust_lims=True)
d.circle((3, 2))
```
