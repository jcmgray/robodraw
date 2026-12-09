# A label is hidden behind its marker

Give the label a higher `zorder_delta` than the marker. Passing an explicit
`zorder_delta` replaces the element's default rather than adding to it. For
example, for a marker with `zorder_delta=2`, give its label `zorder_delta=2.1`.

See [2D drawing order](drawing-order.md) for the default values.
