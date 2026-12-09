# Keep whole layers in order

Give each layer its own `zorder_delta`. Space the offsets farther apart than the
full range of projected depths.
For example, offsets of 0, 10 and 20 separate bra, intermediate and ket
elements when the depth range is less than 10.
