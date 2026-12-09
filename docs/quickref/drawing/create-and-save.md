# Create and save a drawing

Create a [`Drawing`](#Drawing), add elements, then call [`savefig`](#Drawing.savefig). It defaults to
300 DPI and crops the output to fit. Pass extra Matplotlib options like
`transparent=True` or `pad_inches=0.1` directly to `savefig` (since v0.1.1).

```python
from robodraw import Drawing

d = Drawing()
d.circle((0, 0))
```

Save it with a transparent background.

```python
d.savefig("circle.png", transparent=True)
```
