# 2D drawing order

Higher z-orders appear in front. At the same z-order, the element drawn
last appears in front.

| Element | Default 2D z-order |
| --- | ---: |
| Patches ([`patch`](#Drawing.patch), [`patch_around`](#Drawing.patch_around), [`patch_around_circles`](#Drawing.patch_around_circles)) | -0.01 |
| Lines, curves, and shapes ([`line`](#Drawing.line), [`line_offset`](#Drawing.line_offset), [`curve`](#Drawing.curve), [`bezier`](#Drawing.bezier), [`zigzag`](#Drawing.zigzag), [`arrowhead`](#Drawing.arrowhead), [`cup`](#Drawing.cup), [`shape`](#Drawing.shape), [`rectangle`](#Drawing.rectangle)) | 0 |
| Markers ([`circle`](#Drawing.circle), [`dot`](#Drawing.dot), [`regular_polygon`](#Drawing.regular_polygon), [`star`](#Drawing.star), [`wedge`](#Drawing.wedge), [`square`](#Drawing.square), [`cross`](#Drawing.cross), [`marker`](#Drawing.marker)) | 0.01 |
| Text ([`text`](#Drawing.text), [`text_between`](#Drawing.text_between)) | 0.02 |

A rectangle and a line have the same default z-order. To keep the
rectangle in front even if you draw the line last, give the rectangle
`zorder_delta=0.01`.
