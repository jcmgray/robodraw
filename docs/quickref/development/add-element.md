# Add a drawing method

Developer entry. Drawing methods add matplotlib artists directly to
`d.ax`. Remove drawing options such as `radius` before passing styles
to matplotlib. Follow the existing preset and
[projection](../coordinates/project-elements.md) conventions,
and default to `clip_on=False`. Add a NumPy-style docstring.

For filled markers, reuse [`_project_and_parse_style_for_marker`](#Drawing._project_and_parse_style_for_marker). It uses
`color` for the face and a darker shade for the edge by default.

In tests, inspect the artists on `d.ax` and use [`d.project()`](#Drawing.project) for
expected positions. For a geometry change, render the same example
with the old and new code and compare the figures.
