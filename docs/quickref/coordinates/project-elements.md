# Projection in element methods

Developer entry. Use [`_project_coos`](#Drawing._project_coos) to project points, track 3D
bounds, and set the default z-order. It calls [`project()`](#Drawing.project), which
applies both translations and scaling without changing the bounds.
When calling another drawing method with those screen coordinates and
the styles you already applied, pass `project=False` and `preset=()`.
This keeps the inner call from projecting the points or applying the
default preset a second time.
