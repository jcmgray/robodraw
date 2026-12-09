# Can't mix 2D and 3D coordinates in one call

Use points of the same dimension within each element. A drawing can
contain both 2D and 3D elements. To connect an already projected point to a 3D
point, project the 3D point first and draw the line in screen coordinates.
See [Place an element in screen coordinates](screen-coordinates.md).
