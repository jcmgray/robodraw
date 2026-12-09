# Drawing

## Figures

- [Create and save a drawing](create-and-save.md): Build a [`Drawing`](#Drawing) and export it with [`savefig`](#Drawing.savefig) defaults and forwarded Matplotlib options.
- [Axes limits stay fixed with my own axes](existing-axes.md): Pass `adjust_lims=True` when drawing onto an external Matplotlib `ax`.

## Styles

- [Combine style presets](combine-presets.md): Define named presets, compose multiple presets in order, and skip presets with `preset=()`.
- [Drawing has no preset 'foo' yet](missing-preset.md): Define presets on [`d.presets`](#Drawing.presets) before referencing them to avoid the missing-preset warning.
- [Set the default drawing colors](default-colors.md): Override the default dark-gray lines and shape fills with `drawcolor` and `shapecolor`.
- [Drawing units and points](drawing-units.md): Tell which sizes scale with [`scale_figsize`](#Drawing.scale_figsize) (drawing units) and which stay fixed (points).

## Grid and figure size

- [Add gridlines](gridlines.md): Draw 2D or 3D placement grids after adding geometry and tune margins, subdivisions, and tick labels.
- [3D limits are not set](missing-3d-limits.md): Draw at least one 3D element before calling [`grid3d()`](#Drawing.grid3d) so 3D bounds are populated.
- [Size the figure to fit the drawing](figure-size.md): Call [`scale_figsize(scale)`](#Drawing.scale_figsize) last to size the figure from tracked screen bounds.

```{toctree}
:hidden:

create-and-save
existing-axes
combine-presets
missing-preset
default-colors
drawing-units
gridlines
missing-3d-limits
figure-size
```
