# Make a cup shallower

Increase `flatness` in [`d.cup(a, b, flatness=2)`](#Drawing.cup). With the default
`extend=0`, the depth perpendicular to the line from `a` to `b` is
half their distance divided by `flatness`. This works at any angle
(since v0.1.1). Pass `which="right"` (since v0.1.1) to bend to the right
side of the line from `a` to `b` instead of the default `"left"`.
