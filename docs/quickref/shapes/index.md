# Shapes and groups

- [Highlight a group of points](highlight-group.md): Draw a padded convex outline with `patch_around` or pass custom corners to `shape`/`patch`.
- [Draw a rectangle around a segment](rectangle.md): Draw a thick square-ended segment or centered square with `rectangle(a, b, radius=r)`.
- [Rectangle with 3D coordinates raises a ValueError](rectangle-in-3d.md): Project a 3D anchor with `project=False` for a screen square or pass four 3D corners to `shape`.
- [Point a triangle along a bond](orient-triangle.md): Compute `regular_polygon(..., orientation=...)` from projected endpoint coordinates.

```{toctree}
:hidden:

highlight-group
rectangle
rectangle-in-3d
orient-triangle
```
