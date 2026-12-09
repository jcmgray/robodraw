# OKLCH color is outside the sRGB gamut and was clipped

Use `gamut="reduce"` in [`color_oklch`](#color_oklch) (since v0.1.1) to keep the lightness
and hue and reduce the chroma until the color fits in sRGB. In `color_oklch`,
`c=1` means an OKLCH chroma of 0.4. The maximum chroma that sRGB can display
depends on the lightness and hue. Use `gamut="raise"` to get a [`ValueError`](#ValueError)
for a color outside that range.

```python
from robodraw import color_oklch

blue = color_oklch(0.5, 1, 0.73, gamut="reduce")
```
