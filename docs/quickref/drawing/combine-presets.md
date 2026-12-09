# Combine style presets

Define styles in [`Drawing(presets=...)`](#Drawing) and apply them with `preset=`.
Later presets override earlier ones. Keyword arguments override the presets.
Omitting `preset` uses the preset named `None`. Use `preset=()` to skip
all presets for one call.

```python
from robodraw import Drawing

d = Drawing(presets={"node": {"radius": 0.2}, "active": {"color": "orange"}})
d.circle((0, 0), preset=("node", "active"), radius=0.3)
```
