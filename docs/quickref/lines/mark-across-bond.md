# Draw a mark across a bond

Project both ends, then use [`get_rotator_and_inverse`](#get_rotator_and_inverse) to work along
and across the bond. In these coordinates the bond starts at zero and
runs along the x-axis. Convert the mark's ends back to screen coordinates.

```python
from robodraw import Drawing
from robodraw.schematic import get_rotator_and_inverse

d = Drawing()
a, b = (0, 0, 0), (2, 1, 1)
d.line(a, b)
pa, pb = d.project(a), d.project(b)
forward, inverse = get_rotator_and_inverse(pa, pb)
length, _ = forward(*pb)
x = length / 2
d.line(inverse(x, -0.1), inverse(x, 0.1), project=False)
```
