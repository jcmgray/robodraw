# Keep offset bond height consistent

With `relative=True` (the default), [`line_offset`](#Drawing.line_offset) takes `offset` as a
fraction of the full projected bond length. Shortening moves the ends along
the bends and keeps the straight middle at that original offset (since v0.1.1).

To get the same bend height across bonds of different lengths, pass
`relative=False`. For a gap measured on screen at marker edges, pass
`shorten_screen`.

```python
from robodraw import Drawing

d = Drawing()
d.line_offset((0, 0), (1, 0), 0.2, relative=False)
d.line_offset((0, -0.5), (3, -0.5), 0.2, relative=False)
```
