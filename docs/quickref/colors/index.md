# Colors

- [Reuse a color for each label](label-colors.md): Map labels to stable colors with [`hash_to_color`](#hash_to_color) and darken outlines with [`darken_color`](#darken_color).
- [Choose a color by hue, saturation or lightness](hue.md): Pick colors in `[0, 1]` with [`color_oklch`](#color_oklch), [`color_okhsl`](#color_okhsl), and [`color_okhsv`](#color_okhsv).
- [OKLCH color is outside the sRGB gamut and was clipped](gamut.md): Reduce chroma cleanly or raise an error with the `gamut` option.

```{toctree}
:hidden:

label-colors
hue
gamut
```
