# Unknown zorder_aggregate 'median'

Use `"mean"`, `"min"` or `"max"` to combine the depths of a 3D
element's points. For another rule, pass a function that takes an iterator
of depths and returns a number. To use NumPy's median, convert the
iterator to a list first.

```python
import numpy as np
from robodraw import Drawing

d = Drawing()
d.curve(
    [(0, 0, 0), (1, 1, 2), (2, 0, 0)],
    zorder_aggregate=lambda depths: np.median(list(depths)),
)
```
