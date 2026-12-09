# Scale a whole shape

Developer entry. Use [`_project_coos`](#Drawing._project_coos) for positions. For example, a
circle has a projected center and a radius in screen units. To stretch a
whole patch along with the drawing, apply an [`Affine2D`](#matplotlib.transforms.Affine2D) transform to it.
[`cup`](#Drawing.cup) uses this for its arc so the curve and its endpoints scale together.
