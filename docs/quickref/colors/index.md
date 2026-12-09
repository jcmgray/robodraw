# Colors

- [Choose a color by hue, saturation or lightness](hue.md): Pick in-gamut colors with uniform lightness using [`color_okhsl`](#color_okhsl) (primary picker), plus [`color_okhsv`](#color_okhsv) and [`color_oklch`](#color_oklch).
- [Reuse a color for each label](label-colors.md): Map strings, ints, tuples, or sets to stable OKHSL colors with [`color_hash`](#color_hash) and darken outlines with [`color_darken`](#color_darken).
- [Mix, average, and modify colors](mix-and-modify.md): Blend colors with [`color_mix`](#color_mix) and [`color_average`](#color_average), or adjust OKLCH lightness, chroma, hue, and alpha with [`color_modify`](#color_modify).
- [OKLCH color is outside the sRGB gamut and was clipped](gamut.md): Reduce chroma cleanly or raise an error with the `gamut` option.

```{toctree}
:hidden:

hue
label-colors
mix-and-modify
gamut
```
