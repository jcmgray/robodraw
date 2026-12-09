# Check changes to offset lines

Developer entry. Draw a bundle of bonds with negative, zero and positive
offsets. Add arrows and labels. Check that shortening keeps the shape of
the bends and that arrows and labels follow the straight middle section.

For a nonzero offset, [`line_offset`](#Drawing.line_offset) draws each bend as a cubic Bézier
segment. It converts `shorten` to signed screen distances so both
shortening options move each endpoint along its bend.
