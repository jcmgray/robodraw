# Draw parallel bonds

Call [`line_offset`](#Drawing.line_offset) with a different `offset` for each bond. The offset
is a fraction of the projected length by default. `midlength` sets the
length of the straight middle section, and `smoothing` rounds the bends
(straight middle section and `smoothing` since v0.1.1).

```python
from robodraw import Drawing

d = Drawing()
for offset in (-0.12, 0, 0.12):
    d.line_offset((0, 0), (2, 0), offset, midlength=0.6)
```
