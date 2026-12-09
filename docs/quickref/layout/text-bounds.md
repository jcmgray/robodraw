# Text bounds

`text` and `text_between` add their anchor points to the drawing bounds.
The rendered letters do not affect `bounds()` or `scale_figsize()`.
Leave room for labels between panels. By default, text can extend beyond
the axes. `savefig(bbox_inches="tight")` includes that text, so the saved
figure can be larger.
