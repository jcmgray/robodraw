# Add arrows and labels to a bond

Pass `arrowhead=True` or a dictionary of options to [`line`](#Drawing.line) or [`line_offset`](#Drawing.line_offset).
The arrowhead inherits the bond's style and sits on the shortened line (or
the straight middle section of `line_offset`). Set `relative=False` in that
dictionary for a fixed-size arrowhead, or pass `arrowhead=False` (since
v0.1.1) to disable an arrow set by a preset.

Pass `text`, `text_left`, or `text_right` to place labels along the bond.
For a label beside it, see [offset a bond label](../layout/bond-label.md).

```python
from robodraw import Drawing

d = Drawing(presets={"bond": {"arrowhead": {"relative": False}}})
d.line((0, 0), (2, 1), preset="bond", text="bond")
d.line((0, -1), (2, 0), preset="bond", arrowhead=False)
```
