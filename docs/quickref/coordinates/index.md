# Coordinates

## Projection

- [Choose a 3D projection](choose-projection.md): Configure isometric, orthographic, or axonometric projections on [`Drawing`](#Drawing).
- [Unknown projection mode: 'perspective'](unknown-projection.md): Use parallel `"orthographic"` or `"axonometric"` projections instead of perspective.
- [Can't mix 2D and 3D coordinates in one call](mixed-dimensions.md): Keep coordinates uniform per call or project 3D points into screen space first.

## Position and bounds

- [Translate before or after projection](translate.md): Shift geometry with [`translate`](#Drawing.translate) (lasting or scoped) or move projected panels with [`translate_screen`](#Drawing.translate_screen).
- [Place an element in screen coordinates](screen-coordinates.md): Use [`project()`](#Drawing.project) and `project=False` to draw directly in projected screen space.
- [Get the drawing bounds](bounds.md): Read `(xmin, xmax, ymin, ymax)` in screen coordinates with [`bounds()`](#Drawing.bounds).

## Development

- [Projection in element methods](project-elements.md): Developer entry on [`_project_coos`](#Drawing._project_coos) and passing `project=False, preset=()` to inner calls.
- [Scale a whole shape](transform-shape.md): Developer entry on transforming positions with [`_project_coos`](#Drawing._project_coos) versus whole patches with [`Affine2D`](#matplotlib.transforms.Affine2D).

```{toctree}
:hidden:

choose-projection
unknown-projection
mixed-dimensions
translate
screen-coordinates
bounds
project-elements
transform-shape
```
