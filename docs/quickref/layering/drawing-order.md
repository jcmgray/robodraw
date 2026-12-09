# 2D drawing order

Higher z-orders appear in front. At the same z-order, the element drawn
last appears in front.

| Element | Default 2D z-order |
| --- | ---: |
| Patches (`patch`, `patch_around`, `patch_around_circles`) | -0.01 |
| Lines, curves, and shapes (`line`, `line_offset`, `curve`, `bezier`, `zigzag`, `arrowhead`, `cup`, `shape`, `rectangle`) | 0 |
| Markers (`circle`, `dot`, `regular_polygon`, `star`, `wedge`, `square`, `cross`, `marker`) | 0.01 |
| Text (`text`, `text_between`) | 0.02 |

A rectangle and a line have the same default z-order. To keep the
rectangle in front even if you draw the line last, give the rectangle
`zorder_delta=0.01`.
