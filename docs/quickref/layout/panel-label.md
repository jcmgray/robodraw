# Put a label in the corner of a panel

Use [`label_ax(x, y, text)`](#Drawing.label_ax) for a label in axes coordinates or
[`label_fig(x, y, text)`](#Drawing.label_fig) for figure coordinates. In either case
`(0, 0)` is the bottom left and `(1, 1)` is the top right.

```python
from robodraw import Drawing

d = Drawing()
d.circle((0, 0))
d.label_ax(0, 1, "(a)", horizontalalignment="left")
```
