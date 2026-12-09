"""Unit tests for the pure helper functions in ``robodraw.schematic``.

These have no matplotlib state and are the cheapest things to assert on
exactly, so they get the most thorough coverage.
"""

import math
import warnings

import numpy as np
import pytest
from matplotlib.colors import to_hex, to_rgba

import robodraw
from robodraw.schematic import (
    _hash_repr,
    _linear_rgb_to_oklab,
    _max_srgb_chroma,
    _oklch_to_linear_rgb,
    _srgb_cusp,
    _srgb_decode,
    _srgb_encode,
    auto_colors,
    average_color,
    color_auto,
    color_average,
    color_darken,
    color_get,
    color_hash,
    color_jitter,
    color_mix,
    color_modify,
    color_okhsl,
    color_okhsv,
    color_oklch,
    darken_color,
    distance,
    gen_points_around,
    get_color,
    get_control_points,
    hash_to_color,
    jitter_color,
    mean,
    parse_style_preset,
    set_coloring_seed,
    shorten_line,
    shorten_path,
)

# --------------------------------------------------------------------------- #
# colors
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("l", "expected"),
    [
        (0.0, (0.0, 0.0, 0.0, 1.0)),
        (0.5, (0.38857286, 0.38857286, 0.38857286, 1.0)),
        (1.0, (1.0, 1.0, 1.0, 1.0)),
    ],
)
def test_color_oklch_achromatic(l, expected):
    assert color_oklch(l, 0.0, 0.0) == pytest.approx(expected, abs=1e-7)


def test_color_oklch_hue_wraps_at_one():
    assert color_oklch(0.7, 0.2, 0.0) == color_oklch(0.7, 0.2, 1.0)


def test_color_oklch_known_in_gamut_conversion():
    assert color_oklch(0.7, 0.25, 0.5) == pytest.approx(
        (0.29264201, 0.70096181, 0.63016792, 1.0),
        abs=1e-7,
    )


def test_color_oklch_out_of_gamut_clip():
    # native oklch(0.69012 0.25077 199.893)
    args = (0.69012, 0.25077 / 0.4, 199.893 / 360.0)
    with pytest.warns(UserWarning, match="outside the sRGB gamut"):
        color = color_oklch(*args)
    assert color == pytest.approx((0.0, 0.76208, 0.84480, 1.0), abs=1e-5)


def test_color_oklch_out_of_gamut_reduce():
    # native oklch(0.69012 0.25077 199.893)
    args = (0.69012, 0.25077 / 0.4, 199.893 / 360.0)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        color = color_oklch(*args, gamut="reduce")
    assert color == pytest.approx((0.0, 0.69283, 0.72069, 1.0), abs=1e-5)


def test_color_oklch_gamut_raise_accepts_in_gamut_color():
    expected = color_oklch(0.7, 0.25, 0.5)
    assert color_oklch(0.7, 0.25, 0.5, gamut="raise") == expected


def test_color_oklch_gamut_raise_rejects_out_of_gamut_color():
    # native oklch(0.69012 0.25077 199.893)
    args = (0.69012, 0.25077 / 0.4, 199.893 / 360.0)
    with pytest.raises(ValueError, match="outside the sRGB gamut"):
        color_oklch(*args, gamut="raise")


class TestColorOkhsl:
    @pytest.mark.parametrize("h", [0.0, 0.31, 0.73])
    @pytest.mark.parametrize("l", [0.0, 0.3, 0.5, 0.9, 1.0])
    def test_zero_saturation_is_gray(self, h, l):
        color = color_okhsl(h, 0.0, l)
        assert color == pytest.approx(color_oklch(l, 0.0, h))
        assert color[0] == pytest.approx(color[1]) == pytest.approx(color[2])

    @pytest.mark.parametrize("l", [0.0, 0.5, 1.0])
    def test_hue_wraps_at_one(self, l):
        assert color_okhsl(0.0, 0.8, l) == color_okhsl(1.0, 0.8, l)

    @pytest.mark.parametrize("s", [0.0, 0.5, 1.0])
    @pytest.mark.parametrize("h", [0.08, 0.31, 0.40, 0.73])
    def test_extreme_lightness_is_black_or_white(self, h, s):
        assert color_okhsl(h, s, 0.0) == pytest.approx(
            (0.0, 0.0, 0.0, 1.0), abs=1e-6
        )
        assert color_okhsl(h, s, 1.0) == pytest.approx(
            (1.0, 1.0, 1.0, 1.0), abs=1e-6
        )

    @pytest.mark.parametrize("h", [i / 16 for i in range(16)])
    @pytest.mark.parametrize("l", [0.1, 0.3, 0.5, 0.7, 0.9])
    def test_full_saturation_is_in_gamut_and_on_boundary(self, h, l):
        color = color_okhsl(h, 1.0, l)
        assert all(0.0 <= channel <= 1.0 for channel in color)
        # at least one linear channel must be at a gamut limit
        assert min(
            min(abs(channel), abs(1.0 - channel))
            for channel in _oklch_to_linear_rgb(l, _max_srgb_chroma(l, h), h)
        ) == pytest.approx(0.0, abs=1e-8)

    @pytest.mark.parametrize("h", [0.08, 0.31, 0.73])
    @pytest.mark.parametrize("l", [0.2, 0.5, 0.8])
    def test_saturation_scales_chroma(self, h, l):
        c_max = _max_srgb_chroma(l, h)
        for s in (0.25, 0.5, 1.0):
            assert color_okhsl(h, s, l) == pytest.approx(
                color_oklch(l, s * c_max / 0.4, h, gamut="raise")
            )

    def test_never_warns_or_clips(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            for h_step in range(11):
                for s_step in range(11):
                    for l_step in range(11):
                        color_okhsl(h_step / 10, s_step / 10, l_step / 10)

    @pytest.mark.parametrize(
        ("args", "match"),
        [
            ((-0.1, 0.0, 0.0), "h"),
            ((1.1, 0.0, 0.0), "h"),
            ((0.0, -0.1, 0.0), "s"),
            ((0.0, 1.1, 0.0), "s"),
            ((0.0, 0.0, -0.1), "l"),
            ((0.0, 0.0, 1.1), "l"),
        ],
    )
    def test_rejects_out_of_range_input(self, args, match):
        with pytest.raises(ValueError, match=match):
            color_okhsl(*args)


class TestColorOkhsv:
    @pytest.mark.parametrize("h", [i / 8 for i in range(8)])
    def test_cusp_matches_brute_force_scan(self, h):
        lightness_min, lightness_max = 0.0, 1.0
        for _ in range(60):
            probe_offset = (lightness_max - lightness_min) / 3
            lower_probe = lightness_min + probe_offset
            upper_probe = lightness_max - probe_offset
            if _max_srgb_chroma(lower_probe, h) < _max_srgb_chroma(
                upper_probe, h
            ):
                lightness_min = lower_probe
            else:
                lightness_max = upper_probe
        lightness = (lightness_min + lightness_max) / 2
        assert _srgb_cusp(h) == pytest.approx(
            (lightness, _max_srgb_chroma(lightness, h)), abs=1e-6
        )

    @pytest.mark.parametrize("h", [0.08, 0.31, 0.73])
    @pytest.mark.parametrize("s", [0.0, 0.5, 1.0])
    def test_zero_value_is_black(self, h, s):
        assert color_okhsv(h, s, 0.0) == pytest.approx((0.0, 0.0, 0.0, 1.0))

    @pytest.mark.parametrize("h", [0.08, 0.31, 0.73])
    @pytest.mark.parametrize("v", [0.0, 0.4, 1.0])
    def test_zero_saturation_is_gray(self, h, v):
        assert color_okhsv(h, 0.0, v) == pytest.approx(color_oklch(v, 0.0, h))

    @pytest.mark.parametrize("h", [i / 8 for i in range(8)])
    def test_full_saturation_and_value_is_the_cusp(self, h):
        cusp_lightness, cusp_chroma = _srgb_cusp(h)
        assert color_okhsv(h, 1.0, 1.0)[:3] == pytest.approx(
            _srgb_encode(_oklch_to_linear_rgb(cusp_lightness, cusp_chroma, h)),
            abs=1e-6,
        )

    @pytest.mark.parametrize("h", [0.08, 0.31, 0.73])
    def test_full_value_zero_saturation_is_white(self, h):
        assert color_okhsv(h, 0.0, 1.0) == pytest.approx((1.0, 1.0, 1.0, 1.0))

    @pytest.mark.parametrize("h", [i / 16 for i in range(16)])
    @pytest.mark.parametrize("s", [0.25, 0.5, 0.75, 1.0])
    @pytest.mark.parametrize("v", [0.25, 0.5, 0.75, 1.0])
    def test_always_in_gamut(self, h, s, v):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            color = color_okhsv(h, s, v)
        assert all(0.0 <= channel <= 1.0 for channel in color)

    @pytest.mark.parametrize("h", [0.08, 0.31, 0.73])
    @pytest.mark.parametrize("v", [0.4, 0.7, 1.0])
    def test_full_saturation_edge_is_exact(self, h, v):
        # the black-to-cusp boundary is linear and needs no clipping
        cusp_lightness, cusp_chroma = _srgb_cusp(h)
        assert color_okhsv(h, 1.0, v)[:3] == pytest.approx(
            _srgb_encode(
                _oklch_to_linear_rgb(
                    v * cusp_lightness,
                    v * cusp_chroma,
                    h,
                )
            ),
            abs=1e-6,
        )

    def test_hue_wraps_at_one(self):
        assert color_okhsv(0.0, 0.8, 0.8) == color_okhsv(1.0, 0.8, 0.8)

    @pytest.mark.parametrize(
        ("args", "match"),
        [
            ((-0.1, 0.0, 0.0), "h"),
            ((1.1, 0.0, 0.0), "h"),
            ((0.0, -0.1, 0.0), "s"),
            ((0.0, 1.1, 0.0), "s"),
            ((0.0, 0.0, -0.1), "v"),
            ((0.0, 0.0, 1.1), "v"),
        ],
    )
    def test_rejects_out_of_range_input(self, args, match):
        with pytest.raises(ValueError, match=match):
            color_okhsv(*args)


@pytest.mark.parametrize(
    ("args", "match"),
    [
        ((-0.1, 0.0, 0.0), "l"),
        ((1.1, 0.0, 0.0), "l"),
        ((0.0, -0.1, 0.0), "c"),
        ((0.0, 1.1, 0.0), "c"),
        ((0.0, 0.0, -0.1), "h"),
        ((0.0, 0.0, 1.1), "h"),
    ],
)
def test_color_oklch_rejects_out_of_range_input(args, match):
    with pytest.raises(ValueError, match=match):
        color_oklch(*args)


def test_color_oklch_rejects_invalid_gamut():
    with pytest.raises(ValueError, match="gamut"):
        color_oklch(0.5, 0.5, 0.5, gamut="compress")


def test_color_oklch_returns_matplotlib_color():
    color = color_oklch(0.6, 0.1, 0.3)
    assert len(color) == 4
    assert all(type(channel) is float for channel in color)
    assert to_rgba(color) == color


@pytest.mark.parametrize(
    "fn",
    [
        lambda alpha: color_oklch(0.6, 0.1, 0.3, alpha=alpha),
        lambda alpha: color_okhsl(0.3, 0.5, 0.6, alpha=alpha),
        lambda alpha: color_okhsv(0.3, 0.5, 0.6, alpha=alpha),
    ],
)
def test_color_pickers_set_alpha(fn):
    assert fn(1.0)[3] == 1.0
    assert fn(None) == fn(1.0)
    assert fn(0.25) == (*fn(1.0)[:3], 0.25)
    with pytest.raises(ValueError, match="alpha must be"):
        fn(1.5)


class TestColorHash:
    def test_deterministic_rgb_and_alpha(self):
        a = color_hash("hello")
        assert color_hash("hello") == a
        assert isinstance(a, tuple) and len(a) == 4
        assert all(0.0 <= c <= 1.0 for c in a)
        assert a[3] == 1.0
        assert color_hash("hello") != color_hash("world")

        rgba = color_hash("hello", alpha=0.5)
        assert rgba == (*a[:3], 0.5)

    def test_responds_to_seed(self):
        set_coloring_seed(1)
        c1 = color_hash("same-string")
        set_coloring_seed(2)
        c2 = color_hash("same-string")
        set_coloring_seed(8)  # restore module default
        assert c1 != c2
        assert color_hash("same-string", seed=1) == c1
        assert color_hash("same-string", seed=2) == c2

    @pytest.mark.parametrize("space", ["okhsl", "okhsv", "oklch", "hsv"])
    def test_spaces_and_pinned_scalars(self, space):
        c = color_hash("tag", h=0.3, s=0.7, l=0.65, space=space)
        assert len(c) == 4
        assert all(0.0 <= ch <= 1.0 for ch in c)
        if space == "okhsl":
            assert c == pytest.approx(color_okhsl(0.3, 0.7, 0.65))
        elif space == "okhsv":
            assert c == pytest.approx(color_okhsv(0.3, 0.7, 0.65))
        elif space == "oklch":
            assert c == pytest.approx(
                color_oklch(0.65, 0.7, 0.3, gamut="reduce")
            )

    def test_legacy_min_max_overrides(self):
        assert color_hash("x", h=(0.3, 0.7), s=(0.5, 0.6), l=(0.7, 0.8)) == (
            color_hash(
                "x",
                hmin=0.3,
                hmax=0.7,
                smin=0.5,
                smax=0.6,
                vmin=0.7,
                vmax=0.8,
            )
        )

    def test_accepts_non_string_values_deterministically(self):
        assert color_hash(1) == color_hash("1")
        assert color_hash((0, 1)) == color_hash("(0, 1)")
        assert color_hash([1, 2]) == color_hash("[1, 2]")
        assert color_hash(b"hello") == color_hash("hello")
        assert color_hash({"a", "b"}) == color_hash({"b", "a"})
        assert color_hash(frozenset({1, 2})) == color_hash(frozenset({2, 1}))
        assert color_hash({"a": 1, "b": 2}) == color_hash({"b": 2, "a": 1})

        class Label:
            def __init__(self, name):
                self.name = name

            def __str__(self):
                return f"Label({self.name})"

        assert color_hash(Label("psi")) == color_hash("Label(psi)")

    def test_warns_for_memory_address_repr(self):
        class Opaque:
            pass

        for x in (object(), Opaque(), (1, Opaque()), lambda: 1):
            with pytest.warns(UserWarning, match="memory address"):
                c = color_hash(x)
            assert len(c) == 4

    def test_nested_sets_and_dicts_are_sorted(self):
        x = ("a", frozenset({"cc", "bb"}), {"k": {"y", "x"}, "j": set()})
        assert _hash_repr(x) == (
            "('a', frozenset({'bb', 'cc'}), {'j': set(), 'k': {'x', 'y'}})"
        )
        assert _hash_repr((1,)) == "(1,)"

    def test_hue_wraps(self):
        assert color_hash("x", h=1.25) == color_hash("x", h=0.25)
        c = color_hash("x", h=(0.9, 1.1))
        assert all(0.0 <= ch <= 1.0 for ch in c)

    def test_accepts_numpy_scalars(self):
        assert color_hash("x", h=np.float32(0.25)) == pytest.approx(
            color_hash("x", h=0.25)
        )

    def test_invalid_options_raise(self):
        with pytest.raises(ValueError, match="space must be"):
            color_hash("x", space="rgb")
        with pytest.raises(ValueError, match="alpha must be"):
            color_hash("x", alpha=1.5)
        with pytest.raises(ValueError, match="bounds must be"):
            color_hash("x", s=(-0.1, 1.0))


@pytest.mark.parametrize(
    "name", ["blue", "orange", "green", "red", "yellow", "pink", "bluedark"]
)
def test_get_color_known_names(name):
    rgba = get_color(name)
    assert len(rgba) == 4 and rgba[3] == 1.0
    assert all(0.0 <= c <= 1.0 for c in rgba)
    assert get_color(name, alpha=0.5) == (*rgba[:3], 0.5)
    assert get_color(name, alpha=None) == rgba


def test_get_color_unknown_raises():
    with pytest.raises(KeyError):
        get_color("chartreuse")


def test_darken_color_scales_rgb_preserves_alpha():
    # red is (1, 0, 0, 1)
    assert darken_color("red", factor=0.5) == pytest.approx(
        (0.5, 0.0, 0.0, 1.0)
    )
    # alpha must be preserved untouched
    out = darken_color((1.0, 1.0, 1.0, 0.25), factor=0.5)
    assert out == pytest.approx((0.5, 0.5, 0.5, 0.25))


def test_average_color_rms():
    out = average_color([(1.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0)])
    assert out[0] == pytest.approx((0.5) ** 0.5)
    assert out[1] == pytest.approx(0.0)
    assert out[3] == pytest.approx(1.0)


def test_auto_colors_length_and_alpha():
    cols = auto_colors(5, alpha=0.7)
    assert len(cols) == 5
    assert all(len(c) == 4 and c[3] == 0.7 for c in cols)


def test_auto_colors_default_sequence_limit():
    assert len(auto_colors(7, default_sequence=True)) == 7
    with pytest.raises(ValueError):
        auto_colors(8, default_sequence=True)


class TestColorMix:
    @pytest.mark.parametrize("space", ["oklab", "linear", "srgb"])
    def test_endpoints_match_inputs(self, space):
        a = (0.2, 0.4, 0.8, 0.5)
        b = (0.9, 0.3, 0.1, 1.0)
        assert color_mix(a, b, 0.0, space=space) == pytest.approx(a)
        assert color_mix(a, b, 1.0, space=space) == pytest.approx(b)

    def test_srgb_and_linear_midpoints(self):
        assert color_mix("black", "white", 0.5, space="srgb") == pytest.approx(
            (0.5, 0.5, 0.5, 1.0)
        )
        lin_mid = color_mix("black", "white", 0.5, space="linear")
        assert lin_mid[:3] == pytest.approx(_srgb_encode((0.5, 0.5, 0.5)))
        assert lin_mid[3] == pytest.approx(1.0)

    def test_oklab_mix_toward_white_stays_opaque_and_lighter(self):
        base = to_rgba("steelblue")
        pale = color_mix(base, "white", 0.6)
        assert pale[3] == pytest.approx(1.0)
        l_base = _linear_rgb_to_oklab(_srgb_decode(base[:3]))[0]
        l_pale = _linear_rgb_to_oklab(_srgb_decode(pale[:3]))[0]
        assert l_pale == pytest.approx(0.4 * l_base + 0.6, abs=1e-4)

    def test_interpolates_alpha(self):
        out = color_mix((1, 0, 0, 0.2), (0, 0, 1, 0.8), 0.5)
        assert out[3] == pytest.approx(0.5)

    @pytest.mark.parametrize("space", ["oklab", "linear", "srgb"])
    def test_mixing_with_transparent_fades_without_darkening(self, space):
        out = color_mix("red", (0, 0, 0, 0), 0.5, space=space)
        assert out == pytest.approx((1.0, 0.0, 0.0, 0.5), abs=1e-6)

    @pytest.mark.parametrize("space", ["oklab", "linear", "srgb"])
    def test_all_transparent_falls_back_to_plain_mix(self, space):
        out = color_mix((1, 0, 0, 0), (0, 0, 1, 0), 0.5, space=space)
        expected = color_mix("red", "blue", 0.5, space=space)
        assert out == pytest.approx((*expected[:3], 0.0))

    def test_invalid_inputs_raise(self):
        with pytest.raises(ValueError, match="f must be"):
            color_mix("red", "blue", -0.1)
        with pytest.raises(ValueError, match="f must be"):
            color_mix("red", "blue", 1.1)
        with pytest.raises(ValueError, match="space must be"):
            color_mix("red", "blue", space="hsv")


class TestColorAverage:
    @pytest.mark.parametrize("space", ["oklab", "linear", "srgb"])
    def test_two_color_average_matches_mix(self, space):
        assert color_average(["red", "blue"], space=space) == pytest.approx(
            color_mix("red", "blue", 0.5, space=space)
        )

    def test_weighted_average_matches_mix(self):
        assert color_average(
            ["red", "blue"], weights=[3, 1], space="oklab"
        ) == pytest.approx(color_mix("red", "blue", 0.25, space="oklab"))

    def test_rms_matches_average_color(self):
        cols = [(1.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 0.5)]
        assert color_average(cols, space="rms") == pytest.approx(
            average_color(cols)
        )

    def test_invalid_inputs_raise(self):
        with pytest.raises(ValueError, match="must not be empty"):
            color_average([])
        with pytest.raises(ValueError, match="same length"):
            color_average(["red", "blue"], weights=[1.0])
        with pytest.raises(ValueError, match="non-negative"):
            color_average(["red", "blue"], weights=[1.0, -0.5])
        with pytest.raises(ValueError, match="positive"):
            color_average(["red", "blue"], weights=[0.0, 0.0])
        with pytest.raises(ValueError, match="space must be"):
            color_average(["red"], space="hsv")


class TestColorModify:
    def test_noop_preserves_color_and_alpha(self):
        c = (0.25, 0.6, 0.8, 0.4)
        assert color_modify(c) == pytest.approx(c, abs=1e-12)

    @pytest.mark.parametrize("color", ["white", "black", "red", "steelblue"])
    def test_oklab_round_trip_is_exact(self, color):
        rgba = to_rgba(color)
        assert color_modify(color) == pytest.approx(rgba, abs=1e-12)

    def test_white_is_oklab_unit_lightness(self):
        assert _linear_rgb_to_oklab((1.0, 1.0, 1.0)) == pytest.approx(
            (1.0, 0.0, 0.0), abs=1e-12
        )

    def test_lightness_chroma_hue_and_alpha(self):
        base = color_oklch(0.6, 0.3, 0.2, gamut="raise")
        lighter = color_modify(base, l_shift=0.15)
        l_lit = _linear_rgb_to_oklab(_srgb_decode(lighter[:3]))[0]
        assert l_lit == pytest.approx(0.75, abs=1e-4)

        gray = color_modify(base, c_scale=0.0)
        assert gray[0] == pytest.approx(gray[1], abs=1e-5)
        assert gray[1] == pytest.approx(gray[2], abs=1e-5)

        rotated = color_modify(base, h_shift=0.5, alpha=0.3)
        expected = color_oklch(0.6, 0.3, 0.7, gamut="reduce")
        assert rotated[:3] == pytest.approx(expected[:3], abs=1e-4)
        assert rotated[3] == pytest.approx(0.3)

    def test_explicit_overrides_ignore_scales_and_shifts(self):
        out = color_modify(
            "steelblue",
            l=0.7,
            c=0.2,
            h=0.5,
            l_scale=0.1,
            c_shift=0.9,
            h_shift=0.3,
        )
        assert out[:3] == pytest.approx(
            color_oklch(0.7, 0.2, 0.5, gamut="reduce")[:3], abs=1e-5
        )

    def test_gamut_modes_and_validation(self):
        with pytest.raises(ValueError, match="outside the sRGB gamut"):
            color_modify("red", c=1.0, gamut="raise")
        with pytest.warns(UserWarning, match="outside the sRGB gamut"):
            color_modify("red", c=1.0, gamut="clip")
        with pytest.raises(ValueError, match="gamut must be"):
            color_modify("red", gamut="compress")
        with pytest.raises(ValueError, match="l must be"):
            color_modify("red", l=1.5)
        with pytest.raises(ValueError, match="c must be"):
            color_modify("red", c=-0.1)
        with pytest.raises(ValueError, match="alpha must be"):
            color_modify("red", alpha=1.2)


class TestColorDarken:
    def test_scales_rgb_and_keeps_alpha(self):
        assert color_darken((0.6, 0.3, 0.9, 0.5), 0.5) == pytest.approx(
            (0.3, 0.15, 0.45, 0.5)
        )

    def test_factor_above_one_clips(self):
        assert color_darken((0.6, 0.3, 0.9, 1.0), 2.0) == pytest.approx(
            (1.0, 0.6, 1.0, 1.0)
        )


class TestColorPlainFloats:
    @pytest.mark.parametrize(
        "fn",
        [
            lambda: color_auto(3)[0],
            lambda: color_auto(3, default_sequence=True)[0],
            lambda: color_jitter("steelblue"),
            lambda: color_darken("steelblue"),
            lambda: color_hash("x", alpha=None),
        ],
    )
    def test_returns_rgba_of_python_floats(self, fn):
        color = fn()
        assert len(color) == 4
        assert all(type(c) is float for c in color)


class TestHashToColor:
    def test_returns_hex_of_color_hash(self):
        assert hash_to_color("hello") == to_hex(color_hash("hello"))
        assert hash_to_color("hello", s=0.5, space="okhsv") == to_hex(
            color_hash("hello", s=0.5, space="okhsv")
        )

    def test_alpha_gives_rgba_hex(self):
        out = hash_to_color("hello", alpha=0.5)
        assert out == to_hex(color_hash("hello", alpha=0.5), keep_alpha=True)
        assert len(out) == 9


class TestColorAliases:
    def test_top_level_exports(self):
        for name in (
            "color_auto",
            "color_average",
            "color_darken",
            "color_get",
            "color_hash",
            "color_jitter",
            "color_mix",
            "color_modify",
            "color_okhsl",
            "color_okhsv",
            "color_oklch",
            "darken_color",
            "get_color",
            "hash_to_color",
        ):
            assert hasattr(robodraw, name)
            assert name in robodraw.__all__

    def test_aliases_match_legacy_names(self):
        assert color_auto is auto_colors
        assert color_darken is darken_color
        assert color_get is get_color
        assert color_jitter is jitter_color


# --------------------------------------------------------------------------- #
# geometry
# --------------------------------------------------------------------------- #


def test_distance_and_mean():
    assert distance((0, 0), (3, 4)) == pytest.approx(5.0)
    assert distance((0, 0, 0), (1, 2, 2)) == pytest.approx(3.0)
    assert mean([1, 2, 3, 4]) == pytest.approx(2.5)


def test_shorten_line_2d():
    (xa, ya), (xb, yb) = shorten_line((0.0, 0.0), (10.0, 0.0), 2.0)
    assert (xa, ya) == pytest.approx((2.0, 0.0))
    assert (xb, yb) == pytest.approx((8.0, 0.0))


def test_shorten_line_asymmetric():
    pa, pb = shorten_line((0.0, 0.0), (10.0, 0.0), (1.0, 3.0))
    assert pa == pytest.approx((1.0, 0.0))
    assert pb == pytest.approx((7.0, 0.0))


@pytest.mark.parametrize(
    "coo,amount",
    [
        ((1.0, -2.0), 0.2),
        ([1.0, -2.0, 3.0], 0.0),
        (np.array([1.0, -2.0, 3.0]), (0.0, 0.3)),
    ],
)
def test_shorten_line_coincident_endpoints(coo, amount):
    pa, pb = shorten_line(coo, coo, amount)
    assert pa == pytest.approx(coo)
    assert pb == pytest.approx(coo)


@pytest.mark.parametrize(
    "coos,amount",
    [
        ([(0.0, 0.0, 0.0), (0.0, 3.0, 4.0)], (1.0, 2.0)),
        ([(0.0, 0.0), (1.0, 0.0)], (1.2, 0.25)),
    ],
)
def test_shorten_path_two_points_matches_shorten_line(coos, amount):
    pa, pb = shorten_path(coos, amount)
    ea, eb = shorten_line(*coos, amount)
    assert pa == pytest.approx(ea)
    assert pb == pytest.approx(eb)


def test_shorten_path_moves_only_ends():
    coos = [(0.0, 0.0), (0.0, 2.0), (2.0, 2.0), (2.0, 0.0)]
    got = shorten_path(coos, 0.5)
    assert got[0] == pytest.approx((0.0, 0.5))
    assert got[1:3] == coos[1:3]
    assert got[-1] == pytest.approx((2.0, 0.5))


def test_get_control_points_returns_two_points():
    ca, cb = get_control_points((0, 0), (1, 0), (2, 1))
    assert len(ca) == 2 and len(cb) == 2


def test_gen_points_around_count_and_radius():
    pts = list(gen_points_around((5.0, -3.0), radius=2.0, resolution=8))
    assert len(pts) == 8
    for x, y in pts:
        assert math.hypot(x - 5.0, y + 3.0) == pytest.approx(2.0)


# --------------------------------------------------------------------------- #
# parse_style_preset
# --------------------------------------------------------------------------- #


def test_parse_style_preset_none_and_kwargs():
    presets = {None: {}}
    assert parse_style_preset(presets, None) == {}
    assert parse_style_preset(presets, None, color="red") == {"color": "red"}


def test_parse_style_preset_single_and_override():
    presets = {"p": {"color": "red", "linewidth": 1}}
    assert parse_style_preset(presets, "p") == {"color": "red", "linewidth": 1}
    # explicit kwargs override the preset
    out = parse_style_preset(presets, "p", linewidth=9)
    assert out == {"color": "red", "linewidth": 9}


def test_parse_style_preset_chained_later_wins():
    presets = {"a": {"color": "red"}, "b": {"color": "blue", "lw": 2}}
    out = parse_style_preset(presets, ("a", "b"))
    assert out == {"color": "blue", "lw": 2}


def test_parse_style_preset_warns_on_missing():
    with pytest.warns(UserWarning, match="no preset 'nope'"):
        parse_style_preset({None: {}}, "nope")
