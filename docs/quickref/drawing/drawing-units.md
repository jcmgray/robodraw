# Drawing units and points

Marker radii, shortening distances, zigzag widths and arrowheads drawn
with `relative=False` are measured in drawing units. They grow with the
diagram when you increase [`scale_figsize`](#Drawing.scale_figsize). Matplotlib measures
`linewidth` and `fontsize` in points (72 per inch), so they keep their
printed size.
