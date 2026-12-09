# Changelog

Release notes are maintained on the [GitHub releases page](https://github.com/jcmgray/robodraw/releases).

## v0.1.1 (unreleased)

**Features:**

- Add [`color_oklch`](#color_oklch), [`color_okhsl`](#color_okhsl) and [`color_okhsv`](#color_okhsv) for choosing colors with inputs in `[0, 1]`. They return RGBA colors ready to use with matplotlib.
- Add [`color_mix`](#color_mix), [`color_average`](#color_average) and [`color_modify`](#color_modify) for blending colors and adjusting their lightness, chroma, hue and alpha in OKLab and OKLCH.
- Add [`color_hash`](#color_hash), which maps labels such as strings, ints, tuples and sets to stable colors picked in OKHSL.
- [`hash_to_color`](#hash_to_color) now picks colors in OKHSL, so its colors change slightly. It still returns a hex string and accepts the same options as [`color_hash`](#color_hash).
- Add [`color_auto`](#color_auto), [`color_darken`](#color_darken), [`color_get`](#color_get) and [`color_jitter`](#color_jitter) as new names for `auto_colors`, `darken_color`, `get_color` and `jitter_color`. The old names still work.
- [`color_get`](#color_get) (and `get_color`) now always returns an RGBA color, with `alpha` defaulting to 1.
- Allow [`Drawing.translate`](#Drawing.translate) and [`Drawing.translate_screen`](#Drawing.translate_screen) to set a permanent offset when called directly. Using either in a `with` block still gives a temporary offset.
- Add [`Drawing.project`](#Drawing.project), which gives the screen position of a 2D or 3D coordinate, and [`Drawing.bounds`](#Drawing.bounds), which gives the screen space bounding box of everything drawn so far. Bounds are now tracked with an external `ax` too, while its limits are still left alone.
- Allow `project=False` in element methods that take 2D coordinates (including [`Drawing.cup`](#Drawing.cup)), for drawing directly in screen coordinates.
- Support `which="right"` in [`Drawing.cup`](#Drawing.cup).
- Lines, offset lines, zigzags, curves, Bezier curves and text between points can now be shortened by a distance measured on screen with `shorten_screen`, for example to stop exactly at the edge of a marker.
- [`Drawing.line_offset`](#Drawing.line_offset) now draws a straight middle section with rounded bends, set by `midlength` and `smoothing`, and keeps its shape when shortened.
- Use a subtler default grid color and opacity for dark backgrounds.
- Add a broad test suite, contribution and development guides, and a code of conduct.
- Add a tool to turn changelog references into links for github release notes.
- Add a quickref with entries for common drawing tasks, concepts, troubleshooting, and development.
- Pass extra [`Drawing.savefig`](#Drawing.savefig) options through to matplotlib.
- Update CI and release actions, add monthly Dependabot updates for github actions

**Bug Fixes:**

- Report mixed 2D and 3D coordinates, including when shortening a path, and raise clear errors when 3D coordinates are passed to [`Drawing.cup`](#Drawing.cup) or [`Drawing.rectangle`](#Drawing.rectangle).
- Fix [`Drawing.grid`](#Drawing.grid) and [`Drawing.grid3d`](#Drawing.grid3d) double-applying active translations or scaling and inheriting the default `None` preset.
- Keep cup arcs joined to their endpoints at different flatness settings.
- Use the drawing's `drawcolor` as the default color for cups.
- Raise a clear error for an unknown `zorder_aggregate` name and keep the 3D bounds unchanged if the aggregate raises an exception.
- Fix arrowheads, labels and offset curves being translated or scaled twice when drawn by [`Drawing.line`](#Drawing.line) or [`Drawing.line_offset`](#Drawing.line_offset).
- Fix circular markers, stars and crosses being translated or scaled twice.
- Fix [`Drawing.patch_around`](#Drawing.patch_around) and [`Drawing.patch_around_circles`](#Drawing.patch_around_circles) applying translation and scaling twice.
- Make the straight sections of [`Drawing.cup`](#Drawing.cup) match the arc's color, linewidth, line style, opacity and depth order.
- Fix cup arcs ignoring translation and scaling
- Fix presets causing invalid matplotlib keyword errors in compound elements, or infinite recursion for arrowheads with `reverse="both"`.
- Make [`Drawing.curve`](#Drawing.curve) shorten its endpoints before projection, matching lines, zigzags and Bezier curves. This changes endpoint positions for shortened curves drawn with projection or scaling.
- Fix `arrowhead=False` raising an error in `line` and `line_offset`.
- Fix `line_offset` raising an error when shortened with an arrowhead.
- Allow [`Drawing.line_offset`](#Drawing.line_offset) with `midlength=0` to draw an arrowhead at the bend.
- Keep coincident endpoints unchanged when shortening a line, avoiding division by zero in 3D.
- Fix README image links and API documentation links.
