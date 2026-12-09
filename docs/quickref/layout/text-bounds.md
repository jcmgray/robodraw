# Text bounds

[`text`](#Drawing.text) and [`text_between`](#Drawing.text_between) add their anchor points to the drawing bounds.
The rendered letters do not affect [`bounds()`](#Drawing.bounds) or [`scale_figsize()`](#Drawing.scale_figsize).
Leave room for labels between panels. By default, text can extend beyond
the axes. [`savefig(bbox_inches="tight")`](#Drawing.savefig) includes that text, so the saved
figure can be larger.
