# Text and layout

## Labels

- [Text alignment](text-alignment.md): Text helpers center on their anchor by default, override with `horizontalalignment` or `verticalalignment`.
- [Use Computer Modern for math labels](math-font.md): Set `matplotlib.rcParams["mathtext.fontset"] = "cm"` for LaTeX-style math text.
- [Offset a bond label](bond-label.md): Shift labels off a bond with a trailing newline or a perpendicular screen-space offset.

## Panels

- [Text bounds](text-bounds.md): Anchor points enter [`bounds()`](#Drawing.bounds), while rendered glyph extents only affect tight exports.
- [Arrange panels in a row](panel-row.md): Measure panel width with [`bounds()`](#Drawing.bounds) and step across with [`translate_screen`](#Drawing.translate_screen).
- [Place an equation to the left of a drawing](equation-label.md): Use [`bounds()`](#Drawing.bounds) and `project=False` to right-align an equation beside a diagram.
- [Put a label in the corner of a panel](panel-label.md): Place labels in axes or figure coordinates with [`label_ax`](#Drawing.label_ax) and [`label_fig`](#Drawing.label_fig).

```{toctree}
:hidden:

text-alignment
math-font
bond-label
text-bounds
panel-row
equation-label
panel-label
```
