# Depth and layering

## Drawing order

- [Depth and z-order](depth.md): How 3D elements compute z-order from projected depth, `zorder_aggregate`, and `zorder_delta`.
- [2D drawing order](drawing-order.md): Default 2D z-order values for patches, lines, markers, and text, plus tie-breaking order.
- [Keep whole layers in order](separate-layers.md): Separate bra, intermediate, and ket layers with `zorder_delta` gaps wider than the depth span.

## Troubleshooting

- [A label is hidden behind its marker](hidden-label.md): Give the label a higher `zorder_delta` because an explicit delta replaces the default.
- [Unknown zorder_aggregate 'median'](unknown-aggregate.md): Use `"mean"`, `"min"`, `"max"`, or pass a custom callable taking an iterator of depths.
- [A bond covers one of its markers](bond-over-marker.md): Use `zorder_aggregate="min"` and a lower `zorder_delta` so bonds sit behind their endpoints.

```{toctree}
:hidden:

depth
drawing-order
separate-layers
hidden-label
unknown-aggregate
bond-over-marker
```
