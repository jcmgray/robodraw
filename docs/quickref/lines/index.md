# Lines and bonds

## Bonds

- [Stop a line at a marker edge](shorten.md): Shorten bonds in screen units (`shorten_screen`) or 3D units (`shorten`), including per-end tuples.
- [Draw parallel bonds](parallel-bonds.md): Separate multiple bonds with [`line_offset`](#Drawing.line_offset), `midlength`, and `smoothing`.
- [Add arrows and labels to a bond](arrows-and-labels.md): Configure `arrowhead` (including `relative=False` and `arrowhead=False`) and inline `text` options.
- [Keep offset bond height consistent](offset-height.md): Choose `relative=True` vs `relative=False` on [`line_offset`](#Drawing.line_offset) and see how shortening preserves the middle offset.
- [Draw a mark across a bond](mark-across-bond.md): Build a bond-aligned frame with [`get_rotator_and_inverse`](#get_rotator_and_inverse) in projected screen coordinates.

## Curves and cups

- [Curves, Bézier paths and zigzags](curves.md): Pick between [`curve`](#Drawing.curve), [`bezier`](#Drawing.bezier), and [`zigzag`](#Drawing.zigzag) for curved or jagged bonds.
- [Cups with 3D endpoints](cups-in-3d.md): Project 3D endpoints first and pass `project=False` to [`cup`](#Drawing.cup).
- [Make a cup shallower](cup-depth.md): Control cup depth with `flatness` and side with `which="left"` or `"right"`.

## Development

- [Check changes to offset lines](check-offset-lines.md): Developer entry on verifying [`line_offset`](#Drawing.line_offset) bundles, shortening, arrows, and labels.

```{toctree}
:hidden:

shorten
parallel-bonds
arrows-and-labels
offset-height
mark-across-bond
curves
cups-in-3d
cup-depth
check-offset-lines
```
