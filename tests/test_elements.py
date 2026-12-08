"""Smoke + style + position tests for every public ``Drawing`` method.

Output is matplotlib artists, so rather than comparing images we assert:

- the call runs and adds the expected artist(s) to ``d.ax``;
- explicit style kwargs reach the underlying matplotlib artist;
- for the simple primitives, the artist geometry equals the projected
  input coordinate (exact, not pixel-based);
- the ``preset`` system applies and is overridden by explicit kwargs.
"""

from copy import deepcopy

import numpy as np
import pytest
from matplotlib.colors import to_rgba
from matplotlib.patches import Patch

from robodraw import Drawing


def _n_artists(d):
    return len(d.ax.patches) + len(d.ax.lines) + len(d.ax.texts)


# (name, callable taking a Drawing) for everything that should add >=1 artist
ELEMENT_CALLS = {
    "circle": lambda d: d.circle((0, 0)),
    "dot": lambda d: d.dot((0, 0)),
    "wedge": lambda d: d.wedge((0, 0), 0, 90),
    "square": lambda d: d.square((0, 0)),
    "regular_polygon": lambda d: d.regular_polygon((0, 0), n=5),
    "star": lambda d: d.star((0, 0)),
    "cross": lambda d: d.cross((0, 0)),
    "marker": lambda d: d.marker((0, 0), marker="^"),
    "rectangle": lambda d: d.rectangle((0, 0), (2, 0)),
    "cube": lambda d: d.cube((0, 0, 0)),
    "tetrahedron": lambda d: d.tetrahedron((0, 0, 0)),
    "octahedron": lambda d: d.octahedron((0, 0, 0)),
    "dodecahedron": lambda d: d.dodecahedron((0, 0, 0)),
    "icosahedron": lambda d: d.icosahedron((0, 0, 0)),
    "line": lambda d: d.line((0, 0), (1, 1)),
    "curve": lambda d: d.curve([(0, 0), (1, 1), (2, 0)]),
    "zigzag": lambda d: d.zigzag((0, 0), (4, 0)),
    "arrowhead": lambda d: d.arrowhead((0, 0), (1, 0)),
    "line_offset": lambda d: d.line_offset((0, 0), (2, 0), 0.5),
    "bezier": lambda d: d.bezier([(0, 0), (0, 1), (1, 1), (1, 0)]),
    "shape": lambda d: d.shape([(0, 0), (1, 0), (1, 1)]),
    "patch": lambda d: d.patch([(0, 0), (1, 0), (1, 1), (0, 1)]),
    "patch_around": lambda d: d.patch_around(
        [(0, 0), (2, 0), (2, 2), (0, 2)], radius=0.3
    ),
    "patch_around_circles": lambda d: d.patch_around_circles(
        (0, 0), 1, (3, 0), 1
    ),
    "cup": lambda d: d.cup((0, 0), (2, 1)),
    "text": lambda d: d.text((0, 0), "hi"),
    "text_between": lambda d: d.text_between((0, 0), (2, 0), "hi"),
    "label_ax": lambda d: d.label_ax(0.5, 0.5, "hi"),
    "label_fig": lambda d: d.label_fig(0.5, 0.5, "hi"),
    "grid": lambda d: d.grid(),
}


@pytest.mark.parametrize("name", sorted(ELEMENT_CALLS))
def test_element_smoke_adds_artist(name, drawing):
    before = _n_artists(drawing)
    ELEMENT_CALLS[name](drawing)
    assert _n_artists(drawing) > before


@pytest.mark.parametrize("name", sorted(ELEMENT_CALLS))
def test_element_not_clipped_by_default(name, drawing):
    # elements at the drawing edge should not lose half their linewidth
    ELEMENT_CALLS[name](drawing)
    artists = [*drawing.ax.patches, *drawing.ax.lines, *drawing.ax.texts]
    assert all(not a.get_clip_on() for a in artists)


def test_element_clip_on_kwarg_respected(drawing):
    drawing.line((0, 0), (1, 1), clip_on=True)
    (line,) = drawing.ax.lines
    assert line.get_clip_on()


def test_grid3d_smoke():
    d = Drawing()
    d.cube((0, 0, 0))  # establish 3D bounds so no warning
    before = _n_artists(d)
    d.grid3d()
    assert _n_artists(d) > before


# --------------------------------------------------------------------------- #
# exact geometry + style propagation for the simple primitives
# --------------------------------------------------------------------------- #


def test_circle_position_and_style(drawing):
    drawing.circle(
        (1.0, 2.0),
        facecolor="red",
        edgecolor="blue",
        linewidth=3,
        radius=0.5,
    )
    c = drawing.ax.patches[-1]
    assert tuple(c.center) == pytest.approx((1.0, 2.0))
    assert c.radius == pytest.approx(0.5)
    assert to_rgba(c.get_facecolor()) == to_rgba("red")
    assert to_rgba(c.get_edgecolor()) == to_rgba("blue")
    assert c.get_linewidth() == pytest.approx(3)


def test_circle_color_kwarg_maps_to_facecolor(drawing):
    drawing.circle((0, 0), color="green")
    assert to_rgba(drawing.ax.patches[-1].get_facecolor()) == to_rgba("green")


def test_circle_3d_position_matches_projection(drawing):
    coo = (1.0, 2.0, 3.0)
    expected = drawing._3d_project(*coo)
    drawing.circle(coo)
    assert tuple(drawing.ax.patches[-1].center) == pytest.approx(expected)


def test_line_endpoints_and_style(drawing):
    drawing.line((0.0, 0.0), (2.0, 3.0), color="green", linewidth=4)
    ln = drawing.ax.lines[-1]
    assert list(ln.get_xdata()) == pytest.approx([0.0, 2.0])
    assert list(ln.get_ydata()) == pytest.approx([0.0, 3.0])
    assert to_rgba(ln.get_color()) == to_rgba("green")
    assert ln.get_linewidth() == pytest.approx(4)


@pytest.mark.parametrize(
    "method", ["line", "curve", "bezier", "zigzag", "text_between"]
)
def test_shorten_zero_length_3d_elements(method):
    d = Drawing()
    coo = (1.0, 2.0, 3.0)
    shorten = 0.2
    expected = d._3d_project(*coo)
    if method == "curve":
        d.curve([coo, coo], shorten=shorten)
    elif method == "bezier":
        d.bezier([coo] * 4, shorten=shorten)
    elif method == "text_between":
        d.text_between(coo, coo, "point", shorten=shorten)
        assert d.ax.texts[0].get_position() == pytest.approx(expected)
        return
    else:
        getattr(d, method)(coo, coo, shorten=shorten)

    artists = [*d.ax.lines, *d.ax.patches]
    assert artists
    for artist in artists:
        vertices = artist.get_path().vertices
        np.testing.assert_allclose(
            vertices, np.tile(expected, (len(vertices), 1))
        )


@pytest.mark.parametrize(
    "arrowhead",
    [True, {"center": 0.8, "relative": False, "reverse": "both"}],
)
def test_line_offset_zero_midlength_arrowhead(arrowhead):
    d = Drawing()
    d.line_offset(
        (0, 0), (2, 0), 0.2, midlength=0, arrowhead=arrowhead, text="bend"
    )
    reference = Drawing()
    options = {} if arrowhead is True else dict(arrowhead)
    options["center"] = 0.5
    reference.arrowhead((0, 0.4), (2, 0.4), **options)

    assert len(d.ax.lines) == len(reference.ax.lines)
    for actual, expected in zip(d.ax.lines, reference.ax.lines):
        np.testing.assert_allclose(actual.get_xydata(), expected.get_xydata())
    (curve,) = d.ax.patches
    assert np.isfinite(curve.get_path().vertices).all()
    assert d.ax.texts[0].get_position() == pytest.approx((1, 0.4))


@pytest.mark.parametrize("extend", [0.0, 0.5])
@pytest.mark.parametrize(
    "source", ["keyword", "preset", "default", "override"]
)
@pytest.mark.parametrize(
    "style,linestyle",
    [
        ({}, "-"),
        (
            {
                "color": "red",
                "linewidth": 4,
                "linestyle": "--",
                "alpha": 0.4,
                "zorder": 7,
            },
            "--",
        ),
        (
            {
                "edgecolor": "blue",
                "facecolor": "yellow",
                "hatch": "//",
                "linewidth": 3,
                "linestyle": "-.",
                "alpha": 0.6,
                "zorder_delta": 0.5,
            },
            "-.",
        ),
    ],
)
def test_cup_extensions_match_arc_style(extend, source, style, linestyle):
    d = Drawing(drawcolor="purple")
    if source == "keyword":
        kwargs = dict(style)
    elif source == "default":
        d.presets[None] = dict(style)
        kwargs = {}
    else:
        d.presets["cup"] = dict(style)
        kwargs = {"preset": "cup"}
        if source == "override":
            kwargs.update(linewidth=5, alpha=0.8)
    original = deepcopy(d.presets)

    d.cup((0, 0), (2, 0), extend=extend, **kwargs)

    (arc,) = d.ax.patches
    assert len(d.ax.lines) == (2 if extend else 0)
    for line, x in zip(d.ax.lines, (0, 2)):
        np.testing.assert_allclose(line.get_xydata(), [(x, 0), (x, extend)])
        assert (
            to_rgba(line.get_color(), line.get_alpha()) == arc.get_edgecolor()
        )
        assert line.get_linewidth() == arc.get_linewidth()
        assert line.get_linestyle() == linestyle
        assert line.get_alpha() == arc.get_alpha()
        assert line.get_zorder() == arc.get_zorder()
    assert d.presets == original


@pytest.mark.parametrize("method", ["line", "line_offset"])
@pytest.mark.parametrize("source", ["keyword", "preset", "override"])
@pytest.mark.parametrize(
    "arrowhead,tip_x",
    [
        (None, None),
        (False, None),
        (True, 1.0),
        ({}, 1.0),
        ({"center": 0.75}, 1.5),
    ],
)
def test_line_arrowhead_options(method, source, arrowhead, tip_x):
    preset_options = {"arrowhead": True if source == "override" else arrowhead}
    d = Drawing(presets={"arrow": preset_options})
    kwargs = {}
    if source != "keyword":
        kwargs["preset"] = "arrow"
    if source != "preset":
        kwargs["arrowhead"] = arrowhead
    if method == "line_offset":
        kwargs["offset"] = 0.2

    getattr(d, method)((0, 0), (2, 0), **kwargs)

    assert len(d.ax.lines) == (tip_x is not None) + (method == "line")
    assert len(d.ax.patches) == (method == "line_offset")
    if tip_x is not None:
        expected_tip = (tip_x, 0.0)
        if method == "line_offset":
            # kept within the straight section, from 0.625 to 1.375
            expected_tip = (min(max(tip_x, 0.625), 1.375), 0.4)
        assert d.ax.lines[0].get_xydata()[1] == pytest.approx(expected_tip)


@pytest.mark.parametrize("projection", ["orthographic", "isometric"])
@pytest.mark.parametrize("shorten", [0.2, (0.1, 0.3), (0.0, 0.3)])
@pytest.mark.parametrize(
    "coos",
    [
        [(0, 0, 0), (0, 0, 2)],
        [(0, 0, 0), (0, 0, 1), (1, 1, 2), (2, 1, 2)],
    ],
)
def test_curve_shortens_before_projection(projection, shorten, coos):
    d = Drawing(projection=projection, xscale=1.3, yscale=0.7, zscale=1.8)
    original = np.array(coos, dtype=float)
    expected = original.copy()
    start, end = (shorten, shorten) if np.isscalar(shorten) else shorten
    first = original[1] - original[0]
    last = original[-2] - original[-1]
    expected[0] += start * first / np.linalg.norm(first)
    expected[-1] += end * last / np.linalg.norm(last)

    d.curve(coos, shorten=shorten)

    (curve,) = d.ax.patches
    vertices = curve.get_path().vertices
    assert vertices[0] == pytest.approx(d._3d_project(*expected[0]))
    assert vertices[-1] == pytest.approx(d._3d_project(*expected[-1]))
    assert curve.get_zorder() == pytest.approx(
        np.mean([d._coo_to_zorder(*coo) for coo in expected])
    )
    np.testing.assert_array_equal(coos, original)


@pytest.mark.parametrize("container", [list, tuple, np.asarray])
@pytest.mark.parametrize("project", [True, False])
def test_curve_shortening_2d_preserves_input(container, project):
    coos = container([(0, 0), (1, 0), (1, 1)])
    original = np.array(coos, copy=True)
    d = Drawing()

    d.curve(coos, shorten=(0.2, 0.3), project=project)

    (curve,) = d.ax.patches
    assert curve.get_path().vertices[0] == pytest.approx((0.2, 0))
    assert curve.get_path().vertices[-1] == pytest.approx((1, 0.7))
    np.testing.assert_array_equal(coos, original)


@pytest.mark.parametrize("projection", ["orthographic", "isometric"])
@pytest.mark.parametrize("shorten_screen", [0.2, (0.1, 0.3)])
@pytest.mark.parametrize(
    "method,coos",
    [
        ("line", [(0, 0, 0), (1, 0.5, 1)]),
        ("zigzag", [(0, 0, 0), (1, 0.5, 1)]),
        ("text_between", [(0, 0, 0), (1, 0.5, 1)]),
        ("curve", [(0, 0, 0), (0, 0, 1), (1, 1, 1)]),
        ("bezier", [(0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1)]),
    ],
)
def test_shorten_screen_measured_after_projection(
    projection, shorten_screen, method, coos
):
    d = Drawing(projection=projection, xscale=1.3, yscale=0.7)
    start, end = (
        (shorten_screen, shorten_screen)
        if np.isscalar(shorten_screen)
        else shorten_screen
    )
    screen = np.array([d.project(coo) for coo in coos])
    first = screen[1] - screen[0]
    last = screen[-2] - screen[-1]
    expected_start = screen[0] + start * first / np.linalg.norm(first)
    expected_end = screen[-1] + end * last / np.linalg.norm(last)

    if method in ("line", "zigzag", "text_between"):
        args = (*coos, "a") if method == "text_between" else coos
        getattr(d, method)(*args, shorten_screen=shorten_screen)
    else:
        getattr(d, method)(coos, shorten_screen=shorten_screen)

    if method == "text_between":
        midpoint = (expected_start + expected_end) / 2
        assert d.ax.texts[0].get_position() == pytest.approx(midpoint)
        return
    if method == "line":
        xy = d.ax.lines[0].get_xydata()
    else:
        xy = d.ax.patches[0].get_path().vertices
    assert xy[0] == pytest.approx(expected_start)
    assert xy[-1] == pytest.approx(expected_end)


@pytest.mark.parametrize("smoothing", [0.0, 0.5, 1.0])
@pytest.mark.parametrize("midlength", [0.0, 0.5, 1.0])
def test_line_offset_middle_section_is_straight(smoothing, midlength):
    d = Drawing()
    d.line_offset(
        (0, 0),
        (2, 0),
        0.4,
        relative=False,
        midlength=midlength,
        smoothing=smoothing,
    )
    xy = d.ax.patches[0].get_path().vertices
    assert len(xy) == 10
    assert xy[0] == pytest.approx((0, 0))
    assert xy[-1] == pytest.approx((2, 0))
    # each bend straddles its midlength point, within the limits
    h = smoothing * (1 - midlength) ** 2
    xm = min(max(1 - midlength + h, smoothing * 0.4), 1)
    xc = min(max(1 - midlength - h, 0), xm)
    assert xy[3] == pytest.approx((xm, 0.4))
    assert xy[6] == pytest.approx((2 - xm, 0.4))
    # the middle section is straight, at the offset
    assert xy[3:7, 1] == pytest.approx(0.4)
    # each rise leaves its end heading for its control point
    assert xy[1] == pytest.approx(2 / 3 * np.array((xc, 0.4)))
    assert xy[-2] == pytest.approx((2 - 2 / 3 * xc, 2 / 3 * 0.4))


@pytest.mark.parametrize("smoothing", [0.0, 0.5])
@pytest.mark.parametrize("projection", ["orthographic", "isometric"])
@pytest.mark.parametrize("arrowhead", [False, True])
@pytest.mark.parametrize(
    "kwargs",
    [
        {"shorten": (0.1, 0.2)},
        {"shorten_screen": (0.1, 0.2)},
        {"shorten": 0.1, "shorten_screen": 0.05},
    ],
)
def test_line_offset_shortens_towards_anchors(
    projection, arrowhead, kwargs, smoothing
):
    a, b = np.array([0.0, 0.0, 0.0]), np.array([1.0, 0.5, 1.0])
    ref = Drawing(projection=projection, xscale=1.3, yscale=0.7)
    ref.line_offset(a, b, 0.2, smoothing=smoothing)
    ref_xy = ref.ax.patches[0].get_path().vertices
    # bezier vertices are [end, towards corner, control, middle start, ...]
    pa, pb = ref_xy[0], ref_xy[-1]
    da = (ref_xy[1] - pa) / np.linalg.norm(ref_xy[1] - pa)
    db = (ref_xy[-2] - pb) / np.linalg.norm(ref_xy[-2] - pb)

    d = Drawing(projection=projection, xscale=1.3, yscale=0.7)
    d.line_offset(
        a, b, 0.2, arrowhead=arrowhead, smoothing=smoothing, **kwargs
    )
    xy = d.ax.patches[0].get_path().vertices

    start, end = 0.0, 0.0
    if "shorten" in kwargs:
        s0, s1 = np.broadcast_to(kwargs["shorten"], 2)
        unit = (b - a) / np.linalg.norm(b - a)
        start += np.linalg.norm(d.project(a + s0 * unit) - pa)
        end += np.linalg.norm(d.project(b - s1 * unit) - pb)
    if "shorten_screen" in kwargs:
        s0, s1 = np.broadcast_to(kwargs["shorten_screen"], 2)
        start += s0
        end += s1
    assert xy[0] == pytest.approx(pa + start * da)
    assert xy[-1] == pytest.approx(pb + end * db)
    # the offset section keeps its shape
    assert xy[2:-2] == pytest.approx(ref_xy[2:-2])
    assert len(d.ax.lines) == int(arrowhead)


@pytest.mark.parametrize("center,tip_x", [(0.25, 0.625), (0.5, 1.0)])
def test_line_offset_arrowhead_and_labels_on_straight_section(center, tip_x):
    d = Drawing()
    d.line_offset(
        (0, 0),
        (2, 0),
        0.5,
        arrowhead={"center": center},
        text_left="L",
        text_right="R",
    )
    # the bends leave a straight section from 0.625 to 1.375
    assert d.ax.lines[0].get_xydata()[1] == pytest.approx((tip_x, 1))
    left, right = (t.get_position() for t in d.ax.texts)
    assert left == pytest.approx((0.625, 1))
    assert right == pytest.approx((1.375, 1))


@pytest.mark.parametrize("midlength", [0.0, 0.5, 1.0])
@pytest.mark.parametrize("key", ["shorten", "shorten_screen"])
def test_line_offset_zero_offset_shortens_along_chord(midlength, key):
    d = Drawing()
    d.line_offset((0, 0), (2, 0), 0, midlength=midlength, **{key: 0.1})
    xy = d.ax.patches[0].get_path().vertices
    assert xy[0] == pytest.approx((0.1, 0))
    assert xy[-1] == pytest.approx((1.9, 0))
    assert xy[:, 1] == pytest.approx(0)
    assert (np.diff(xy[:, 0]) >= 0).all()


def test_line_offset_zero_offset_labels_within_trimmed_ends():
    d = Drawing()
    d.line_offset(
        (0, 0),
        (2, 0),
        0,
        midlength=1,
        shorten_screen=0.1,
        arrowhead={"center": 0},
        text_left="L",
        text_right="R",
    )
    assert d.ax.lines[0].get_xydata()[1] == pytest.approx((0.1, 0))
    left, right = (t.get_position() for t in d.ax.texts)
    assert left == pytest.approx((0.1, 0))
    assert right == pytest.approx((1.9, 0))


@pytest.mark.parametrize("amount", [-0.1, (-0.1, 0.2)])
def test_line_offset_negative_shorten_extends(amount):
    # in unscaled 2D both forms measure the same distance
    d1, d2 = Drawing(), Drawing()
    d1.line_offset((0, 0), (2, 0), 0.5, shorten=amount)
    d2.line_offset((0, 0), (2, 0), 0.5, shorten_screen=amount)
    xy1 = d1.ax.patches[0].get_path().vertices
    xy2 = d2.ax.patches[0].get_path().vertices
    assert xy1 == pytest.approx(xy2)
    assert xy1[0, 0] < 0


def test_line_shorten_then_shorten_screen():
    a, b = np.array([0.0, 0.0, 0.0]), np.array([1.0, 0.5, 1.0])
    d = Drawing()
    d.line(a, b, shorten=(0.1, 0.0), shorten_screen=(0.2, 0.0))
    unit = (b - a) / np.linalg.norm(b - a)
    pa, pb = np.array(d.project(a + 0.1 * unit)), np.array(d.project(b))
    expected = pa + 0.2 * (pb - pa) / np.linalg.norm(pb - pa)
    assert d.ax.lines[0].get_xydata()[0] == pytest.approx(expected)
    assert d.ax.lines[0].get_xydata()[-1] == pytest.approx(pb)


def test_text_content_and_position(drawing):
    drawing.text((1.0, 2.0), "hello", color="purple", fontsize=20)
    t = drawing.ax.texts[-1]
    assert t.get_text() == "hello"
    assert tuple(t.get_position()) == pytest.approx((1.0, 2.0))
    assert t.get_fontsize() == pytest.approx(20)
    assert to_rgba(t.get_color()) == to_rgba("purple")


# --------------------------------------------------------------------------- #
# preset system
# --------------------------------------------------------------------------- #


def test_preset_applied_and_overridden_by_kwarg():
    d = Drawing(presets={"node": {"facecolor": "red", "linewidth": 2}})

    d.circle((0, 0), preset="node")
    c1 = d.ax.patches[-1]
    assert to_rgba(c1.get_facecolor()) == to_rgba("red")
    assert c1.get_linewidth() == pytest.approx(2)

    # explicit kwarg must win over the preset
    d.circle((0, 0), preset="node", linewidth=7)
    assert d.ax.patches[-1].get_linewidth() == pytest.approx(7)


def test_unknown_preset_warns(drawing):
    with pytest.warns(UserWarning, match="no preset 'ghost'"):
        drawing.circle((0, 0), preset="ghost")


@pytest.mark.parametrize("preset", ["compound", ("base", "compound"), None])
@pytest.mark.parametrize(
    "method,args,options",
    [
        (
            "line",
            ((0, 0, 0), (2, 1, 1)),
            {
                "arrowhead": {"center": 1.0, "color": "blue"},
                "text": {"text": "bond", "preset": "label"},
                "text_left": "a",
                "text_right": "b",
                "shorten": 0.1,
                "stretch": 0.8,
            },
        ),
        (
            "line_offset",
            ((0, 0, 0), (2, 1, 1), 0.2),
            {"arrowhead": {"center": 0.8}, "text": "bond"},
        ),
        (
            "line_offset",
            ((0, 0, 0), (2, 1, 1), 0.2),
            {"text_left": "a", "text_right": "b"},
        ),
        (
            "zigzag",
            ((0, 0, 0), (2, 1, 1)),
            {"width": 0.1, "extend": 0.2, "shorten": 0.1},
        ),
        (
            "arrowhead",
            ((0, 0, 0), (2, 1, 1)),
            {"reverse": "both", "center": 0.8, "width": 0.1},
        ),
        ("dot", ((0, 0, 0),), {"radius": 0.2}),
        ("star", ((0, 0, 0),), {"radius": 0.4, "npoint": 5}),
        ("cross", ((0, 0, 0),), {"radius": 0.4}),
        ("marker", ((0, 0, 0),), {"marker": "o", "radius": 0.4}),
        ("marker", ((0, 0, 0),), {"marker": "^", "radius": 0.4}),
        ("square", ((0, 0, 0),), {"radius": 0.4}),
        ("rectangle", ((0, 0), (2, 1)), {"radius": 0.4}),
        (
            "patch_around",
            ([(0, 0, 0), (2, 1, 1), (1, 2, 0)],),
            {"radius": 0.2, "resolution": 8},
        ),
        ("patch_around_circles", ((0, 0, 0), 0.2, (2, 1, 1), 0.4), {}),
        *[
            (method, ((0, 0, 0),), {"radius": 0.4})
            for method in (
                "cube",
                "tetrahedron",
                "octahedron",
                "dodecahedron",
                "icosahedron",
            )
        ],
    ],
)
def test_compound_preset_matches_explicit_options(
    preset, method, args, options
):
    color_key = "facecolor" if method.startswith("patch_around") else "color"
    style = dict(options, linewidth=2, zorder_delta=0.3)
    style[color_key] = "red"
    label = {"color": "orange", "fontsize": 15}
    presets = {
        "base": {color_key: "purple"},
        "compound": style,
        "label": label,
        None: {},
    }
    if preset is None:
        presets[None] = style
    original = deepcopy(presets)
    d = Drawing(presets=presets)
    expected = Drawing(presets={"label": label})

    override = {color_key: "green"}
    getattr(expected, method)(*args, **(style | override))
    getattr(d, method)(*args, preset=preset, **override)

    assert d.presets == original
    for actuals, references in (
        (d.ax.lines, expected.ax.lines),
        (d.ax.patches, expected.ax.patches),
    ):
        assert len(actuals) == len(references)
        for actual, reference in zip(actuals, references):
            actual_path = actual.get_path()
            reference_path = reference.get_path()
            if isinstance(actual, Patch):
                actual_path = actual.get_patch_transform().transform_path(
                    actual_path
                )
                reference_path = (
                    reference.get_patch_transform().transform_path(
                        reference_path
                    )
                )
            np.testing.assert_allclose(
                actual_path.vertices, reference_path.vertices
            )
            np.testing.assert_array_equal(
                actual_path.codes, reference_path.codes
            )
            assert actual.get_zorder() == pytest.approx(reference.get_zorder())
            assert actual.get_linewidth() == reference.get_linewidth()
            if actual in d.ax.lines:
                assert to_rgba(actual.get_color()) == to_rgba(
                    reference.get_color()
                )
            else:
                assert actual.get_facecolor() == reference.get_facecolor()
                assert actual.get_edgecolor() == reference.get_edgecolor()

    assert len(d.ax.texts) == len(expected.ax.texts)
    for actual, reference in zip(d.ax.texts, expected.ax.texts):
        assert actual.get_text() == reference.get_text()
        assert actual.get_position() == pytest.approx(reference.get_position())
        assert actual.get_zorder() == reference.get_zorder()
        assert actual.get_color() == reference.get_color()
        assert actual.get_fontsize() == reference.get_fontsize()


# --------------------------------------------------------------------------- #
# automatic limit tracking
# --------------------------------------------------------------------------- #


def test_adjust_lims_brackets_drawn_point():
    d = Drawing()
    assert d._xmin is None  # nothing drawn yet
    d.circle((1.0, 2.0), radius=0.25)
    assert d._xmin is not None
    assert d._xmin <= 1.0 <= d._xmax
    assert d._ymin <= 2.0 <= d._ymax
