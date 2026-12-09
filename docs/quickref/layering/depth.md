# Depth and z-order

A 3D element's default z-order is its projected depth plus `zorder_delta`.
For a line, the depth is the mean of the endpoint depths unless you pass
another `zorder_aggregate`. An explicit `zorder` sets the final order.
