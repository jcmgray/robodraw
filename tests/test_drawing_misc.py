"""Construction variants, coordinate context managers, and file output."""

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_rgba
from matplotlib.transforms import Affine2D

from robodraw import Drawing


@pytest.mark.parametrize(
    "projection",
    [
        ("orthographic", 20, 40),
        (20, 40),
        "orthographic",
        "axonometric",
        "isometric",
        ("axonometric", 30, 150),
    ],
)
def test_construct_with_projection_variants(projection):
    d = Drawing(projection=projection)
    # projection is usable
    assert len(d._3d_project(1, 2, 3)) == 2


def test_construct_with_scales_and_presets():
    d = Drawing(xscale=2, yscale=3, presets={"p": {"color": "red"}})
    assert d._2d_project(1, 1) == pytest.approx((2.0, 3.0))
    assert d.presets["p"] == {"color": "red"}


def test_external_ax_disables_lim_adjustment():
    fig, ax = plt.subplots()
    d = Drawing(ax=ax)
    assert d.fig_owner is False
    assert d.adjust_lims is False
    assert d.ax is ax

    xlim_before = ax.get_xlim()
    d.circle((100, 100), radius=1)
    # we don't own the figure, so limits must be left untouched
    assert ax.get_xlim() == xlim_before
    # but the bounds are still tracked
    assert d.bounds() == pytest.approx((98.9, 101.1, 98.9, 101.1))


def test_external_ax_adjust_lims_can_be_forced():
    fig, ax = plt.subplots()
    d = Drawing(ax=ax, adjust_lims=True)
    assert d.adjust_lims is True
    d.circle((5, 5), radius=0.5)
    assert d._xmin is not None


def test_translate_offsets_then_restores(drawing):
    with drawing.translate(10, 5):
        assert drawing._offset == (10, 5, 0)
        drawing.circle((0, 0))
    # restored after the block
    assert drawing._offset == (0, 0, 0)
    assert tuple(drawing.ax.patches[-1].center) == pytest.approx((10.0, 5.0))


def test_translate_permanently_offsets_and_accumulates(drawing):
    drawing.translate(10, 5, 2)
    drawing.translate(-3, 1, 4)
    assert drawing._offset == (7, 6, 6)

    drawing.circle((0, 0))
    assert tuple(drawing.ax.patches[-1].center) == pytest.approx((7.0, 6.0))


def test_translate_context_restores_permanent_offset(drawing):
    drawing.translate(10, 5, 2)
    with drawing.translate(1, 2, 3):
        assert drawing._offset == (11, 7, 5)
    assert drawing._offset == (10, 5, 2)


def test_translate_nested(drawing):
    with drawing.translate(1, 1):
        with drawing.translate(2, 3):
            assert drawing._offset == (3, 4, 0)
        assert drawing._offset == (1, 1, 0)
    assert drawing._offset == (0, 0, 0)


def test_project_2d_applies_translations_and_scale():
    d = Drawing(xscale=2, yscale=3)
    with d.translate(1, 2), d.translate_screen(10, 20):
        assert d.project((1, 1)) == pytest.approx((14.0, 29.0))
    assert d.project((1, 1)) == pytest.approx((2.0, 3.0))


@pytest.mark.parametrize("projection", ["orthographic", "isometric"])
def test_project_3d_matches_drawn_marker(projection):
    d = Drawing(projection=projection)
    with d.translate(1, 2, 3), d.translate_screen(4, 5):
        xy = d.project((1, 1, 1))
        d.circle((1, 1, 1))
    assert tuple(d.ax.patches[-1].center) == pytest.approx(xy)
    x, y = d._3d_project(2, 3, 4)
    assert xy == pytest.approx((x + 4, y + 5))


def test_project_does_not_change_bounds():
    d = Drawing()
    d.project((5, 5, 5))
    d.project((5, 5))
    assert d.bounds() is None
    assert d._3d_xmin is None


def test_bounds_track_drawn_elements():
    d = Drawing()
    assert d.bounds() is None
    d.line((0, 0), (2, 1))
    assert d.bounds() == pytest.approx((0.0, 2.0, 0.0, 1.0))
    with d.translate_screen(3, 0):
        d.line((0, 0), (0, -1))
    assert d.bounds() == pytest.approx((0.0, 3.0, -1.0, 1.0))


def test_translate_screen_offsets_then_restores(drawing):
    with drawing.translate_screen(3, 4):
        assert drawing._screen_offset == (3, 4)
        drawing.circle((0, 0))
    assert drawing._screen_offset == (0, 0)
    assert tuple(drawing.ax.patches[-1].center) == pytest.approx((3.0, 4.0))


@pytest.mark.parametrize("element", ["o", ".", "star", "cross"])
@pytest.mark.parametrize("coo", [(1, 2), (1, 2, 3)])
@pytest.mark.parametrize("projection", ["orthographic", "isometric"])
def test_marker_translation_and_scaling_applied_once(element, coo, projection):
    d = Drawing(projection=projection, xscale=1.5, yscale=0.75, zscale=1.25)
    translated = tuple(c + offset for c, offset in zip(coo, (5, -2, 1)))
    if len(coo) == 3:
        center = d._3d_project(*translated)
        zorder = d._coo_to_zorder(*translated) + 0.01
    else:
        center = d._2d_project(*translated)
        zorder = 0.01
    center = (center[0] + 3, center[1] + 4)
    radius = 0.2

    with d.translate(5, -2, 1), d.translate_screen(3, 4):
        if element in ("o", "."):
            d.marker(coo, marker=element, radius=radius)
        else:
            getattr(d, element)(coo, radius=radius)

    if element in ("o", "."):
        (circle,) = d.ax.patches
        assert circle.center == pytest.approx(center)
        assert circle.radius == pytest.approx(radius)
        assert circle.get_zorder() == pytest.approx(zorder)
    else:
        assert len(d.ax.lines) == (9 if element == "star" else 4)
        for line in d.ax.lines:
            start, end = line.get_xydata()
            assert start == pytest.approx(center)
            assert np.linalg.norm(end - start) == pytest.approx(radius)
            assert line.get_zorder() == pytest.approx(zorder)


@pytest.mark.parametrize("ext", ["png", "svg"])
def test_savefig_writes_nonempty_file(tmp_path, drawing, ext):
    drawing.circle((0, 0))
    out = tmp_path / f"out.{ext}"
    drawing.savefig(out)
    assert out.exists()
    assert out.stat().st_size > 0


@pytest.mark.parametrize(
    "method,radius",
    [
        ("patch_around", 0.0),
        ("patch_around", 0.2),
        ("patch_around_circles", 0.2),
    ],
)
@pytest.mark.parametrize("ndim", [2, 3])
@pytest.mark.parametrize("projection", ["orthographic", "isometric"])
def test_boundary_patch_transforms_applied_once(
    method, radius, ndim, projection
):
    d = Drawing(projection=projection, xscale=1.5, yscale=0.75, zscale=1.25)
    coos = [coo[:ndim] for coo in [(0, 0, 0), (2, 0, 1), (1, 1, 2)]]
    if method == "patch_around_circles":
        coos = coos[:2]
    translated = [
        tuple(c + offset for c, offset in zip(coo, (5, -2, 1))) for coo in coos
    ]
    project = d._3d_project if ndim == 3 else d._2d_project
    projected = [project(*coo) for coo in translated]
    projected = [(x + 3, y + 4) for x, y in projected]

    def draw_patch(drawing, points):
        style = {"linewidth": 2.5, "edgecolor": "red", "zorder_delta": 0.3}
        if method == "patch_around":
            drawing.patch_around(points, radius=radius, **style)
        else:
            drawing.patch_around_circles(
                points[0], radius, points[1], radius * 1.5, **style
            )

    expected = Drawing()
    draw_patch(expected, projected)
    with d.translate(5, -2, 1), d.translate_screen(3, 4):
        draw_patch(d, coos)

    (patch,) = d.ax.patches
    (reference,) = expected.ax.patches
    np.testing.assert_allclose(
        patch.get_path().vertices, reference.get_path().vertices
    )
    np.testing.assert_array_equal(
        patch.get_path().codes, reference.get_path().codes
    )
    zorder = (
        min(d._coo_to_zorder(*coo) for coo in translated) if ndim == 3 else 0
    )
    assert patch.get_zorder() == pytest.approx(zorder + 0.3)
    assert patch.get_linewidth() == reference.get_linewidth()
    assert patch.get_edgecolor() == reference.get_edgecolor()
    assert (d._xmin, d._xmax, d._ymin, d._ymax) == pytest.approx(
        (expected._xmin, expected._xmax, expected._ymin, expected._ymax)
    )


def _screen_geometry(ax):
    return (
        [
            p.get_path().transformed(p.get_patch_transform()).vertices
            for p in ax.patches
        ]
        + [ln.get_xydata() for ln in ax.lines]
        + [(*t.get_position(), t.get_rotation()) for t in ax.texts]
    )


def _zorders(ax):
    return [a.get_zorder() for a in (*ax.patches, *ax.lines, *ax.texts)]


@pytest.mark.parametrize(
    "method,args,kwargs",
    [
        ("text", ((1, 1), "a"), {}),
        ("text_between", ((0, 0), (2, 1), "a"), {}),
        ("circle", ((1, 1),), {}),
        ("wedge", ((1, 1), 0, 90), {}),
        ("dot", ((1, 1),), {}),
        ("regular_polygon", ((1, 1),), {}),
        ("marker", ((1, 1),), {}),
        ("square", ((1, 1),), {}),
        ("star", ((1, 1),), {}),
        ("cross", ((1, 1),), {}),
        ("line", ((0, 0), (2, 1)), {}),
        ("line", ((0, 0), (2, 1)), {"text": "a", "arrowhead": True}),
        ("line_offset", ((0, 0), (2, 1), 0.2), {}),
        ("line_offset", ((0, 0), (2, 1), 0.2), {"text": "a"}),
        ("zigzag", ((0, 0), (2, 1)), {}),
        ("arrowhead", ((0, 0), (2, 1)), {}),
        ("rectangle", ((0, 0), (2, 1)), {}),
        ("curve", ([(0, 0), (2, 0), (1, 1)],), {}),
        ("shape", ([(0, 0), (2, 0), (1, 1)],), {}),
        ("patch", ([(0, 0), (2, 0), (1, 1)],), {}),
        ("patch_around", ([(0, 0), (2, 0), (1, 1)],), {}),
        ("bezier", ([(0, 0), (1, 1), (2, 1), (3, 0)],), {}),
        ("patch_around_circles", ((0, 0), 0.3, (2, 1), 0.3), {}),
    ],
)
def test_project_false_uses_screen_coordinates(method, args, kwargs):
    expected = Drawing()
    getattr(expected, method)(*args, **kwargs)
    d = Drawing(xscale=1.5, yscale=0.75)
    with d.translate(5, -2), d.translate_screen(3, 4):
        getattr(d, method)(*args, project=False, **kwargs)
    got = _screen_geometry(d.ax)
    want = _screen_geometry(expected.ax)
    assert len(got) == len(want) > 0
    for g, w in zip(got, want):
        assert np.asarray(g) == pytest.approx(np.asarray(w))
    assert d.bounds() == pytest.approx(expected.bounds())
    assert _zorders(d.ax) == pytest.approx(_zorders(expected.ax))


@pytest.mark.parametrize("extend", [0.0, 0.5])
@pytest.mark.parametrize("coos", [((0, 0), (2, 0)), ((1, -1), (3, 2))])
@pytest.mark.parametrize(
    "scale,offset,screen_offset",
    [
        ((1, 1), (5, -2), (0, 0)),
        ((1.5, 0.75), (0, 0), (0, 0)),
        ((1, 1), (0, 0), (3, 4)),
        ((-1.5, 0.75), (5, -2), (3, 4)),
    ],
)
def test_cup_transforms_apply_to_arc_and_extensions(
    extend, coos, scale, offset, screen_offset
):
    reference = Drawing()
    reference.cup(*coos, extend=extend)
    d = Drawing(xscale=scale[0], yscale=scale[1])
    with d.translate(*offset), d.translate_screen(*screen_offset):
        d.cup(*coos, extend=extend)

    def project(points):
        points = [
            d._2d_project(x + offset[0], y + offset[1]) for x, y in points
        ]
        return np.array(points) + screen_offset

    (base_arc,) = reference.ax.patches
    base_vertices = base_arc.get_patch_transform().transform(
        base_arc.get_path().vertices
    )
    (arc,) = d.ax.patches
    vertices = d.ax.transData.inverted().transform(
        arc.get_transform().transform(arc.get_path().vertices)
    )
    np.testing.assert_allclose(vertices, project(base_vertices), atol=1e-12)
    assert len(d.ax.lines) == len(reference.ax.lines)
    for line, base_line in zip(d.ax.lines, reference.ax.lines):
        np.testing.assert_allclose(
            line.get_xydata(), project(base_line.get_xydata())
        )
    if extend:
        np.testing.assert_allclose(
            vertices[0], d.ax.lines[1].get_xydata()[-1], atol=1e-12
        )
        np.testing.assert_allclose(
            vertices[-1], d.ax.lines[0].get_xydata()[-1], atol=1e-12
        )

    corners = project(
        [
            (x, y)
            for x in (reference._xmin, reference._xmax)
            for y in (reference._ymin, reference._ymax)
        ]
    )
    assert (d._xmin, d._xmax, d._ymin, d._ymax) == pytest.approx(
        (
            corners[:, 0].min(),
            corners[:, 0].max(),
            corners[:, 1].min(),
            corners[:, 1].max(),
        )
    )


def test_cup_custom_transform_keeps_extensions_connected():
    d = Drawing(xscale=1.5, yscale=0.75)
    transform = Affine2D().rotate_deg(25) + d.ax.transData
    with d.translate(5, -2), d.translate_screen(3, 4):
        d.cup((0, 0), (2, 0), extend=0.5, transform=transform)
    (arc,) = d.ax.patches
    vertices = arc.get_transform().transform(arc.get_path().vertices)
    for vertex, line in zip(vertices[[0, -1]], reversed(d.ax.lines)):
        end = line.get_transform().transform(line.get_xydata()[-1])
        np.testing.assert_allclose(vertex, end)


def test_translate_line_arrowhead_not_doubly_translated(drawing):
    with drawing.translate(5, 0):
        drawing.line((-0.5, 0.7), (-0.5, -0.5), arrowhead={"center": 1.0})
    arrow, line = drawing.ax.lines
    assert line.get_xydata()[-1] == pytest.approx(
        drawing._2d_project(4.5, -0.5)
    )
    # the arrowhead tip is the middle vertex, here at the line end
    assert arrow.get_xydata()[1] == pytest.approx(
        drawing._2d_project(4.5, -0.5)
    )


def test_translate_line_offset_delegations_not_doubly_translated(drawing):
    with drawing.translate(5, 0):
        drawing.line_offset((0, 0), (2, 0), 0.0, arrowhead=True, text="a")
    (curve,) = drawing.ax.patches
    verts = curve.get_path().vertices
    assert verts[0] == pytest.approx(drawing._2d_project(5, 0))
    assert verts[-1] == pytest.approx(drawing._2d_project(7, 0))
    # arrowhead tip and text both sit halfway along
    (arrow,) = drawing.ax.lines
    assert arrow.get_xydata()[1] == pytest.approx(drawing._2d_project(6, 0))
    (text,) = drawing.ax.texts
    assert text.get_position() == pytest.approx(drawing._2d_project(6, 0))


class TestCup:
    def arc_vertices(self, d):
        (arc,) = d.ax.patches
        return d.ax.transData.inverted().transform(
            arc.get_transform().transform(arc.get_path().vertices)
        )

    @pytest.mark.parametrize(
        "cooa,coob",
        [((0, 0), (2, 0)), ((0, 0), (0, 2)), ((1, -1), (3, 1))],
    )
    @pytest.mark.parametrize("flatness", [0.5, 1.0, 2.0])
    def test_flatness_keeps_ends_and_sets_depth(self, cooa, coob, flatness):
        d = Drawing()
        d.cup(cooa, coob, flatness=flatness)
        vertices = self.arc_vertices(d)
        assert vertices[0] == pytest.approx(coob, abs=1e-9)
        assert vertices[-1] == pytest.approx(cooa, abs=1e-9)
        # depth measured to the left of the line from cooa to coob
        cooa, coob = np.array(cooa), np.array(coob)
        chord = coob - cooa
        diam = np.linalg.norm(chord)
        left = np.array([-chord[1], chord[0]]) / diam
        depth = (vertices - cooa) @ left
        assert depth.max() == pytest.approx(diam / (2 * flatness), rel=1e-3)
        assert depth.min() == pytest.approx(0, abs=1e-9)

    def test_uses_drawcolor(self):
        d = Drawing(drawcolor="purple")
        d.cup((0, 0), (0, 1))
        (arc,) = d.ax.patches
        assert arc.get_edgecolor() == to_rgba("purple")

    def test_color_sets_edge(self):
        d = Drawing()
        d.cup((0, 0), (0, 1), color="red")
        (arc,) = d.ax.patches
        assert arc.get_edgecolor() == to_rgba("red")

    def test_angle_rotates_arc(self, drawing):
        drawing.cup((0, 0), (2, 0), angle=20)
        (arc,) = drawing.ax.patches
        assert arc.angle == pytest.approx(-70)

    @pytest.mark.parametrize("extend", [0.0, 0.4])
    def test_which_right_bends_to_right(self, extend):
        d = Drawing()
        d.cup((0, 0), (2, 0), extend=extend, which="right")
        vertices = self.arc_vertices(d)
        assert vertices[0] == pytest.approx((0, -extend), abs=1e-9)
        assert vertices[-1] == pytest.approx((2, -extend), abs=1e-9)
        assert vertices[:, 1].min() == pytest.approx(-(1 + extend), rel=1e-3)
        assert vertices[:, 1].max() == pytest.approx(-extend, abs=1e-9)
        if extend:
            assert len(d.ax.lines) == 2
            ends = sorted(tuple(line.get_xydata()[-1]) for line in d.ax.lines)
            assert ends[0] == pytest.approx((0, -extend))
            assert ends[1] == pytest.approx((2, -extend))

    def test_unknown_which_raises(self, drawing):
        with pytest.raises(ValueError, match="Unknown cup side"):
            drawing.cup((0, 0), (2, 0), which="up")

    @pytest.mark.parametrize("extend", [0.0, 0.5])
    def test_project_false_skips_transforms(self, extend):
        ref = Drawing()
        ref.cup((1, 2), (3, 2), extend=extend)

        d = Drawing(xscale=2, yscale=3)
        with d.translate(5, -2), d.translate_screen(10, 20):
            d.cup((1, 2), (3, 2), extend=extend, project=False)

        assert self.arc_vertices(d) == pytest.approx(
            self.arc_vertices(ref), abs=1e-9
        )
        assert len(d.ax.lines) == len(ref.ax.lines)
        for line, ref_line in zip(d.ax.lines, ref.ax.lines):
            assert line.get_xydata() == pytest.approx(ref_line.get_xydata())
        assert d.bounds() == pytest.approx(ref.bounds())

    def test_3d_endpoints_raise(self, drawing):
        with pytest.raises(ValueError, match="cup only supports 2D"):
            drawing.cup((0, 0, 0), (1, 1, 1))


class TestTranslateScreen:
    def test_direct_call_is_lasting_and_accumulates(self, drawing):
        drawing.translate_screen(3, 4)
        assert drawing._screen_offset == (3, 4)
        drawing.circle((0, 0))
        drawing.translate_screen(2, -1)
        assert drawing._screen_offset == (5, 3)
        drawing.circle((0, 0))
        assert tuple(drawing.ax.patches[0].center) == pytest.approx((3.0, 4.0))
        assert tuple(drawing.ax.patches[1].center) == pytest.approx((5.0, 3.0))

    def test_nested_context_accumulates_and_restores(self, drawing):
        drawing.translate_screen(1, 2)
        with drawing.translate_screen(3, 4):
            assert drawing._screen_offset == (4, 6)
            with drawing.translate_screen(5, -1):
                assert drawing._screen_offset == (9, 5)
            assert drawing._screen_offset == (4, 6)
        assert drawing._screen_offset == (1, 2)


class TestGrid:
    def test_grid_ignores_transforms_and_default_preset(self):
        d = Drawing(
            xscale=2,
            yscale=3,
            presets={None: {"color": "red", "arrowhead": True}},
        )
        d.translate(5, -2)
        d.translate_screen(1, 1)
        d.circle((0, 0), preset=())
        before_bounds = d.bounds()
        before_lines = len(d.ax.lines)

        with d.translate(10, 10):
            d.grid(subdivisions=(), ticklabels=False, margin=0.5)

        grid_lines = d.ax.lines[before_lines:]
        assert grid_lines
        # default preset arrowheads should not appear on grid lines
        assert all(len(line.get_xydata()) == 2 for line in grid_lines)
        xs = np.concatenate([line.get_xdata() for line in grid_lines])
        ys = np.concatenate([line.get_ydata() for line in grid_lines])
        assert xs.min() == pytest.approx(before_bounds[0] - 0.5)
        assert xs.max() == pytest.approx(before_bounds[1] + 0.5)
        assert ys.min() == pytest.approx(before_bounds[2] - 0.5)
        assert ys.max() == pytest.approx(before_bounds[3] + 0.5)

    def test_grid3d_respects_lasting_translate_and_ignores_default_preset(
        self,
    ):
        ref = Drawing()
        ref.circle((5, 0, 0))
        ref.grid3d(subdivisions=(), ticklabels=False)

        d = Drawing(presets={None: {"color": "red", "arrowhead": True}})
        d.translate(5, 0, 0)
        d.circle((0, 0, 0), preset=())
        d.grid3d(subdivisions=(), ticklabels=False)

        assert d._offset == (5, 0, 0)
        assert len(d.ax.lines) == len(ref.ax.lines)
        for line, ref_line in zip(d.ax.lines, ref.ax.lines):
            assert line.get_xydata() == pytest.approx(ref_line.get_xydata())

    def test_grid3d_inside_translate_context_preserves_offset(self):
        ref = Drawing()
        ref.circle((3, 2, 1))
        ref.grid3d(subdivisions=(), ticklabels=False)

        d = Drawing()
        with d.translate(3, 2, 1):
            d.circle((0, 0, 0))
            d.grid3d(subdivisions=(), ticklabels=False)
            assert d._offset == (3, 2, 1)
        assert d._offset == (0, 0, 0)
        for line, ref_line in zip(d.ax.lines, ref.ax.lines):
            assert line.get_xydata() == pytest.approx(ref_line.get_xydata())


class TestCoordinateChecks:
    @pytest.mark.parametrize(
        "coos", [[(0, 0, 0), (1, 0)], [(0, 0), (1, 0, 0)]]
    )
    @pytest.mark.parametrize("shorten", [None, 0.1])
    def test_mixed_2d_3d_raises(self, drawing, coos, shorten):
        with pytest.raises(ValueError, match="Can't mix 2D and 3D"):
            drawing.line(*coos, shorten=shorten)

    def test_unknown_zorder_aggregate_raises(self, drawing):
        with pytest.raises(ValueError, match="Unknown zorder_aggregate"):
            drawing.line((0, 0, 0), (1, 1, 1), zorder_aggregate="median")
        assert drawing.bounds() is None
        assert drawing._3d_xmin is None

    def test_failing_zorder_aggregate_leaves_bounds(self, drawing):
        def fail(zs):
            raise RuntimeError("boom")

        with pytest.raises(RuntimeError, match="boom"):
            drawing.line((0, 0, 0), (1, 1, 1), zorder_aggregate=fail)
        assert drawing._3d_xmin is None

    def test_callable_zorder_aggregate(self, drawing):
        drawing.line((2, 2, 2), (0, 0, 0), zorder_aggregate=next)
        (line,) = drawing.ax.lines
        expected = drawing._coo_to_zorder(2, 2, 2)
        assert line.get_zorder() == pytest.approx(expected)

    def test_rectangle_3d_raises(self, drawing):
        with pytest.raises(ValueError, match="rectangle only supports 2D"):
            drawing.rectangle((0, 0, 0), (1, 0, 0))


def test_savefig_forwards_kwargs(tmp_path, drawing):
    drawing.circle((0, 0))
    out = tmp_path / "out"
    drawing.savefig(out, format="png", transparent=True)
    assert out.read_bytes().startswith(b"\x89PNG")


def test_rectangle_same_points_is_square(drawing):
    drawing.rectangle((1, 2), (1, 2), radius=0.5)
    (patch,) = drawing.ax.patches
    vertices = patch.get_path().vertices[:4]
    assert sorted(map(tuple, np.round(vertices, 9))) == pytest.approx(
        [(0.5, 1.5), (0.5, 2.5), (1.5, 1.5), (1.5, 2.5)]
    )
