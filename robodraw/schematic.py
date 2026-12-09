"""Draw 2D and pseudo-3D diagrams programmatically using matplotlib."""

import numbers
import re
import warnings
from contextlib import contextmanager
from math import (
    atan2,
    cbrt,
    ceil,
    copysign,
    cos,
    degrees,
    floor,
    hypot,
    pi,
    sin,
    sqrt,
)

import matplotlib as mpl
import matplotlib.pyplot as plt

_PROJECTION_DEFAULTS = {
    "orthographic": ("orthographic", 20, 40),
    "axonometric": ("axonometric", 15, 120),
    "isometric": ("axonometric", 30, 150),
}


def _readable_angle(angle):
    """Normalize an angle to (-90, 90] so text reads right-way-up.

    Returns
    -------
    normalized : float
        The angle in (-90, 90].
    flipped : bool
        Whether the angle was flipped by 180 degrees.
    """
    angle = angle % 360
    if angle > 90 and angle <= 270:
        angle -= 180
        flipped = True
    else:
        flipped = False
    if angle > 180:
        angle -= 360
    return angle, flipped


def parse_projection(projection):
    """Parse a projection specification into a normalized tuple of
    ``(mode, arg1, arg2)``.

    Parameters
    ----------
    projection : str or tuple
        The projection specification. Can be:

        - A 3-tuple ``(mode, arg1, arg2)`` specifying the projection
          mode and its parameters explicitly, e.g.
          ``("orthographic", 20, 40)`` or ``("axonometric", 50, 12)``.
        - A 2-tuple ``(arg1, arg2)`` which defaults to orthographic,
          e.g. ``(20, 40)`` is equivalent to
          ``("orthographic", 20, 40)``.
        - A string ``"orthographic"`` or ``"axonometric"`` which uses
          the default parameters for that mode.

    Returns
    -------
    tuple
        A 3-tuple of ``(mode, arg1, arg2)``.
    """
    if isinstance(projection, str):
        try:
            return _PROJECTION_DEFAULTS[projection]
        except KeyError:
            raise ValueError(
                f"Unknown projection mode: {projection!r}. "
                "Expected 'orthographic' or 'axonometric'."
            )

    mode, *args = projection
    if isinstance(mode, str):
        if mode not in _PROJECTION_DEFAULTS:
            raise ValueError(
                f"Unknown projection mode: {mode!r}. "
                "Expected 'orthographic' or 'axonometric'."
            )
        return (mode, *args)

    # no string mode given, assume orthographic with (arg1, arg2)
    return ("orthographic", mode, *args)


class Drawing:
    """Draw 2D or pseudo-3D diagrams using matplotlib. This handles the
    3D projection and the z-ordering of the elements, as well as named
    preset styles for repeated elements, and the automatic adjustment of the
    figure limits. It also has basic support for drawing smooth curves and
    shaded areas around certain elements automatically.

    Parameters
    ----------
    background : color, optional
        The background color of the figure, defaults to transparent.
    drawcolor : color, optional
        The default color to draw lines and text in.
    shapecolor : color, optional
        The default color to fill shapes with.
    projection : tuple, optional
        The 3D projection mode and parameters, specified as a tuple of
        ``(mode, *args)``. Available modes:

        - ``("orthographic", azimuth, elevation)`` : Orthographic
          projection (camera at infinity). ``azimuth`` is the horizontal
          camera angle in degrees (0 means looking along +y, i.e. the
          y-axis extends into the page). ``elevation`` is the vertical
          angle above the horizontal (0 is side-on, 90 is top-down).
          ``("orthographic", 0, 90)`` gives an exact top-down view.
        - ``("axonometric", a, b)`` : Axonometric projection
          where ``a`` and ``b`` are the angles of the x and y axes
          measured counterclockwise from horizontal, in degrees. True
          isometric projection is ``("axonometric", 30, 150)``, which you can
          also specify with the string ``"isometric"``.

        Default is ``("orthographic", 20, 40)``.
    xscale : float
        A factor to scale the x-axis by.
    yscale : float
        A factor to scale the y-axis by.
    zscale : float
        A factor to scale the z-axis by.
    presets : dict[str, dict], optional
        A dictionary of named style presets. When you add an element to the
        drawing, you can specify a preset name to use as default styling.
        Presets can also set drawing options. For example, a line preset can
        set both ``color="red"`` and ``arrowhead=True``.
    ax : matplotlib.axes.Axes
        The axes to draw on. If None, a new figure is created. If an external
        `ax` is supplied, then note that this `Drawing` instance will not
        automatically adjust the limits of the axes as elements are added.
    adjust_lims : bool or "auto", optional
        Whether to automatically adjust the axes limits as elements are added.
        If "auto" (the default), then this is ``True`` if ``ax`` is None, else
        ``False``, i.e. only adjust limits if we own the figure.
    kwargs
        Passed to ``plt.figure`` if ``ax`` is None.
    """

    def __init__(
        self,
        background=(0, 0, 0, 0),
        drawcolor=(0.14, 0.15, 0.16, 1.0),
        shapecolor=(0.45, 0.50, 0.55, 1.0),
        projection=("orthographic", 20, 40),
        xscale=1,
        yscale=1,
        zscale=1,
        presets=None,
        ax=None,
        adjust_lims="auto",
        **kwargs,
    ):
        if ax is None:
            self.fig = plt.figure(**kwargs)
            self.fig.set_facecolor(background)
            self.ax = self.fig.add_subplot(111)
            self.fig_owner = True
            if adjust_lims == "auto":
                adjust_lims = True
        else:
            self.ax = ax
            self.fig = self.ax.figure
            self.fig_owner = False
            if adjust_lims == "auto":
                adjust_lims = False

        self.adjust_lims = adjust_lims

        self.ax.set_axis_off()
        self.ax.set_aspect("equal")
        self.ax.set_clip_on(False)

        self.drawcolor = drawcolor
        self.shapecolor = shapecolor

        self._xmin = None
        self._xmax = None
        self._ymin = None
        self._ymax = None
        self.presets = {} if presets is None else dict(presets)
        self.presets.setdefault(None, {})

        self._project_xscale = xscale
        self._project_yscale = yscale
        self._project_zscale = zscale

        mode, *proj_args = parse_projection(projection)
        self._projection = mode
        if mode == "orthographic":
            self._project_azimuth = proj_args[0]
            self._project_elevation = proj_args[1]
        else:
            self._project_a = proj_args[0]
            self._project_b = proj_args[1]

        self._3d_xmin = None
        self._3d_xmax = None
        self._3d_ymin = None
        self._3d_ymax = None
        self._3d_zmin = None
        self._3d_zmax = None

        self._offset = (0, 0, 0)
        self._screen_offset = (0, 0)

    def _axis_angle(self, axis):
        """Get the screen rotation angle (in degrees) of a 3D axis."""
        coo = [0, 0, 0]
        coo[axis] = 1
        sx, sy = self._3d_project(*coo)
        ox, oy = self._3d_project(0, 0, 0)
        return degrees(atan2(sy - oy, sx - ox))

    def _2d_project(self, x, y):
        return simple_scale(
            x,
            y,
            xscale=self._project_xscale,
            yscale=self._project_yscale,
        )

    def _3d_project(self, x, y, z):
        if self._projection == "orthographic":
            return orthographic_project(
                x,
                y,
                z,
                azimuth=self._project_azimuth,
                elevation=self._project_elevation,
                xscale=self._project_xscale,
                yscale=self._project_yscale,
                zscale=self._project_zscale,
            )
        else:
            return axonometric_project(
                x,
                y,
                z,
                a=self._project_a,
                b=self._project_b,
                xscale=self._project_xscale,
                yscale=self._project_yscale,
                zscale=self._project_zscale,
            )

    def _coo_to_zorder(self, x, y, z):
        if self._projection == "orthographic":
            return orthographic_zorder(
                x,
                y,
                z,
                azimuth=self._project_azimuth,
                elevation=self._project_elevation,
                xscale=self._project_xscale,
                yscale=self._project_yscale,
                zscale=self._project_zscale,
            )
        else:
            return coo_to_zorder(
                x,
                y,
                z,
                a=self._project_a,
                b=self._project_b,
                xscale=self._project_xscale,
                yscale=self._project_yscale,
                zscale=self._project_zscale,
            )

    def translate(self, dx=0, dy=0, dz=0):
        """Translate all draw operations in coordinate space (i.e. before any
        projection and scaling).

        When called directly, the translation is permanent and accumulates
        with any existing offset. When used as a context manager, the previous
        offset is restored upon exiting the context.

        Parameters
        ----------
        dx : float
            The x offset.
        dy : float
            The y offset.
        dz : float
            The z offset (only relevant for 3D coordinates).

        Examples
        --------

            >>> d = Drawing()
            >>> d.translate(10, 5)
            >>> d.circle((0, 0))  # drawn at (10, 5)

            >>> d = Drawing()
            >>> with d.translate(10, 5):
            ...     d.circle((0, 0))  # drawn at (10, 5)
        """
        ox, oy, oz = self._offset
        self._offset = (ox + dx, oy + dy, oz + dz)

        @contextmanager
        def restore_offset():
            try:
                yield self
            finally:
                self._offset = (ox, oy, oz)

        return restore_offset()

    def translate_screen(self, dx=0, dy=0):
        """Translate all draw operations in 2D screen space (i.e. *after* any
        projection and scaling).

        When called directly, the translation is permanent and accumulates
        with any existing screen offset. When used as a context manager, the
        previous screen offset is restored upon exiting the context.

        Parameters
        ----------
        dx : float
            The x screen offset.
        dy : float
            The y screen offset.

        Examples
        --------

            >>> d = Drawing()
            >>> d.translate_screen(10, 5)
            >>> d.circle((0, 0, 0))  # 3D projected, then shifted

            >>> d = Drawing()
            >>> with d.translate_screen(10, 5):
            ...     d.circle((0, 0, 0))  # 3D projected, then shifted
        """
        ox, oy = self._screen_offset
        self._screen_offset = (ox + dx, oy + dy)

        @contextmanager
        def restore_offset():
            try:
                yield self
            finally:
                self._screen_offset = (ox, oy)

        return restore_offset()

    def project(self, coo):
        """Find where a coordinate is drawn on screen.

        This applies the current :meth:`translate` offset, then the
        projection and scaling, then the current :meth:`translate_screen`
        offset, the same as for any element drawn at ``coo``. Nothing is
        drawn and the drawing's bounds are not changed.

        Parameters
        ----------
        coo : tuple[float, float] or tuple[float, float, float]
            The 2D or 3D coordinate to project.

        Returns
        -------
        x, y : float
            The screen coordinate.

        Examples
        --------
        Find the screen angle of a bond in a 3D drawing::

            >>> d = Drawing()
            >>> xa, ya = d.project((0, 0, 0))
            >>> xb, yb = d.project((1, 0, 1))
            >>> angle = math.degrees(math.atan2(yb - ya, xb - xa))
        """
        if len(coo) == 2:
            x, y = coo
            dx, dy, _ = self._offset
            x, y = self._2d_project(x + dx, y + dy)
        else:
            x, y, z = coo
            dx, dy, dz = self._offset
            x, y = self._3d_project(x + dx, y + dy, z + dz)
        sx, sy = self._screen_offset
        return x + sx, y + sy

    def bounds(self):
        """Get the screen space bounding box of everything drawn so far.

        It covers the projected coordinates of each element, and the extent of
        circular markers, but not the rendered size of text.

        Returns
        -------
        tuple[float, float, float, float] or None
            The bounds as ``(xmin, xmax, ymin, ymax)``, or ``None`` if
            nothing has been drawn yet.

        Examples
        --------
        Place a second panel to the right of the first, with a gap::

            >>> d = Drawing()
            >>> d.circle((0, 0, 0))
            >>> d.circle((1, 1, 1))
            >>> xmin, xmax, _, _ = d.bounds()
            >>> with d.translate_screen(xmax - xmin + 0.5, 0):
            ...     d.circle((0, 0, 0))
        """
        if self._xmin is None:
            return None
        return (self._xmin, self._xmax, self._ymin, self._ymax)

    def _project_coos(
        self,
        coos,
        style,
        zorder_delta=0.0,
        zorder_aggregate="mean",
        project=True,
    ):
        """Possibly project sequence of coordinates and inject zorder."""
        _check_coordinate_dimensions(coos)

        if isinstance(zorder_aggregate, str):
            try:
                zorder_aggregate = {"mean": mean, "min": min, "max": max}[
                    zorder_aggregate
                ]
            except KeyError:
                raise ValueError(
                    f"Unknown zorder_aggregate {zorder_aggregate!r}, expected "
                    "'mean', 'min', 'max' or a callable."
                ) from None

        if not project:
            # screen coordinates are ordered like 2d ones
            style.setdefault("zorder", zorder_delta)
            return coos

        if len(coos[0]) == 2:
            style.setdefault("zorder", zorder_delta)
        else:
            dx, dy, dz = self._offset
            coos3d = [(x + dx, y + dy, z + dz) for x, y, z in coos]
            # before the bounds, so a failing aggregate leaves them unchanged
            zm = zorder_aggregate(self._coo_to_zorder(*coo) for coo in coos3d)
            for x, y, z in coos3d:
                if self._3d_xmin is None:
                    self._3d_xmin = self._3d_xmax = x
                    self._3d_ymin = self._3d_ymax = y
                    self._3d_zmin = self._3d_zmax = z
                else:
                    self._3d_xmin = min(self._3d_xmin, x)
                    self._3d_xmax = max(self._3d_xmax, x)
                    self._3d_ymin = min(self._3d_ymin, y)
                    self._3d_ymax = max(self._3d_ymax, y)
                    self._3d_zmin = min(self._3d_zmin, z)
                    self._3d_zmax = max(self._3d_zmax, z)
            style.setdefault("zorder", zm + zorder_delta)

        return [self.project(coo) for coo in coos]

    def _adjust_lims(self, x, y):
        xchange = ychange = False
        if self._xmin is None or x < self._xmin:
            xchange = True
            self._xmin = x

        if self._xmax is None or x > self._xmax:
            xchange = True
            self._xmax = x

        if self._ymin is None or y < self._ymin:
            ychange = True
            self._ymin = y

        if self._ymax is None or y > self._ymax:
            ychange = True
            self._ymax = y

        if not self.adjust_lims:
            # track bounds, but leave the limits of an external axes alone
            return

        if xchange and self._xmin != self._xmax:
            dx = self._xmax - self._xmin
            plot_xmin = self._xmin - dx * 0.01
            plot_xmax = self._xmax + dx * 0.01
            self.ax.set_xlim(plot_xmin, plot_xmax)
        if ychange and self._ymin != self._ymax:
            dy = self._ymax - self._ymin
            plot_ymin = self._ymin - dy * 0.01
            plot_ymax = self._ymax + dy * 0.01
            self.ax.set_ylim(plot_ymin, plot_ymax)

    def text(self, coo, text, preset=None, **kwargs):
        """Place text at the specified coordinate.

        Parameters
        ----------
        coo : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinate of the text. If 3D, the coordinate will be
            projected onto the 2D plane, and a z-order will be assigned.
        text : str
            The text to place.
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the text.
        kwargs
            Specific style options passed to ``matplotlib.axes.Axes.text``.
        """
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("color", self.drawcolor)
        style.setdefault("horizontalalignment", "center")
        style.setdefault("verticalalignment", "center")
        style.setdefault("clip_on", False)
        ((x, y),) = self._project_coos(
            [coo],
            style,
            zorder_delta=style.pop("zorder_delta", 0.02),
            project=project,
        )
        self.ax.text(x, y, text, **style)
        self._adjust_lims(x, y)

    def text_between(self, cooa, coob, text, preset=None, **kwargs):
        """Place text between two coordinates.

        Parameters
        ----------
        cooa, coob : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinates of the text endpoints. If 3D, the
            coordinates will be projected onto the 2D plane, and a z-order
            will be assigned from their depths.
        text : str
            The text to place.
        center : float, optional
            The position of the text along the line, where 0.0 is the start and
            1.0 is the end. Default is 0.5.
        shorten : float or tuple[float, float], optional
            Shorten the implicit line by this distance at each end, measured
            in the supplied coordinates before projection. If a tuple, the
            first value is the start shortening, the second the end
            shortening.
        shorten_screen : float or tuple[float, float], optional
            Shorten the implicit line by this distance at each end, measured on
            screen after projection, for example a marker's radius. Takes the
            same forms as ``shorten``.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "mean".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the text.
        kwargs
            Specific style options passed to ``matplotlib.axes.Axes.text``.
        """
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("color", self.drawcolor)
        style.setdefault("horizontalalignment", "center")
        style.setdefault("verticalalignment", "center")
        style.setdefault("clip_on", False)
        center = style.pop("center", 0.5)
        shorten = style.pop("shorten", None)
        shorten_screen = style.pop("shorten_screen", None)

        if shorten is not None:
            cooa, coob = shorten_path([cooa, coob], shorten)

        (xa, ya), (xb, yb) = self._project_coos(
            [cooa, coob],
            style,
            zorder_delta=style.pop("zorder_delta", 0.02),
            zorder_aggregate=style.pop("zorder_aggregate", "mean"),
            project=project,
        )

        if shorten_screen is not None:
            (xa, ya), (xb, yb) = shorten_path(
                [(xa, ya), (xb, yb)], shorten_screen
            )

        # compute midpoint
        x = xa * (1 - center) + xb * center
        y = ya * (1 - center) + yb * center

        # compute angle
        if xa <= xb:
            angle = atan2(yb - ya, xb - xa) * 180 / pi
        else:
            angle = atan2(ya - yb, xa - xb) * 180 / pi
        style.setdefault("rotation", angle)

        self.ax.text(x, y, text, **style)
        self._adjust_lims(x, y)

    def label_ax(self, x, y, text, preset=None, **kwargs):
        """Place text at the specified location, using the axis coordinates
        rather than 2D or 3D data coordinates.

        Parameters
        ----------
        x, y : float
            The x and y positions of the text, relative to the axis.
        text : str
            The text to place.
        preset : str, optional
            A preset style to use for the text.
        kwargs
            Specific style options passed to ``matplotlib.axes.Axes.text``.
        """
        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("color", self.drawcolor)
        style.setdefault("horizontalalignment", "center")
        style.setdefault("verticalalignment", "center")
        style.setdefault("transform", self.ax.transAxes)
        self.ax.text(x, y, text, **style)

    def label_fig(self, x, y, text, preset=None, **kwargs):
        """Place text at the specified location, using the figure coordinates
        rather than 2D or 3D data coordinates.

        Parameters
        ----------
        x, y : float
            The x and y positions of the text, relative to the figure.
        text : str
            The text to place.
        preset : str, optional
            A preset style to use for the text.
        kwargs
            Specific style options passed to ``matplotlib.axes.Axes.text``.
        """
        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("color", self.drawcolor)
        style.setdefault("horizontalalignment", "center")
        style.setdefault("verticalalignment", "center")
        style.setdefault("transform", self.fig.transFigure)
        self.ax.text(x, y, text, **style)

    def _project_and_parse_style_for_marker(
        self,
        coo,
        preset=None,
        project=True,
        **kwargs,
    ):
        style = parse_style_preset(self.presets, preset, **kwargs)
        if "color" in style:
            # assume coloring whole shape
            style.setdefault("facecolor", style.pop("color"))
        style.setdefault("facecolor", self.shapecolor)
        style.setdefault("edgecolor", darken_color(style["facecolor"]))
        style.setdefault("linewidth", 1)
        style.setdefault("radius", 0.25)
        style.setdefault("clip_on", False)
        ((x, y),) = self._project_coos(
            [coo],
            style,
            zorder_delta=style.pop("zorder_delta", 0.01),
            project=project,
        )
        return x, y, style

    def _adjust_lims_for_marker(self, x, y, r):
        for _x, _y in [
            (x - 1.1 * r, y),
            (x + 1.1 * r, y),
            (x, y - 1.1 * r),
            (x, y + 1.1 * r),
        ]:
            self._adjust_lims(_x, _y)

    def circle(self, coo, preset=None, **kwargs):
        """Draw a circle at the specified coordinate.

        Parameters
        ----------
        coo : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinate of the circle. If 3D, the coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the circle.
        kwargs
            Specific style options passed to ``matplotlib.patches.Circle``.
        """
        x, y, style = self._project_and_parse_style_for_marker(
            coo, preset=preset, **kwargs
        )

        if style.pop("marker", "o") != "o":
            warnings.warn(
                "Marker style specified for circle, but circle always uses "
                "a circular marker. Did you mean to use marker() instead?"
            )

        circle = mpl.patches.Circle((x, y), **style)
        self.ax.add_artist(circle)
        self._adjust_lims_for_marker(x, y, style["radius"])

    def wedge(self, coo, theta1, theta2, preset=None, **kwargs):
        """Draw a wedge at the specified coordinate.

        Parameters
        ----------
        coo : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinate of the wedge. If 3D, the coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        theta1 : float
            The angle in degrees of the first edge of the wedge.
        theta2 : float
            The angle in degrees of the second edge of the wedge.
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the wedge.
        kwargs
            Specific style options passed to ``matplotlib.patches.Wedge``.
        """
        x, y, style = self._project_and_parse_style_for_marker(
            coo, preset=preset, **kwargs
        )

        # wedge uses r, not radius
        style["r"] = style.pop("radius")
        # and is not filled by default
        style.setdefault("fill", True)

        wedge = mpl.patches.Wedge(
            (x, y), theta1=theta1, theta2=theta2, **style
        )

        self.ax.add_artist(wedge)
        self._adjust_lims_for_marker(x, y, style["r"])

    def dot(self, coo, preset=None, **kwargs):
        """Draw a small circle with no border. Alias for circle with defaults
        `radius=0.1` and `linewidth=0.0`.

        Parameters
        ----------
        coo : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinate of the dot. If 3D, the coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the dot.
        kwargs
            Specific style options passed to ``matplotlib.patches.Circle``.
        """
        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("radius", 0.1)
        style.setdefault("linewidth", 0.0)
        # the style already includes the preset, so skip preset lookup here
        self.circle(coo, preset=(), **style)

    def regular_polygon(self, coo, preset=None, **kwargs):
        """Draw a regular polygon at the specified coordinate.

        Parameters
        ----------
        coo : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinate of the polygon. If 3D, the coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        n : int
            The number of sides of the polygon.
        orientation : float, optional
            The orientation of the polygon in radians. Default is 0.0.
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the polygon.
        kwargs
            Specific style options passed to ``matplotlib.patches.Polygon``.
        """
        x, y, style = self._project_and_parse_style_for_marker(
            coo, preset=preset, **kwargs
        )

        n = style.pop("n", 3)
        orientation = style.pop("orientation", 0.0)

        rpoly = mpl.patches.RegularPolygon(
            (x, y), numVertices=n, orientation=orientation, **style
        )
        self.ax.add_artist(rpoly)
        self._adjust_lims_for_marker(x, y, style["radius"])

    def star(self, coo, preset=None, **kwargs):
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        radius = style.pop("radius", 0.1)
        npoint = style.pop("npoint", 9)
        orientation = style.pop("orientation", 0)

        ((x, y),) = self._project_coos(
            [coo],
            style,
            zorder_delta=style.pop("zorder_delta", 0.01),
            project=project,
        )

        for i in range(npoint):
            # start at vertical
            theta = 2 * pi * (i / npoint + 1 / 4) + orientation
            rc = radius * cos(theta)
            rs = radius * sin(theta)
            self.line(
                (x, y), (x + rc, y + rs), preset=(), project=False, **style
            )

    def cross(self, coo, preset=None, **kwargs):
        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("npoint", 4)
        style.setdefault("orientation", pi / 4)
        self.star(coo, preset=(), **style)

    def marker(self, coo, preset=None, **kwargs):
        """Draw a 'marker' at the specified coordinate. This is a shorthand for
        creating polygons with shape specified by a single character.

        Parameters
        ----------
        coo : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinate of the marker. If 3D, the coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        marker : str, optional
            The marker shape to draw. One of ``"o.v^<>sDphH8"``.
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the marker.
        kwargs
            Specific style options.
        """
        x, y, style = self._project_and_parse_style_for_marker(
            coo,
            preset=preset,
            **kwargs,
        )

        marker = style.pop("marker", "s")
        if marker in ("o", "."):
            return self.circle((x, y), preset=(), project=False, **style)

        if isinstance(marker, int):
            n = marker
            orientation = 0.0
        else:
            n, orientation = {
                "v": (3, pi / 3),
                "^": (3, 0),
                "<": (3, pi / 2),
                ">": (3, -pi / 2),
                "s": (4, pi / 4),
                "D": (4, 0),
                "p": (5, 0),
                "h": (6, 0),
                "H": (6, pi / 2),
                "8": (8, 0),
            }[marker]

        self.regular_polygon(
            (x, y),
            n=n,
            orientation=orientation,
            preset=(),
            project=False,
            **style,
        )

    def square(self, coo, preset=None, **kwargs):
        """Draw a square of 'radius' `radius` at the specified coordinate.
        This is a shorthand for `Drawing.marker` with marker='s'.
        """
        x, y, style = self._project_and_parse_style_for_marker(
            coo, preset=preset, **kwargs
        )

        if style.pop("marker", "s") != "s":
            warnings.warn(
                "Marker style specified for square, but square always uses "
                "a square marker. Did you mean to use marker() instead?"
            )

        return self.marker(
            (x, y), marker="s", preset=(), project=False, **style
        )

    def cube(self, coo, preset=None, **kwargs):
        """Draw a cube at the specified coordinate, which must be 3D.

        Parameters
        ----------
        coo : tuple[int, int, int]
            The 3D coordinate of the cube. The coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        preset : str, optional
            A preset style to use for the cube.
        kwargs
            Specific style options passed to ``matplotlib.patches.Polygon``.
        """
        style = parse_style_preset(self.presets, preset, **kwargs)

        r = style.pop("radius", 0.25)
        x, y, z = coo
        xm, xp = x - r, x + r
        ym, yp = y - r, y + r
        zm, zp = z - r, z + r

        faces = [
            ((xm, ym, zm), (xm, ym, zp), (xm, yp, zp), (xm, yp, zm)),
            ((xp, ym, zm), (xp, ym, zp), (xp, yp, zp), (xp, yp, zm)),
            ((xp, ym, zm), (xp, ym, zp), (xm, ym, zp), (xm, ym, zm)),
            ((xp, yp, zm), (xp, yp, zp), (xm, yp, zp), (xm, yp, zm)),
            ((xp, ym, zm), (xp, yp, zm), (xm, yp, zm), (xm, ym, zm)),
            ((xp, ym, zp), (xp, yp, zp), (xm, yp, zp), (xm, ym, zp)),
        ]
        for face in faces:
            self.shape(face, preset=(), **style)

    def tetrahedron(self, coo, preset=None, **kwargs):
        """Draw a tetrahedron at the specified coordinate, which must be 3D.

        Parameters
        ----------
        coo : tuple[int, int, int]
            The 3D coordinate of the tetrahedron. The coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        preset : str, optional
            A preset style to use for the tetrahedron.
        kwargs
            Specific style options passed to ``matplotlib.patches.Polygon``.
        """
        style = parse_style_preset(self.presets, preset, **kwargs)

        r = style.pop("radius", 0.25)
        x, y, z = coo
        s = r * sqrt(3)
        v = [
            (x + s, y + s, z + s),
            (x + s, y - s, z - s),
            (x - s, y + s, z - s),
            (x - s, y - s, z + s),
        ]
        faces = [
            (v[1], v[2], v[3]),
            (v[0], v[2], v[3]),
            (v[0], v[1], v[3]),
            (v[0], v[1], v[2]),
        ]
        for face in faces:
            self.shape(face, preset=(), **style)

    def octahedron(self, coo, preset=None, **kwargs):
        """Draw an octahedron at the specified coordinate, which must be 3D.

        Parameters
        ----------
        coo : tuple[int, int, int]
            The 3D coordinate of the octahedron. The coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        preset : str, optional
            A preset style to use for the octahedron.
        kwargs
            Specific style options passed to ``matplotlib.patches.Polygon``.
        """
        style = parse_style_preset(self.presets, preset, **kwargs)

        r = style.pop("radius", 0.25)
        x, y, z = coo
        s = r * sqrt(3)
        v = [
            (x + s, y, z),
            (x - s, y, z),
            (x, y + s, z),
            (x, y - s, z),
            (x, y, z + s),
            (x, y, z - s),
        ]
        faces = [
            (v[0], v[2], v[4]),
            (v[0], v[4], v[3]),
            (v[0], v[3], v[5]),
            (v[0], v[5], v[2]),
            (v[1], v[2], v[4]),
            (v[1], v[4], v[3]),
            (v[1], v[3], v[5]),
            (v[1], v[5], v[2]),
        ]
        for face in faces:
            self.shape(face, preset=(), **style)

    def dodecahedron(self, coo, preset=None, **kwargs):
        """Draw a dodecahedron at the specified coordinate, which must be 3D.

        Parameters
        ----------
        coo : tuple[int, int, int]
            The 3D coordinate of the dodecahedron. The coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        preset : str, optional
            A preset style to use for the dodecahedron.
        kwargs
            Specific style options passed to ``matplotlib.patches.Polygon``.
        """
        style = parse_style_preset(self.presets, preset, **kwargs)

        r = style.pop("radius", 0.25)
        x, y, z = coo
        phi = (1 + sqrt(5)) / 2
        s = r * sqrt(5 / (3 + 4 * phi))
        a = s
        b = s / phi
        c = s * phi
        v = [
            (x + a, y + a, z + a),
            (x + a, y + a, z - a),
            (x + a, y - a, z + a),
            (x + a, y - a, z - a),
            (x - a, y + a, z + a),
            (x - a, y + a, z - a),
            (x - a, y - a, z + a),
            (x - a, y - a, z - a),
            (x, y + b, z + c),
            (x, y + b, z - c),
            (x, y - b, z + c),
            (x, y - b, z - c),
            (x + b, y + c, z),
            (x + b, y - c, z),
            (x - b, y + c, z),
            (x - b, y - c, z),
            (x + c, y, z + b),
            (x + c, y, z - b),
            (x - c, y, z + b),
            (x - c, y, z - b),
        ]
        faces = [
            (v[0], v[8], v[4], v[14], v[12]),
            (v[0], v[12], v[1], v[17], v[16]),
            (v[0], v[16], v[2], v[10], v[8]),
            (v[1], v[9], v[5], v[14], v[12]),
            (v[1], v[17], v[3], v[11], v[9]),
            (v[2], v[16], v[17], v[3], v[13]),
            (v[2], v[13], v[15], v[6], v[10]),
            (v[3], v[11], v[7], v[15], v[13]),
            (v[4], v[8], v[10], v[6], v[18]),
            (v[4], v[18], v[19], v[5], v[14]),
            (v[5], v[19], v[7], v[11], v[9]),
            (v[6], v[15], v[7], v[19], v[18]),
        ]
        for face in faces:
            self.shape(face, preset=(), **style)

    def icosahedron(self, coo, preset=None, **kwargs):
        """Draw an icosahedron at the specified coordinate, which must be 3D.

        Parameters
        ----------
        coo : tuple[int, int, int]
            The 3D coordinate of the icosahedron. The coordinate will
            be projected onto the 2D plane, and a z-order will be assigned.
        preset : str, optional
            A preset style to use for the icosahedron.
        kwargs
            Specific style options passed to ``matplotlib.patches.Polygon``.
        """
        style = parse_style_preset(self.presets, preset, **kwargs)

        r = style.pop("radius", 0.25)
        x, y, z = coo
        phi = (1 + sqrt(5)) / 2
        s = r * sqrt(3) / phi**2
        a = s
        b = s * phi
        v = [
            (x, y + a, z + b),
            (x, y - a, z + b),
            (x, y + a, z - b),
            (x, y - a, z - b),
            (x + a, y + b, z),
            (x - a, y + b, z),
            (x + a, y - b, z),
            (x - a, y - b, z),
            (x + b, y, z + a),
            (x - b, y, z + a),
            (x + b, y, z - a),
            (x - b, y, z - a),
        ]
        faces = [
            (v[0], v[1], v[8]),
            (v[0], v[8], v[4]),
            (v[0], v[4], v[5]),
            (v[0], v[5], v[9]),
            (v[0], v[9], v[1]),
            (v[1], v[8], v[6]),
            (v[1], v[6], v[7]),
            (v[1], v[7], v[9]),
            (v[2], v[3], v[11]),
            (v[2], v[11], v[5]),
            (v[2], v[5], v[4]),
            (v[2], v[4], v[10]),
            (v[2], v[10], v[3]),
            (v[3], v[10], v[6]),
            (v[3], v[6], v[7]),
            (v[3], v[7], v[11]),
            (v[4], v[8], v[10]),
            (v[5], v[9], v[11]),
            (v[6], v[8], v[10]),
            (v[7], v[9], v[11]),
        ]
        for face in faces:
            self.shape(face, preset=(), **style)

    def line(self, cooa, coob, preset=None, **kwargs):
        """Draw a line between two coordinates.

        Parameters
        ----------
        cooa, coob : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinates of the line endpoints. If 3D, the
            coordinates will be projected onto the 2D plane, and a z-order
            will be assigned from their depths.
        shorten : float or tuple[float, float], optional
            Shorten the line by this distance at each end, measured in the
            supplied coordinates before projection. If a tuple, the first value
            is the start shortening, the second the end shortening.
        shorten_screen : float or tuple[float, float], optional
            Shorten the line by this distance at each end, measured on screen
            after projection, for example a marker's radius. Takes the same
            forms as ``shorten``.
        stretch : float
            Stretch the line by this *relative* factor. 1.0 is no stretch, 0.5
            is half length, 2.0 is double length. Default is 1.0.
        arrowhead : bool or dict, optional
            Draw an arrowhead at the end of the line. Default is False. If a
            dict, it is passed as keyword arguments to the arrowhead method.
        text : str or dict, optional
            Add text at the middle of the line, rotated to follow it. If a
            dict, it is passed as keyword arguments to ``text_between``, with
            the text itself under ``"text"``.
        text_left, text_right : str or dict, optional
            Like ``text``, but placed at the start or end of the line.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "mean".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the line.
        kwargs
            Specific style options passed to ``matplotlib.lines.Line2D``.

        See Also
        --------
        Drawing.arrowhead, Drawing.curve
        """
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("color", self.drawcolor)
        style.setdefault("solid_capstyle", "round")
        style.setdefault("text", None)
        stretch = style.pop("stretch", None)
        shorten = style.pop("shorten", None)
        shorten_screen = style.pop("shorten_screen", None)
        arrowhead = style.pop("arrowhead", None)
        text = style.pop("text")
        text_left = style.pop("text_left", None)
        text_right = style.pop("text_right", None)

        if shorten is not None:
            cooa, coob = shorten_path([cooa, coob], shorten)

        (xa, ya), (xb, yb) = self._project_coos(
            [cooa, coob],
            style,
            zorder_delta=style.pop("zorder_delta", 0.0),
            zorder_aggregate=style.pop("zorder_aggregate", "mean"),
            project=project,
        )

        if shorten_screen is not None:
            (xa, ya), (xb, yb) = shorten_path(
                [(xa, ya), (xb, yb)], shorten_screen
            )

        if stretch is not None:
            # stretch around center
            center = (xa + xb) / 2, (ya + yb) / 2
            xa, xb = [center[0] + stretch * (x - center[0]) for x in (xa, xb)]
            ya, yb = [center[1] + stretch * (y - center[1]) for y in (ya, yb)]

        # from here on the coordinates are already in projected screen space
        cooa, coob = (xa, ya), (xb, yb)

        if arrowhead is not None and arrowhead is not False:
            if arrowhead is True:
                arrowhead = {}
            else:
                arrowhead = dict(arrowhead)
            self.arrowhead(
                cooa, coob, preset=(), **(style | arrowhead), project=False
            )

        style.setdefault("clip_on", False)
        line = mpl.lines.Line2D([xa, xb], [ya, yb], **style)
        self.ax.add_artist(line)

        if text:
            if isinstance(text, str):
                text = {"text": text}
            else:
                text = dict(text)

            # don't want to pass full style dict to text_between
            text.setdefault("zorder", style["zorder"] + 0.02)
            text.setdefault("preset", ())
            self.text_between(cooa, coob, project=False, **text)

        if text_left:
            if isinstance(text_left, str):
                text_left = {"text": text_left}
            else:
                text_left = dict(text_left)

            text_left.setdefault("zorder", style["zorder"] + 0.02)
            text_left.setdefault("preset", ())
            self.text_between(
                cooa, coob, center=0.0, project=False, **text_left
            )

        if text_right:
            if isinstance(text_right, str):
                text_right = {"text": text_right}
            else:
                text_right = dict(text_right)

            text_right.setdefault("zorder", style["zorder"] + 0.02)
            text_right.setdefault("preset", ())
            self.text_between(
                cooa, coob, center=1.0, project=False, **text_right
            )

        self._adjust_lims(xa, ya)
        self._adjust_lims(xb, yb)

    def line_offset(
        self,
        cooa,
        coob,
        offset,
        midlength=0.5,
        relative=True,
        preset=None,
        **kwargs,
    ):
        """Draw a line between two coordinates, but curving out by a given
        offset perpendicular to the line.

        Parameters
        ----------
        cooa, coob : tuple[int, int] or tuple[int, int, int]
            The 2D or 3D coordinates of the line endpoints. If 3D, the
            coordinates will be projected onto the 2D plane, and a z-order
            will be assigned from their depths.
        offset : float
            The offset of the curve from the line, as a fraction of the total
            line length. This is always processed in the 2D projected plane.
        midlength : float
            The length of the middle straight section, as a fraction of the
            total line length. Default is 0.5.
        smoothing : float, optional
            How much to round the two bends, from 0.0 for sharp corners to 1.0
            for the smoothest. Default is 0.5.
        arrowhead : bool or dict, optional
            Draw an arrowhead at the end of the line. Default is False. If a
            dict, it is passed as keyword arguments to the arrowhead method.
        text : str or dict, optional
            Add text at the middle of the straight section, rotated to follow
            it. If a dict, it is passed as keyword arguments to
            ``text_between``, with the text itself under ``"text"``.
        text_left, text_right : str or dict, optional
            Like ``text``, but placed at the start or end of the straight
            section.
        relative : bool, optional
            If ``True`` (the default), then ``offset`` is taken as a fraction
            of the line length, else in absolute units.
        shorten : float or tuple[float, float], optional
            Shorten each end of the curve by this distance, measured in the
            supplied coordinates before projection. If a tuple, the first value
            is the start shortening, the second the end shortening.
        shorten_screen : float or tuple[float, float], optional
            Shorten each end of the curve by this distance, measured on screen
            after projection, for example a marker's radius. Takes the same
            forms as ``shorten``.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "mean".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the line.
        kwargs
            Specific style options passed to ``bezier``.
        """
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("arrowhead", None)
        style.setdefault("text", None)
        arrowhead = style.pop("arrowhead")
        text = style.pop("text")
        text_left = style.pop("text_left", None)
        text_right = style.pop("text_right", None)
        shorten = style.pop("shorten", None)
        shorten_screen = style.pop("shorten_screen", None)
        smoothing = style.pop("smoothing", 0.5)

        if shorten is not None:
            # the screen distance each end moves when shortening the chord,
            # keeping the sign so negative values still extend
            try:
                start, end = shorten
            except TypeError:
                start = end = shorten
            sa, sb = shorten_path([cooa, coob], shorten)
            to_screen = self.project if project else tuple
            shorten = (
                copysign(distance(to_screen(sa), to_screen(cooa)), start),
                copysign(distance(to_screen(sb), to_screen(coob)), end),
            )

        cooa, coob = self._project_coos(
            [cooa, coob],
            style,
            zorder_delta=style.pop("zorder_delta", 0.0),
            zorder_aggregate=style.pop("zorder_aggregate", "mean"),
            project=project,
        )

        # from here on the coordinates are already in projected screen space
        forward, inverse = get_rotator_and_inverse(cooa, coob)
        R = forward(*coob)[0]

        if relative:
            offset *= R

        e = (1 - midlength) / 2 * R
        cooml = inverse(e, offset)
        coomr = inverse(R - e, offset)

        # in the rotated frame, each bend straddles its midlength point, with
        # its control point outwards and where it meets the middle inwards
        h = smoothing * (1 - midlength) ** 2 * R / 2
        # keep bends clear of the ends, and the control points outside them
        gap = smoothing * abs(offset)
        xma = min(max(e + h, gap), R / 2)
        xmb = max(min(R - e - h, R - gap), R / 2)
        xca = min(max(e - h, 0.0), xma)
        xcb = max(min(R - e + h, R), xmb)

        # each end rises towards its control point, or runs along the chord
        if offset == 0:
            legs = [(0.0, 0.0), (R, 0.0)]
        else:
            legs = [(0.0, 0.0), (xca, offset), (xcb, offset), (R, 0.0)]
        if shorten is not None:
            legs = shorten_path(legs, shorten)
        if shorten_screen is not None:
            legs = shorten_path(legs, shorten_screen)
        (x0, y0), (x1, y1) = legs[0], legs[-1]

        if offset == 0:
            # straight, so keep every point and label between the ends
            bezier_pts = [(x0 + (x1 - x0) * i / 9, 0.0) for i in range(10)]
            xma, xmb = max(xma, x0), min(xmb, x1)
        else:
            # each rise is a quadratic bezier, written as a cubic
            bezier_pts = [
                (x0, y0),
                (x0 + 2 / 3 * (xca - x0), y0 + 2 / 3 * (offset - y0)),
                (xma + 2 / 3 * (xca - xma), offset),
                (xma, offset),
                (xma + (xmb - xma) / 3, offset),
                (xmb - (xmb - xma) / 3, offset),
                (xmb, offset),
                (xmb + 2 / 3 * (xcb - xmb), offset),
                (x1 + 2 / 3 * (xcb - x1), y1 + 2 / 3 * (offset - y1)),
                (x1, y1),
            ]
        bezier_pts = [inverse(*pt) for pt in bezier_pts]

        # the ends of the straight middle section, for labels
        coosa = inverse(xma, offset)
        coosb = inverse(xmb, offset)

        if arrowhead is not None and arrowhead is not False:
            if arrowhead is True:
                arrowhead = {}
            else:
                arrowhead = dict(arrowhead)

            center = arrowhead.pop("center", 0.5)
            if cooml == coomr:
                # use the full span when the straight section has collapsed
                arrow_a = inverse(0, offset)
                arrow_b = inverse(R, offset)
                arrowhead["center"] = 0.5
            else:
                arrow_a, arrow_b = cooml, coomr
                # the same position on the full line, kept within the
                # straight section, but sized by the midlength span
                xc = min(max(center * R, xma), xmb)
                arrowhead["center"] = (xc - e) / (R - 2 * e)
            self.arrowhead(
                arrow_a,
                arrow_b,
                preset=(),
                **(style | arrowhead),
                project=False,
            )

        self.bezier(bezier_pts, preset=(), project=False, **style)

        if text:
            if isinstance(text, str):
                text = {"text": text}
            else:
                text = dict(text)
            # don't want to pass full style dict to text_between
            text.setdefault("zorder", style["zorder"])
            text.setdefault("preset", ())
            self.text_between(coosa, coosb, project=False, **text)

        if text_left:
            if isinstance(text_left, str):
                text_left = {"text": text_left}
            else:
                text_left = dict(text_left)

            text_left.setdefault("zorder", style["zorder"])
            text_left.setdefault("preset", ())
            self.text_between(
                coosa, coosb, center=0.0, project=False, **text_left
            )

        if text_right:
            if isinstance(text_right, str):
                text_right = {"text": text_right}
            else:
                text_right = dict(text_right)

            text_right.setdefault("zorder", style["zorder"])
            text_right.setdefault("preset", ())
            self.text_between(
                coosa, coosb, center=1.0, project=False, **text_right
            )

    def zigzag(
        self,
        cooa,
        coob,
        preset=None,
        **kwargs,
    ):
        """Draw a zig-zagging line between two coordinates.

        Parameters
        ----------
        cooa, coob : tuple[int, int] or tuple[int, int, int]
            The coordinates of the start and end of the line. If 3D, the
            coordinates will be projected onto the 2D plane, and a z-order
            will be assigned from their depths.
        width : float, optional
            The width of the zig-zagging. Default is to aim for 8 zig-zags.
        extend : float, optional
            Only start zig-zagging after this distance from the end-points.
        density : float, optional
            The density of the zig-zags, where 1.0 is the default density
            resulting in approximately 8 zig-zags along the line.
        shorten : float or tuple[float, float], optional
            Shorten the zigzag by this distance at each end, measured in the
            supplied coordinates before projection. If a tuple, the first value
            is the start shortening, the second the end shortening.
        shorten_screen : float or tuple[float, float], optional
            Shorten the zigzag by this distance at each end, measured on screen
            after projection, for example a marker's radius. Takes the same
            forms as ``shorten``.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "mean".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the line.
        kwargs
            Specific style options passed to ``Drawing.curve``.
        """
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)

        w = style.pop("width", "auto")
        extend = style.pop("extend", 0.0)
        density = style.pop("density", 1.0)
        shorten = style.pop("shorten", None)
        shorten_screen = style.pop("shorten_screen", None)
        style.setdefault("smoothing", 0.2)

        if shorten is not None:
            cooa, coob = shorten_path([cooa, coob], shorten)

        (xa, ya), (xb, yb) = self._project_coos(
            [cooa, coob],
            style,
            zorder_delta=style.pop("zorder_delta", 0.0),
            zorder_aggregate=style.pop("zorder_aggregate", "mean"),
            project=project,
        )

        if shorten_screen is not None:
            (xa, ya), (xb, yb) = shorten_path(
                [(xa, ya), (xb, yb)], shorten_screen
            )

        f, b = get_rotator_and_inverse((xa, ya), (xb, yb))
        R = f(xb, yb)[0]
        extend = min(extend, R / 2)
        Rz = R - 2 * extend

        if w == "auto":
            M = round(density * 20)
            wx = Rz / M
            wy = wx * density
        else:
            wy = w
            M = max(4, 4 * round(density * Rz / (4 * w)))
            wx = Rz / M

        pts = []
        if extend != 0.0:
            pts.append((0, 0))
        for i in range(M + 1):
            y = [0, +wy, 0, -wy][i % 4]
            pts.append((extend + i * wx, y))
        if extend != 0.0:
            pts.append((R, 0))

        # transform back to
        pts = [b(*pt) for pt in pts]

        self.curve(pts, preset=(), project=False, **style)

    def arrowhead(self, cooa, coob, preset=None, **kwargs):
        """Draw just a arrowhead on the line between ``cooa`` and ``coob``.

        Parameters
        ----------
        cooa, coob : tuple[int, int] or tuple[int, int, int]
            The coordinates of the start and end of the line. If 3D, the
            coordinates will be projected onto the 2D plane, and a z-order
            will be assigned from their depths.
        reverse : bool or "both", optional
            Reverse the direction by switching ``cooa`` and ``coob``. If
            ``"both"``, draw an arrowhead in both directions. Default is
            False.
        center : float, optional
            The position of the arrowhead along the line, where 0 is the start
            and 1 is the end. Default is 0.5.
        width : float, optional
            The width of the arrowhead. Default is 0.05.
        length : float, optional
            The length of the arrowhead. Default is 0.1.
        relative : bool or float, optional
            If True, the the `width` and `length` parameters are scaled as
            `total_line_length ** relative`.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "mean".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the arrowhead, including the above
            options.
        kwargs
            Specific style options passed to ``matplotlib.lines.Line2D``.
        """
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("color", self.drawcolor)
        style.setdefault("center", 0.5)
        style.setdefault("width", 0.05)
        style.setdefault("length", 0.1)
        style.setdefault("reverse", False)

        reverse = style.pop("reverse")
        if reverse == "both":
            self.arrowhead(cooa, coob, preset=(), project=project, **style)
        if reverse:
            cooa, coob = coob, cooa

        cooa, coob = self._project_coos(
            [cooa, coob],
            style,
            zorder_delta=style.pop("zorder_delta", 0.0),
            zorder_aggregate=style.pop("zorder_aggregate", "mean"),
            project=project,
        )

        forward, inverse = get_rotator_and_inverse(cooa, coob)
        rb = forward(*coob)

        center = style.pop("center")
        width = style.pop("width")
        length = style.pop("length")
        relative = style.pop("relative", 1.0)

        lab = rb[0]
        scale = lab**relative
        xc = center * lab
        arrow_x = xc - length * scale
        arrow_y = width * scale

        aa, ab, ac = [
            inverse(arrow_x, arrow_y),
            inverse(xc, 0),
            inverse(arrow_x, -arrow_y),
        ]

        style.setdefault("clip_on", False)
        line = mpl.lines.Line2D(*zip(*(aa, ab, ac)), **style)
        self.ax.add_artist(line)
        for x, y in [aa, ab, ac]:
            self._adjust_lims(x, y)

    def curve(self, coos, preset=None, **kwargs):
        """Draw a smooth line through the given coordinates.

        Parameters
        ----------
        coos : Sequence[tuple[int, int]] or Sequence[tuple[int, int, int]]
            The 2D or 3D coordinates of the line. If 3D, the coordinates will
            be projected onto the 2D plane, and a z-order will be assigned
            from their depths.
        smoothing : float, optional
            The amount of smoothing to apply to the curve. 0.0 is no smoothing,
            1.0 is maximum smoothing. Default is 0.5.
        shorten : float or tuple[float, float], optional
            Shorten the first and last segments by this distance, measured in
            the supplied coordinates before projection. A tuple gives separate
            distances for the start and end.
        shorten_screen : float or tuple[float, float], optional
            Shorten the first and last segments by this distance, measured on
            screen after projection, for example a marker's radius. Takes the
            same forms as ``shorten``.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "mean".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the curve.
        kwargs
            Specific style options passed to ``matplotlib.patches.PathPatch``.
        """
        from matplotlib.path import Path

        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        if "color" in style:
            # presume that edge color is being specified
            style.setdefault("edgecolor", style.pop("color"))
        style.setdefault("edgecolor", self.drawcolor)
        style.setdefault("fill", False)
        style.setdefault("capstyle", "round")
        style.setdefault("smoothing", 1 / 2)
        # match Line2D
        style.setdefault("linewidth", 1.5)
        smoothing = style.pop("smoothing")
        shorten = style.pop("shorten", None)
        shorten_screen = style.pop("shorten_screen", None)

        if shorten is not None:
            coos = shorten_path(coos, shorten)

        coos = self._project_coos(
            coos,
            style,
            project=project,
            zorder_delta=style.pop("zorder_delta", 0.0),
            zorder_aggregate=style.pop("zorder_aggregate", "mean"),
        )

        if shorten_screen is not None:
            coos = shorten_path(coos, shorten_screen)
        N = len(coos)

        if N <= 2 or smoothing == 0.0:
            path = coos
            moves = [Path.MOVETO] + [Path.LINETO] * (N - 1)
            control_pts = {}
        else:
            control_pts = {}
            for i in range(1, N - 1):
                control_pts[i, "l"], control_pts[i, "r"] = get_control_points(
                    coos[i - 1],
                    coos[i],
                    coos[i + 1],
                    spacing=smoothing / 2,
                )

            path = [coos[0], control_pts[1, "l"], coos[1]]
            moves = [Path.MOVETO, Path.CURVE3, Path.CURVE3]

            for i in range(1, N - 2):
                path.extend(
                    (control_pts[i, "r"], control_pts[i + 1, "l"], coos[i + 1])
                )
                moves.extend((Path.CURVE4, Path.CURVE4, Path.CURVE4))

            path.extend((control_pts[N - 2, "r"], coos[N - 1]))
            moves.extend((Path.CURVE3, Path.CURVE3))

        style.setdefault("clip_on", False)
        curve = mpl.patches.PathPatch(Path(path, moves), **style)
        self.ax.add_patch(curve)

        for coo in coos:
            self._adjust_lims(*coo)
        for coo in control_pts.values():
            self._adjust_lims(*coo)

    def shape(self, coos, preset=None, **kwargs):
        """Draw a closed shape with (sharp) corners at the given coordinates.

        Parameters
        ----------
        coos : sequence of coordinates
            The coordinates of the corners' of the shape.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "mean".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the shape.
        kwargs
            Specific style options passed to ``matplotlib.patches.PathPatch``.

        See Also
        --------
        Drawing.patch
        """
        from matplotlib.path import Path

        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        if "color" in style:
            style.setdefault("facecolor", style.pop("color"))
        style.setdefault("facecolor", self.shapecolor)
        style.setdefault("edgecolor", darken_color(style["facecolor"]))
        style.setdefault("linewidth", 1)
        style.setdefault("joinstyle", "round")

        coos = self._project_coos(
            coos,
            style,
            zorder_delta=style.pop("zorder_delta", 0.0),
            zorder_aggregate=style.pop("zorder_aggregate", "mean"),
            project=project,
        )

        path = [coos[0]]
        moves = [Path.MOVETO]
        for coo in coos[1:]:
            path.append(coo)
            moves.append(Path.LINETO)
        path.append(coos[0])
        moves.append(Path.CLOSEPOLY)

        style.setdefault("clip_on", False)
        curve = mpl.patches.PathPatch(Path(path, moves), **style)
        self.ax.add_patch(curve)

        for coo in coos:
            self._adjust_lims(*coo)

    def rectangle(self, cooa, coob, preset=None, **kwargs):
        """Draw a rectangle around the line from ``cooa`` to ``coob``, like a
        thick line with square ends. If the two points are the same, this is
        a square centered on them.

        Parameters
        ----------
        cooa, coob : tuple[float, float]
            The 2D coordinates of the two ends of the center line.
        radius : float, optional
            The distance from the center line to each side, including past
            each end. Default is 0.25.
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the rectangle.
        kwargs
            Specific style options passed to ``shape``.

        See Also
        --------
        Drawing.shape
        """
        if len(cooa) != 2 or len(coob) != 2:
            raise ValueError(
                "rectangle only supports 2D coordinates, project a 3D point "
                "first and pass project=False, or use shape with 3D corners."
            )

        style = parse_style_preset(self.presets, preset, **kwargs)
        radius = style.pop("radius", 0.25)

        # XXX: handle 3d?

        forward, inverse = get_rotator_and_inverse(cooa, coob)

        # rotate both onto y=0
        xa, _ = forward(*cooa)
        xb, _ = forward(*coob)
        points = [
            (xa - radius, -radius),
            (xa - radius, +radius),
            (xb + radius, +radius),
            (xb + radius, -radius),
        ]
        points = [inverse(*coo) for coo in points]
        self.shape(points, preset=(), **style)

    def patch(self, coos, preset=None, **kwargs):
        """Draw a closed smooth patch through given coordinates.

        Parameters
        ----------
        coos : sequence of coordinates
            The coordinates of the 'corners' of the patch, the outline is
            guaranteed to pass through these points.
        smoothing : float
            The smoothing factor, the higher the smoother. The default is
            0.5.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "min".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the patch.
        kwargs
            Specific style options passed to ``matplotlib.patches.PathPatch``.

        See Also
        --------
        Drawing.shape, Drawing.curve
        """
        from matplotlib.path import Path

        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("linestyle", ":")
        style.setdefault("edgecolor", (0.5, 0.5, 0.5, 0.75))
        style.setdefault("facecolor", (0.5, 0.5, 0.5, 0.25))
        style.setdefault("smoothing", 1 / 2)
        smoothing = style.pop("smoothing")

        coos = self._project_coos(
            coos,
            style,
            project=project,
            zorder_delta=style.pop("zorder_delta", -0.01),
            # default to min so the patch appears *just*
            # behind the elements its meant to highlight
            zorder_aggregate=style.pop("zorder_aggregate", "min"),
        )
        N = len(coos)

        control_pts = {}
        for i in range(N):
            control_pts[i, "l"], control_pts[i, "r"] = get_control_points(
                coos[(i - 1) % N],
                coos[i],
                coos[(i + 1) % N],
                spacing=smoothing / 2,
            )

        path = [coos[0]]
        moves = [Path.MOVETO]
        for ia in range(N):
            ib = (ia + 1) % N
            path.append(control_pts[ia, "r"])
            path.append(control_pts[ib, "l"])
            path.append(coos[ib])
            moves.append(Path.CURVE4)
            moves.append(Path.CURVE4)
            moves.append(Path.CURVE4)

        style.setdefault("clip_on", False)
        curve = mpl.patches.PathPatch(Path(path, moves), **style)
        self.ax.add_patch(curve)

        for coo in coos:
            self._adjust_lims(*coo)
        for coo in control_pts.values():
            self._adjust_lims(*coo)

    def patch_around(self, coos, *, preset=None, **kwargs):
        """Draw a patch around the given coordinates, by contructing a convex
        hull around the points, optionally including an extra uniform or per
        coordinate radius.

        Parameters
        ----------
        coos : sequence[tuple[int, int]] or sequence[tuple[int, int, int]]
            The coordinates of the points to draw the patch around. If 3D, the
            coordinates will be projected onto the 2D plane, and a z-order will
            be assigned based on *min* z-order of the endpoints.
        radius : float or sequence[float], optional
            The radius of the patch around each point. If a sequence, must be
            the same length as ``coos``. Default is 0.0.
        resolution : int, optional
            The number of points to use pad around each point. Default is 12.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "min".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the patch.
        kwargs
            Specific style options passed to ``matplotlib.patches.PathPatch``.
        """
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        radius = style.pop("radius", 0.0)
        resolution = style.pop("resolution", 12)

        if isinstance(radius, (int, float)):
            radius = [radius] * len(coos)

        coos = self._project_coos(
            coos,
            style,
            zorder_delta=style.pop("zorder_delta", -0.01),
            # default to min so the patch appears *just*
            # behind the elements its meant to highlight
            zorder_aggregate=style.pop("zorder_aggregate", "min"),
            project=project,
        )

        expanded_pts = []
        for coo, r in zip(coos, radius):
            if r == 0:
                expanded_pts.append(coo)
            else:
                expanded_pts.extend(gen_points_around(coo, r, resolution))

        if len(expanded_pts) <= 3:
            # need at least 3 points to make convex hull
            boundary_pts = expanded_pts
        else:
            hull_idx = convex_hull_2d(expanded_pts)
            boundary_pts = [expanded_pts[i] for i in hull_idx]

        self.patch(boundary_pts, preset=(), project=False, **style)

    def bezier(
        self,
        coos,
        preset=None,
        **kwargs,
    ):
        """Draw a bezier curve, explicitly supplying the sequence of
        coordinates and anchors like `[coo0, anchor0, anchor1, coo1, ...]`.

        Parameters
        ----------
        coos : sequence[tuple[int, int]] or sequence[tuple[int, int, int]]
            The coordinates of the points to draw the bezier curve around.
        shorten : float or tuple[float, float], optional
            Shorten the first and last anchor lines by this distance, measured
            in the supplied coordinates before projection. A tuple gives
            separate distances for the start and end.
        shorten_screen : float or tuple[float, float], optional
            Shorten the first and last anchor lines by this distance, measured
            on screen after projection, for example a marker's radius. Takes
            the same forms as ``shorten``.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "mean".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the bezier curve.
        kwargs
            Specific style options passed to ``matplotlib.patches.PathPatch``.
        """
        from matplotlib.path import Path

        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        if "color" in style:
            # presume that edge color is being specified
            style.setdefault("edgecolor", style.pop("color"))
        style.setdefault("edgecolor", self.drawcolor)
        style.setdefault("fill", False)
        style.setdefault("capstyle", "round")
        # match Line2D
        style.setdefault("linewidth", 1.5)
        shorten = style.pop("shorten", None)
        shorten_screen = style.pop("shorten_screen", None)

        if shorten is not None:
            coos = shorten_path(coos, shorten)

        coos = self._project_coos(
            coos,
            style,
            zorder_delta=style.pop("zorder_delta", 0.0),
            zorder_aggregate=style.pop("zorder_aggregate", "mean"),
            project=project,
        )

        if shorten_screen is not None:
            coos = shorten_path(coos, shorten_screen)

        N = len(coos)
        moves = [Path.MOVETO] + [Path.CURVE4] * (N - 1)
        style.setdefault("clip_on", False)
        curve = mpl.patches.PathPatch(Path(coos, moves), **style)
        self.ax.add_patch(curve)
        for coo in coos:
            self._adjust_lims(*coo)

    def cup(
        self,
        cooa,
        coob,
        extend=0.0,
        flatness=1.0,
        which="left",
        preset=None,
        **kwargs,
    ):
        """Draw a cup, a half ellipse bending out to the left of the line
        from ``cooa`` to ``coob``, for example to join a ket to its bra.

        Parameters
        ----------
        cooa, coob : tuple[float, float]
            The 2D coordinates of the cup's ends.
        extend : float, optional
            Move the arc this far out to the left, joining it to the ends with
            straight lines. Default is 0.0.
        flatness : float, optional
            How flat the cup is. Its depth is half its width divided by
            ``flatness``, so 1.0 gives a half circle and larger values a
            shallower cup. Default is 1.0.
        which : {"left", "right"}, optional
            The side to bend out to, looking from ``cooa`` to ``coob``.
            Default is ``"left"``.
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the cup.
        kwargs
            Specific style options passed to ``matplotlib.patches.Arc``.
            Use ``angle`` to rotate the arc by an additional angle in degrees.
        """
        from matplotlib.transforms import Affine2D

        if which == "right":
            cooa, coob = coob, cooa
        elif which != "left":
            raise ValueError(
                f"Unknown cup side {which!r}, expected 'left' or 'right'."
            )

        if len(cooa) != 2 or len(coob) != 2:
            raise ValueError(
                "cup only supports 2D coordinates, project 3D endpoints "
                "first and pass project=False."
            )

        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        if "color" in style:
            style.setdefault("edgecolor", style.pop("color"))
        style.setdefault("edgecolor", self.drawcolor)
        style.setdefault("linewidth", 1.5)
        zorder_delta = style.pop("zorder_delta", 0.0)
        style.setdefault("zorder", zorder_delta)

        # XXX: handle 3d

        xa, ya = cooa
        xb, yb = coob

        forward, backward = get_rotator_and_inverse(cooa, coob)
        diam = forward(*coob)[0]
        if extend == 0.0:
            ea = cooa
            eb = coob
            c0 = backward(diam / 2, 0)
        else:
            ea = backward(0, extend)
            eb = backward(diam, extend)
            c0 = backward(diam / 2, extend)
        cf = backward(diam / 2, diam / (2 * flatness) + extend)

        angle = degrees(atan2(yb - ya, xb - xa)) - 90
        angle += style.pop("angle", 0)

        transform = style.pop("transform", self.ax.transData)
        if project:
            dx, dy, _ = self._offset
            sx, sy = self._screen_offset
            arc_transform = (
                Affine2D()
                .translate(dx, dy)
                .scale(self._project_xscale, self._project_yscale)
                .translate(sx, sy)
            )
            full_transform = arc_transform + transform
        else:
            full_transform = transform

        style.setdefault("clip_on", False)
        # the ellipse's height lies along the chord, its width is the depth
        arc = mpl.patches.Arc(
            c0,
            diam / flatness,
            diam,
            angle=angle,
            theta1=90,
            theta2=270,
            transform=full_transform,
            **style,
        )

        if extend != 0.0:
            line_style = {
                "color": arc.get_edgecolor(),
                "linewidth": arc.get_linewidth(),
                "linestyle": arc.get_linestyle(),
                "alpha": arc.get_alpha(),
                "zorder": arc.get_zorder(),
                "transform": transform,
            }
            self.line(cooa, ea, preset=(), project=project, **line_style)
            self.line(coob, eb, preset=(), project=project, **line_style)

        self.ax.add_patch(arc)
        coos = self._project_coos(
            [cooa, coob, ea, eb, c0, cf], style, project=project
        )
        for coo in coos:
            self._adjust_lims(*coo)

    def patch_around_circles(
        self,
        cooa,
        ra,
        coob,
        rb,
        padding=0.2,
        pinch=True,
        preset=None,
        **kwargs,
    ):
        """Draw a smooth patch around two circles.

        Parameters
        ----------
        cooa : tuple[int, int] or tuple[int, int, int]
            The coordinates of the center of the first circle. If 3D, the
            coordinates will be projected onto the 2D plane, and a z-order
            will be assigned from their depths.
        ra : int
            The radius of the first circle.
        coob : tuple[int, int] or tuple[int, int, int]
            The coordinates of the center of the second circle. If 3D, the
            coordinates will be projected onto the 2D plane, and a z-order
            will be assigned from their depths.
        rb : int
            The radius of the second circle.
        padding : float, optional
            The amount of padding to add around the circles. Default is 0.2.
        pinch : bool or float, optional
            If or how much to pinch the patch in between the circles.
            Default is to match the padding.
        zorder_aggregate : {"mean", "min", "max"} or callable, optional
            Combine the 3D point depths into one z-order. A callable takes
            an iterator of depths and returns a number. Default is "min".
        project : bool, optional
            Apply translation, projection and scaling. Set to False if the
            coordinates are already in screen space. Default is True.
        preset : str, optional
            A preset style to use for the patch.
        kwargs
            Specific style options passed to ``matplotlib.patches.PathPatch``.

        See Also
        --------
        Drawing.patch
        """
        project = kwargs.pop("project", True)

        style = parse_style_preset(self.presets, preset, **kwargs)
        style.setdefault("smoothing", 1.0)

        if pinch is True:
            pinch = 1 - padding

        cooa, coob = self._project_coos(
            [cooa, coob],
            style,
            zorder_delta=style.pop("zorder_delta", -0.01),
            zorder_aggregate=style.pop("zorder_aggregate", "min"),
            project=project,
        )

        forward, inverse = get_rotator_and_inverse(cooa, coob)
        xb = forward(*coob)[0]
        rl = (1 + padding) * ra
        rr = (1 + padding) * rb
        rcoos = [
            # left loop
            (0, -rl),
            (-rl * 2**-0.5, -rl * 2**-0.5),
            (-rl, 0),
            (-rl * 2**-0.5, +rl * 2**-0.5),
            (0, +rl),
            # above pinch point
            (xb / 2, (1 - float(pinch)) * (ra + rb)),
            # right loop
            (xb, +rr),
            (xb + rr * 2**-0.5, +rr * 2**-0.5),
            (xb + rr, 0),
            (xb + rr * 2**-0.5, -rr * 2**-0.5),
            (xb, -rr),
            # below pinch point
            (xb / 2, (float(pinch) - 1) * (ra + rb)),
        ]

        pcoos = [inverse(*rcoo) for rcoo in rcoos]
        self.patch(pcoos, preset=(), project=False, **style)

    def grid(
        self,
        color=(0, 0.5, 0.7),
        alpha=0.2,
        zorder=-100,
        subdivisions=(1 / 4, 2 / 4, 3 / 4),
        margin=0.5,
        overextend=0.0,
        ticklabels=True,
    ):
        """Draw a grid to help place elements.

        Call this after drawing to fit the grid to the drawing.

        Parameters
        ----------
        color : color, optional
            The color of the grid lines and labels.
        alpha : float, optional
            The opacity of the grid lines and labels. Default is 0.2.
        zorder : float, optional
            The z-order of the grid. Default is -100, behind everything.
        subdivisions : sequence[float], optional
            Positions of thinner lines between each pair of integer lines, as
            fractions of the spacing. Default is quarters.
        margin : float, optional
            How far past the current bounds to extend the grid. Default is
            0.5.
        overextend : float, optional
            Extend each grid line this much further past the outermost lines.
            Default is 0.0.
        ticklabels : bool, optional
            Label the integer lines with their coordinates. Default is True.

        See Also
        --------
        Drawing.grid3d
        """
        if self._xmin is None:
            # nothing has been plotted yet
            xmin, xmax = (-1, 1)
            ymin, ymax = (-1, 1)
        else:
            xmin = self._xmin - margin
            xmax = self._xmax + margin
            ymin = self._ymin - margin
            ymax = self._ymax + margin

        gxmin = floor(xmin)
        gxmax = ceil(xmax)
        gymin = floor(ymin)
        gymax = ceil(ymax)

        ximin = float("inf")
        ximax = float("-inf")
        yimin = float("inf")
        yimax = float("-inf")

        # bounds are already in screen coordinates, so skip projection and presets
        style = {
            "color": color,
            "alpha": alpha,
            "zorder": zorder,
            "preset": (),
            "project": False,
        }

        for xi in range(gxmin - 1, gxmax + 2):
            if xmin <= xi <= xmax:
                ximin = min(ximin, xi)
                ximax = max(ximax, xi)

                if ticklabels:
                    self.text((xi, ymin - 0.25), f"{xi}", va="top", **style)
                self.line(
                    (xi, ymin - overextend),
                    (xi, ymax + overextend),
                    linewidth=0.5,
                    **style,
                )

            for s in subdivisions:
                if xmin <= xi + s <= xmax:
                    ximin = min(ximin, xi + s)
                    ximax = max(ximax, xi + s)
                    # draw subdivision lines
                    self.line(
                        (xi + s, ymin - overextend),
                        (xi + s, ymax + overextend),
                        linewidth=0.25,
                        **style,
                    )

        for yi in range(gymin - 1, gymax + 2):
            if ymin <= yi <= ymax:
                yimin = min(yimin, yi)
                yimax = max(yimax, yi)

                if ticklabels:
                    self.text((xmin - 0.25, yi), f"{yi}", ha="right", **style)
                self.line(
                    (xmin - overextend, yi),
                    (xmax + overextend, yi),
                    linewidth=0.5,
                    **style,
                )

            for s in subdivisions:
                if ymin <= yi + s <= ymax:
                    yimin = min(yimin, yi + s)
                    yimax = max(yimax, yi + s)
                    self.line(
                        (xmin - overextend, yi + s),
                        (xmax + overextend, yi + s),
                        linewidth=0.25,
                        **style,
                    )

        if ticklabels:
            self.text((ximax + 0.3, yimin), "x", ha="left", **style)
            self.text((ximin, yimax + 0.3), "y", va="bottom", **style)

    def grid3d(
        self,
        color=(0, 0.7, 0.8),
        alpha=0.3,
        zorder_delta=-1000,
        subdivisions=(1 / 4, 2 / 4, 3 / 4),
        margin=0.5,
        ticklabels=True,
    ):
        """Draw a 3D grid on the three back walls of everything drawn in 3D
        so far, to help place elements. Call it after drawing.

        Parameters
        ----------
        color : color, optional
            The color of the grid lines and labels.
        alpha : float, optional
            The opacity of the grid lines and labels. Default is 0.3.
        zorder_delta : float, optional
            Added to each grid line's depth z-order. Default is -1000, behind
            everything.
        subdivisions : sequence[float], optional
            Positions of thinner lines between each pair of integer lines, as
            fractions of the spacing. Default is quarters.
        margin : float, optional
            How far past the current 3D bounds to extend the grid, before
            rounding out to whole numbers. Default is 0.5.
        ticklabels : bool, optional
            Label the integer lines with their coordinates. Default is True.

        See Also
        --------
        Drawing.grid
        """
        style = {
            "color": color,
            "alpha": alpha,
            "zorder_delta": zorder_delta,
            "preset": (),
        }

        if self._3d_xmin is None:
            warnings.warn(
                "3D limits are not set, defaulting to (0, 1) for all axes."
            )
            xmin, xmax = 0, 1
            ymin, ymax = 0, 1
            zmin, zmax = 0, 1
        else:
            xmin = floor(self._3d_xmin - margin)
            xmax = ceil(self._3d_xmax + margin)
            ymin = floor(self._3d_ymin - margin)
            ymax = ceil(self._3d_ymax + margin)
            zmin = floor(self._3d_zmin - margin)
            zmax = ceil(self._3d_zmax + margin)

        # determine which plane sides face away from the viewer
        # -> back wall = lower z-order = drawn behind
        zx = self._coo_to_zorder(1, 0, 0)
        zy = self._coo_to_zorder(0, 1, 0)
        zz = self._coo_to_zorder(0, 0, 1)

        xback = xmin if zx >= 0 else xmax
        yback = ymin if zy >= 0 else ymax
        zback = zmin if zz >= 0 else zmax

        # opposite (viewer-facing) sides for tick label placement
        xopp = xmax if xback == xmin else xmin
        yopp = ymax if yback == ymin else ymin

        # tick label offsets (pointing outward from bounding box)
        xopp_off = 0.5 if xopp == xmax else -0.5
        yopp_off = 0.5 if yopp == ymax else -0.5
        yback_off = 0.5 if yback == ymax else -0.5

        # _3d_* bounds already include _offset, so clear it while drawing grid
        saved_offset = self._offset
        self._offset = (0, 0, 0)
        try:
            # --- x = xback face (yz grid) ---
            plane = xback
            for j in range(ymin, ymax):
                self.line(
                    (plane, j, zmin),
                    (plane, j, zmax),
                    linewidth=0.5,
                    **style,
                )
                for s in subdivisions:
                    self.line(
                        (plane, j + s, zmin),
                        (plane, j + s, zmax),
                        linewidth=0.25,
                        **style,
                    )
            for k in range(zmin, zmax + 1):
                self.line(
                    (plane, ymin, k),
                    (plane, ymax, k),
                    linewidth=0.5,
                    **style,
                )
                if k < zmax:
                    for s in subdivisions:
                        self.line(
                            (plane, ymin, k + s),
                            (plane, ymax, k + s),
                            linewidth=0.25,
                            **style,
                        )

            # --- y = yback face (xz grid) ---
            plane = yback
            for i in range(xmin, xmax + 1):
                self.line(
                    (i, plane, zmin),
                    (i, plane, zmax),
                    linewidth=0.5,
                    **style,
                )
                if i < xmax:
                    for s in subdivisions:
                        self.line(
                            (i + s, plane, zmin),
                            (i + s, plane, zmax),
                            linewidth=0.25,
                            **style,
                        )
            for k in range(zmin, zmax + 1):
                self.line(
                    (xmin, plane, k),
                    (xmax, plane, k),
                    linewidth=0.5,
                    **style,
                )
                if k < zmax:
                    for s in subdivisions:
                        self.line(
                            (xmin, plane, k + s),
                            (xmax, plane, k + s),
                            linewidth=0.25,
                            **style,
                        )

            # --- z = zback face (xy grid) ---
            plane = zback
            for i in range(xmin, xmax + 1):
                if i != xback:
                    # skip edge shared with x-plane
                    self.line(
                        (i, ymin, plane),
                        (i, ymax, plane),
                        linewidth=0.5,
                        **style,
                    )
                if i < xmax:
                    for s in subdivisions:
                        self.line(
                            (i + s, ymin, plane),
                            (i + s, ymax, plane),
                            linewidth=0.25,
                            **style,
                        )
            for j in range(ymin, ymax):
                self.line(
                    (xmin, j, plane),
                    (xmax, j, plane),
                    linewidth=0.5,
                    **style,
                )
                for s in subdivisions:
                    self.line(
                        (xmin, j + s, plane),
                        (xmax, j + s, plane),
                        linewidth=0.25,
                        **style,
                    )

            if ticklabels:
                # normalize angles so text is always readable
                x_rot, x_flip = _readable_angle(self._axis_angle(0))
                y_rot, y_flip = _readable_angle(self._axis_angle(1))
                z_rot, z_flip = _readable_angle(self._axis_angle(2))
                x_arrow_str = (
                    "$\\leftarrow x$" if x_flip else "$x \\rightarrow$"
                )
                y_arrow_str = (
                    "$\\leftarrow y$" if y_flip else "$y \\rightarrow$"
                )
                z_arrow_str = (
                    "$\\leftarrow z$" if z_flip else "$z \\rightarrow$"
                )

                # extend z axis label outward so it sits at the top of the
                # z tick column in screen space (which end of the z range is
                # "above" depends on the projection)
                _, oy = self._3d_project(0, 0, 0)
                _, zy = self._3d_project(0, 0, 1)
                z_top = zmax + 1 if (zy - oy) >= 0 else zmin - 1

                for i in range(xmin, xmax + 1):
                    self.text(
                        (i, yopp + yopp_off, zback),
                        f"{i}",
                        rotation=x_rot,
                        **style,
                    )
                for j in range(ymin, ymax + 1):
                    self.text(
                        (xopp + xopp_off, j, zback),
                        f"{j}",
                        rotation=y_rot,
                        **style,
                    )
                for k in range(zmin, zmax + 1):
                    self.text(
                        (xopp, yback + yback_off, k),
                        f"{k}",
                        rotation=z_rot,
                        **style,
                    )

                self.text(
                    (xmax + 1, yopp + yopp_off, zback),
                    x_arrow_str,
                    rotation=x_rot,
                    **style,
                )
                self.text(
                    (xopp + xopp_off, ymax + 1, zback),
                    y_arrow_str,
                    rotation=y_rot,
                    **style,
                )
                self.text(
                    (xopp, yback + yback_off, z_top),
                    z_arrow_str,
                    rotation=z_rot,
                    **style,
                )
        finally:
            self._offset = saved_offset

    def scale_figsize(self, scale=1.0):
        """Scale this figure's size according to the plot limits, so that one
        unit in the drawing corresponds to `scale` inches in the figure. Note
        this should be called after all drawing including `.grid()` calls.
        """
        if self._xmin is None:
            # nothing has been plotted yet
            return
        xrange = scale * abs(self._xmax - self._xmin)
        yrange = scale * abs(self._ymax - self._ymin)
        self.fig.set_size_inches(xrange, yrange)

    def savefig(self, fname, dpi=300, bbox_inches="tight", **kwargs):
        """Save this drawing to a file, using matplotlib's savefig and some
        nicer defaults.

        Parameters
        ----------
        fname : str
            The filename to save to.
        dpi : int, optional
            The DPI to use. Default is 300.
        bbox_inches : str or Bbox, optional
            The bbox_inches parameter to pass to matplotlib's savefig.
            Default is 'tight'.
        kwargs
            Other options passed to ``matplotlib.figure.Figure.savefig``, such
            as ``transparent`` or ``pad_inches``.
        """
        self.fig.savefig(fname, dpi=dpi, bbox_inches=bbox_inches, **kwargs)


def parse_style_preset(presets, preset, **kwargs):
    """Parse a one or more style presets plus manual kwargs.

    Parameters
    ----------
    presets : dict
        The dictionary of presets.
    preset : str or sequence of str
        The name of the preset(s) to use. If multiple, later presets take
        precedence.
    kwargs
        Any additional manual keyword arguments are added to the style and
        override the presets.

    Returns
    -------
    style : dict
    """
    if (preset is None) or isinstance(preset, str):
        preset = (preset,)

    style = {}
    for p in preset:
        if p not in presets:
            warnings.warn(f"Drawing has no preset '{p}' yet.")
        else:
            style.update(presets[p])
    style.update(kwargs)
    return style


def simple_scale(i, j, xscale=1, yscale=1):
    return i * xscale, j * yscale


def axonometric_project(
    i,
    j,
    k,
    a=15,
    b=120,
    xscale=1,
    yscale=1,
    zscale=1,
):
    """Project the 3D location ``(i, j, k)`` onto the 2D plane, using
    the axonometric projection with the given angles ``a`` and ``b``.

    Both angles are measured counterclockwise from the horizontal
    (3 o'clock direction), following the standard math convention.
    The z-axis always points straight up.

    Parameters
    ----------
    i, j, k : float
        The 3D coordinates of the point to project.
    a, b : float
        The angles of the x and y axes respectively, measured
        counterclockwise from horizontal, in degrees.
    xscale, yscale, zscale : float
        The scaling factor for the x, y and z axes. If negative, the axis
        is flipped.

    Returns
    -------
    x, y : float
        The 2D coordinates of the projected point.
    """
    i *= xscale
    j *= yscale
    k *= zscale
    a_rad = pi * a / 180
    b_rad = pi * b / 180
    return (
        i * cos(a_rad) + j * cos(b_rad),
        i * sin(a_rad) + j * sin(b_rad) + k,
    )


def coo_to_zorder(i, j, k, a=15, b=120, xscale=1, yscale=1, zscale=1):
    """Given the coordinates of a point in 3D space, return a z-order value
    that can be used to draw it on top of other elements in the diagram.

    The depth direction is the null space of the axonometric projection
    matrix: ``(cos(b), -cos(a), sin(b-a))``, with axis flipping from
    the sign of the scale factors.
    """
    a_rad = pi * a / 180
    b_rad = pi * b / 180
    return (
        +i * (xscale / abs(xscale)) * cos(b_rad)
        - j * (yscale / abs(yscale)) * cos(a_rad)
        + k * (zscale / abs(zscale)) * sin(b_rad - a_rad)
    )


def orthographic_project(
    i,
    j,
    k,
    azimuth=20,
    elevation=40,
    xscale=1,
    yscale=1,
    zscale=1,
):
    """Project the 3D location ``(i, j, k)`` onto the 2D plane using an
    orthographic projection (camera at infinity, no perspective distortion)
    with the given camera ``azimuth`` and ``elevation``.

    The camera convention is:

    - ``azimuth=0`` means looking along the +y direction, so the y-axis
      extends "into the page" (y=1 is behind y=0).
    - Increasing ``azimuth`` rotates the camera clockwise when viewed
      from above.
    - ``elevation=0`` is a horizontal (side-on) view, ``elevation=90``
      is directly above. ``(0, 90)`` gives an exact top-down view with
      x to the right and y up.

    Parameters
    ----------
    i, j, k : float
        The 3D coordinates of the point to project.
    azimuth : float
        Horizontal camera angle in degrees.
    elevation : float
        Vertical camera angle above the horizontal, in degrees.
    xscale, yscale, zscale : float
        Scaling factors for each axis. If negative, the axis is flipped.

    Returns
    -------
    x, y : float
        The 2D screen coordinates of the projected point.
    """
    i *= xscale
    j *= yscale
    k *= zscale
    az = pi * azimuth / 180
    el = pi * elevation / 180
    # camera position ∝ (-sin(az)*cos(el), -cos(az)*cos(el), sin(el))
    # screen right = (cos(az), -sin(az), 0)
    # screen up = (sin(el)*sin(az), sin(el)*cos(az), cos(el))
    x = i * cos(az) - j * sin(az)
    y = i * sin(el) * sin(az) + j * sin(el) * cos(az) + k * cos(el)
    return x, y


def orthographic_zorder(
    i,
    j,
    k,
    azimuth=20,
    elevation=40,
    xscale=1,
    yscale=1,
    zscale=1,
):
    """Compute z-order (depth) for orthographic projection by projecting
    onto the camera view direction. Higher values are closer to the
    camera and should be drawn on top.
    """
    i *= xscale
    j *= yscale
    k *= zscale
    az = pi * azimuth / 180
    el = pi * elevation / 180
    # depth toward camera = dot(point, cam_dir), where
    # cam_dir = (-sin(az)*cos(el), -cos(az)*cos(el), sin(el))
    return -i * sin(az) * cos(el) - j * cos(az) * cos(el) + k * sin(el)


# colorblind palettes by Okabe & Ito (https://jfly.uni-koeln.de/color/)

_COLORS_DEFAULT = {
    "blue": "#56B4E9",  # light blue
    "orange": "#E69F00",  # orange
    "green": "#009E73",  # green
    "red": "#D55E00",  # red
    "yellow": "#F0E442",  # yellow
    "pink": "#CC79A7",  # pink
    "bluedark": "#0072B2",  # dark blue
}


# matrices from the CSS Color 4 sample code, at full float64 precision, so
# each forward and inverse pair round trips exactly
# https://drafts.csswg.org/css-color-4/conversions.js
_LINEAR_SRGB_TO_XYZ = (
    (506752 / 1228815, 87881 / 245763, 12673 / 70218),
    (87098 / 409605, 175762 / 245763, 12673 / 175545),
    (7918 / 409605, 87881 / 737289, 1001167 / 1053270),
)
_XYZ_TO_LINEAR_SRGB = (
    (12831 / 3959, -329 / 214, -1974 / 3959),
    (-851781 / 878810, 1648619 / 878810, 36519 / 878810),
    (705 / 12673, -2585 / 12673, 705 / 667),
)
_XYZ_TO_LMS = (
    (0.8190224379967030, 0.3619062600528904, -0.1288737815209879),
    (0.0329836539323885, 0.9292868615863434, 0.0361446663506424),
    (0.0481771893596242, 0.2642395317527308, 0.6335478284694309),
)
_LMS_TO_XYZ = (
    (1.2268798758459243, -0.5578149944602171, 0.2813910456659647),
    (-0.0405757452148008, 1.1122868032803170, -0.0717110580655164),
    (-0.0763729366746601, -0.4214933324022432, 1.5869240198367816),
)
_LMS_TO_OKLAB = (
    (0.2104542683093140, 0.7936177747023054, -0.0040720430116193),
    (1.9779985324311684, -2.4285922420485799, 0.4505937096174110),
    (0.0259040424655478, 0.7827717124575296, -0.8086757549230774),
)
_OKLAB_TO_LMS = (
    (1.0000000000000000, 0.3963377773761749, 0.2158037573099136),
    (1.0000000000000000, -0.1055613458156586, -0.0638541728258133),
    (1.0000000000000000, -0.0894841775298119, -1.2914855480194092),
)


def _matvec(m, v):
    """Multiply a 3x3 matrix by a 3-vector, both as tuples."""
    x, y, z = v
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z,
        m[1][0] * x + m[1][1] * y + m[1][2] * z,
        m[2][0] * x + m[2][1] * y + m[2][2] * z,
    )


# combine the xyz steps once as A @ B, built column by column, so each
# conversion is two matrix products
_LINEAR_SRGB_TO_LMS = tuple(
    zip(*(_matvec(_XYZ_TO_LMS, col) for col in zip(*_LINEAR_SRGB_TO_XYZ)))
)
_LMS_TO_LINEAR_SRGB = tuple(
    zip(*(_matvec(_XYZ_TO_LINEAR_SRGB, col) for col in zip(*_LMS_TO_XYZ)))
)


def _oklab_to_linear_rgb(l, a, b):
    """Convert OKLab coordinates to linear RGB."""
    lms = _matvec(_OKLAB_TO_LMS, (l, a, b))
    return _matvec(_LMS_TO_LINEAR_SRGB, tuple(c**3 for c in lms))


def _linear_rgb_to_oklab(linear_rgb):
    """Convert linear RGB to OKLab ``(l, a, b)``."""
    lms = _matvec(_LINEAR_SRGB_TO_LMS, linear_rgb)
    return _matvec(_LMS_TO_OKLAB, tuple(cbrt(c) for c in lms))


def _oklch_to_linear_rgb(l, c, h):
    """Convert OKLCH coordinates to linear RGB.

    Hue is in ``[0, 1]``. The result can be outside the sRGB gamut.
    """
    return _oklab_to_linear_rgb(
        l, c * cos(2.0 * pi * h), c * sin(2.0 * pi * h)
    )


_GAMUT_TOLERANCE = 1e-12


def _is_in_srgb_gamut(linear_rgb):
    """Return True if all linear RGB channels are in ``[0, 1]``."""
    return all(
        -_GAMUT_TOLERANCE <= channel <= 1.0 + _GAMUT_TOLERANCE
        for channel in linear_rgb
    )


def _max_srgb_chroma(l, h, c_max=0.4, iterations=32):
    """Find the largest in-gamut OKLCH chroma up to ``c_max``."""
    if _is_in_srgb_gamut(_oklch_to_linear_rgb(l, c_max, h)):
        return c_max
    c_min = 0.0
    for _ in range(iterations):
        c_mid = (c_min + c_max) / 2.0
        if _is_in_srgb_gamut(_oklch_to_linear_rgb(l, c_mid, h)):
            c_min = c_mid
        else:
            c_max = c_mid
    return c_min


def _srgb_cusp(h, iterations=40):
    """Find the most chromatic sRGB color for hue ``h``.

    Return its OKLCH lightness and chroma.
    """
    # channel signs depend only on the chroma-to-lightness ratio
    ratio_min = 0.0
    ratio_max = 2.0
    for _ in range(iterations):
        ratio_mid = (ratio_min + ratio_max) / 2.0
        if all(x >= 0.0 for x in _oklch_to_linear_rgb(1.0, ratio_mid, h)):
            ratio_min = ratio_mid
        else:
            ratio_max = ratio_mid

    # scale lightness until the largest channel is 1
    linear_rgb = _oklch_to_linear_rgb(1.0, ratio_min, h)
    lightness = max(linear_rgb) ** (-1.0 / 3.0)
    return lightness, ratio_min * lightness


def _srgb_encode(linear_rgb):
    """Convert linear RGB to sRGB and clip each channel to ``[0, 1]``."""
    channels = []
    for channel in linear_rgb:
        channel = min(max(channel, 0.0), 1.0)
        if channel <= 0.0031308:
            channels.append(float(12.92 * channel))
        else:
            channels.append(float(1.055 * channel ** (1.0 / 2.4) - 0.055))
    return tuple(channels)


def _srgb_decode(srgb):
    """Convert sRGB channels in ``[0, 1]`` to linear RGB."""
    channels = []
    for channel in srgb:
        channel = min(max(float(channel), 0.0), 1.0)
        if channel <= 0.04045:
            channels.append(channel / 12.92)
        else:
            channels.append(((channel + 0.055) / 1.055) ** 2.4)
    return tuple(channels)


def _oklab_to_srgb_gamut(l, a, b, gamut="reduce", stacklevel=3):
    """Convert OKLab ``(l, a, b)`` to sRGB with gamut handling."""
    linear_rgb = _oklab_to_linear_rgb(l, a, b)
    if not _is_in_srgb_gamut(linear_rgb):
        if gamut == "clip":
            warnings.warn(
                "OKLCH color is outside the sRGB gamut and was clipped",
                UserWarning,
                stacklevel=stacklevel,
            )
        elif gamut == "reduce":
            c = hypot(a, b)
            h = (atan2(b, a) / (2.0 * pi)) % 1.0
            linear_rgb = _oklch_to_linear_rgb(
                l, _max_srgb_chroma(l, h, c_max=c, iterations=24), h
            )
        else:
            raise ValueError("OKLCH color is outside the sRGB gamut")
    return _srgb_encode(linear_rgb)


def color_oklch(l, c, h, gamut="clip", alpha=1.0):
    """Convert a normalized OKLCH color to sRGB.

    Parameters
    ----------
    l : float
        Lightness normalized to the inclusive interval ``[0, 1]``.
    c : float
        Chroma normalized to the inclusive interval ``[0, 1]``. The native
        OKLCH chroma used for conversion is ``0.4 * c``, following the CSS
        percentage reference scale.
    h : float
        Hue normalized to the inclusive interval ``[0, 1]``, corresponding to
        an angle from 0 through 360 degrees. Thus, 0 and 1 specify the same
        hue. For orientation, approximate hues include red at 0.08 (29
        degrees), yellow at 0.31 (110 degrees), green at 0.40 (143 degrees),
        and blue at 0.73 (264 degrees).
    gamut : {"clip", "reduce", "raise"}, optional
        How to handle colors outside the sRGB gamut. ``"clip"`` clips the
        linear RGB channels and emits a :class:`UserWarning`. ``"reduce"``
        preserves lightness and hue while reducing chroma to the largest
        in-gamut value. ``"raise"`` raises a :class:`ValueError`. Default is
        ``"clip"``.
    alpha : float, optional
        Alpha channel in ``[0, 1]``. Default, or ``None``, is 1.0.

    Returns
    -------
    color : tuple[float, float, float, float]
        A Matplotlib-compatible RGBA color with channels in ``[0, 1]``.

    Raises
    ------
    ValueError
        If ``l``, ``c``, ``h`` or ``alpha`` is outside ``[0, 1]``, or if
        ``gamut`` is not a supported mode. Also raised for an out-of-gamut
        color when ``gamut="raise"``.

    Warns
    -----
    UserWarning
        If the color is outside the sRGB gamut and ``gamut="clip"``.

    See Also
    --------
    color_okhsl, color_okhsv
    """
    alpha = 1.0 if alpha is None else alpha
    for name, value in (("l", l), ("c", c), ("h", h), ("alpha", alpha)):
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"{name} must be in the interval [0, 1]")

    if gamut not in {"clip", "reduce", "raise"}:
        raise ValueError("gamut must be 'clip', 'reduce', or 'raise'")

    l = float(l)
    c = 0.4 * float(c)
    h = float(h) % 1.0

    rgb = _oklab_to_srgb_gamut(
        l, c * cos(2.0 * pi * h), c * sin(2.0 * pi * h), gamut=gamut
    )
    return (*rgb, float(alpha))


def color_okhsl(h, s, l, alpha=1.0):
    """Convert normalized OKHSL coordinates to sRGB.

    This is the primary color picker in robodraw: specify the hue ``h`` and
    perceptual lightness ``l``, and ``s`` selects that fraction of the maximum
    in-gamut saturation available at that hue and lightness. All valid inputs
    produce a color inside the sRGB gamut.

    Parameters
    ----------
    h : float
        Hue in ``[0, 1]``. Values 0 and 1 give the same hue.
        Approximate values are red at 0.08, yellow at 0.31, green at 0.40,
        and blue at 0.73.
    s : float
        Saturation in ``[0, 1]``. This is the fraction of the maximum sRGB
        chroma for the specified lightness and hue. A value of 0 gives gray.
    l : float
        OKLCH lightness in ``[0, 1]``. A value of 0 gives black. A value of 1
        gives white.
    alpha : float, optional
        Alpha channel in ``[0, 1]``. Default, or ``None``, is 1.0.

    Returns
    -------
    color : tuple[float, float, float, float]
        RGBA channels in ``[0, 1]``, suitable for Matplotlib.

    Raises
    ------
    ValueError
        If ``h``, ``s``, ``l`` or ``alpha`` is outside ``[0, 1]``.

    See Also
    --------
    color_okhsv, color_oklch

    Notes
    -----
    This function does not implement the CSS ``okhsl`` color space. CSS uses
    an approximate gamut boundary and a different lightness scale for dark
    colors.
    """
    alpha = 1.0 if alpha is None else alpha
    for name, value in (("h", h), ("s", s), ("l", l), ("alpha", alpha)):
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"{name} must be in the interval [0, 1]")

    h = float(h) % 1.0
    l = float(l)
    c = float(s) * _max_srgb_chroma(l, h)

    return (*_srgb_encode(_oklch_to_linear_rgb(l, c, h)), float(alpha))


def color_okhsv(h, s, v, alpha=1.0):
    """Convert normalized OKHSV coordinates to sRGB. As a color picker, roughly
    speaking, this function prioritizes colorfulness over uniform lightness.

    Parameters
    ----------
    h : float
        Hue in ``[0, 1]``. Values 0 and 1 give the same hue.
        Approximate values are red at 0.08, yellow at 0.31, green at 0.40,
        and blue at 0.73.
    s : float
        Saturation in ``[0, 1]``. At ``v=1``, 0 gives white. A value of 1
        gives the most chromatic sRGB color for the specified hue.
    v : float
        Value in ``[0, 1]``. This scales the color toward black. A value of 0
        gives black.
    alpha : float, optional
        Alpha channel in ``[0, 1]``. Default, or ``None``, is 1.0.

    Returns
    -------
    color : tuple[float, float, float, float]
        RGBA channels in ``[0, 1]``, suitable for Matplotlib.

    Raises
    ------
    ValueError
        If ``h``, ``s``, ``v`` or ``alpha`` is outside ``[0, 1]``.

    See Also
    --------
    color_okhsl, color_oklch

    Notes
    -----
    At a fixed value, lightness changes with hue. Yellow hues are generally
    lighter than blue hues. Use :func:`color_okhsl` to keep lightness fixed.

    The conversion models the sRGB gamut as a triangle between black, white,
    and the most chromatic color for the hue. The boundary near black is
    exact. Near white, the model can exceed the gamut by a few percent. The
    function then reduces chroma.
    """
    alpha = 1.0 if alpha is None else alpha
    for name, value in (("h", h), ("s", s), ("v", v), ("alpha", alpha)):
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"{name} must be in the interval [0, 1]")

    h = float(h) % 1.0
    s = float(s)
    v = float(v)

    cusp_lightness, cusp_chroma = _srgb_cusp(h)
    # interpolate white to cusp, then scale toward black
    l = v * (1.0 - s + s * cusp_lightness)
    c = min(v * s * cusp_chroma, _max_srgb_chroma(l, h))

    return (*_srgb_encode(_oklch_to_linear_rgb(l, c, h)), float(alpha))


def color_mix(color_a, color_b, f=0.5, space="oklab"):
    """Mix two colors by fraction ``f`` from ``color_a`` to ``color_b``.

    Parameters
    ----------
    color_a, color_b : color
        Any Matplotlib-compatible colors.
    f : float, optional
        Mixing fraction in ``[0, 1]``. ``0`` returns ``color_a``, ``1``
        returns ``color_b``, and ``0.5`` (default) is halfway between them.
    space : {"oklab", "linear", "srgb"}, optional
        Color space to interpolate in. ``"oklab"`` (default) blends
        perceptually, ``"linear"`` blends in linear RGB, and ``"srgb"``
        blends sRGB channels directly (matching alpha compositing over a
        solid background). Colors are premultiplied by alpha, so mixing with
        a transparent color fades it without darkening it.

    Returns
    -------
    color : tuple[float, float, float, float]
        The mixed RGBA color with channels in ``[0, 1]``.

    See Also
    --------
    color_average, color_modify, color_darken
    """
    if not 0.0 <= f <= 1.0:
        raise ValueError("f must be in the interval [0, 1]")
    if space not in {"oklab", "linear", "srgb"}:
        raise ValueError("space must be 'oklab', 'linear', or 'srgb'")

    # return the endpoints exactly, without a round trip through ``space``
    if f == 0.0:
        return tuple(float(x) for x in mpl.colors.to_rgba(color_a))
    if f == 1.0:
        return tuple(float(x) for x in mpl.colors.to_rgba(color_b))
    return color_average([color_a, color_b], weights=[1.0 - f, f], space=space)


def color_average(colors, weights=None, space="oklab"):
    """Average a sequence of colors, optionally weighted.

    Parameters
    ----------
    colors : sequence of color
        Non-empty sequence of Matplotlib-compatible colors.
    weights : sequence of float, optional
        Non-negative weights of the same length as ``colors``. Normalized
        automatically. Default is equal weights.
    space : {"oklab", "linear", "srgb", "rms"}, optional
        Color space to average in. ``"oklab"`` (default) averages
        perceptually, ``"linear"`` averages in linear RGB, ``"srgb"``
        averages sRGB channels directly, and ``"rms"`` takes the root mean
        square of sRGB channels. Except for ``"rms"``, colors are
        premultiplied by alpha, so transparent colors contribute less.

    Returns
    -------
    color : tuple[float, float, float, float]
        The averaged RGBA color with channels in ``[0, 1]``.

    See Also
    --------
    color_mix, color_modify
    """
    if space not in {"oklab", "linear", "srgb", "rms"}:
        raise ValueError("space must be 'oklab', 'linear', 'srgb', or 'rms'")

    rgba_list = [mpl.colors.to_rgba(c) for c in colors]
    if not rgba_list:
        raise ValueError("colors must not be empty")

    if weights is None:
        ws = [1.0 / len(rgba_list)] * len(rgba_list)
    else:
        ws = [float(w) for w in weights]
        if len(ws) != len(rgba_list):
            raise ValueError("weights must have the same length as colors")
        if any(w < 0.0 for w in ws):
            raise ValueError("weights must be non-negative")
        total = sum(ws)
        if total <= 0.0:
            raise ValueError("weights must sum to a positive value")
        ws = [w / total for w in ws]

    a_out = sum(w * c[3] for w, c in zip(ws, rgba_list))

    if space == "rms":
        rgb = tuple(
            float(sqrt(sum(w * c[i] ** 2 for w, c in zip(ws, rgba_list))))
            for i in range(3)
        )
        return (*rgb, float(a_out))

    if space == "srgb":
        coords = [c[:3] for c in rgba_list]
    elif space == "linear":
        coords = [_srgb_decode(c[:3]) for c in rgba_list]
    else:
        coords = [_linear_rgb_to_oklab(_srgb_decode(c[:3])) for c in rgba_list]

    if a_out > 0.0:
        # premultiply by alpha so transparent colors add no tint
        ws = [w * c[3] / a_out for w, c in zip(ws, rgba_list)]
    mixed = tuple(
        sum(w * coord[i] for w, coord in zip(ws, coords)) for i in range(3)
    )

    if space == "srgb":
        rgb = tuple(float(x) for x in mixed)
    elif space == "linear":
        rgb = _srgb_encode(mixed)
    else:
        rgb = _oklab_to_srgb_gamut(*mixed, gamut="reduce")
    return (*rgb, float(a_out))


def color_modify(
    color,
    *,
    l=None,
    c=None,
    h=None,
    l_scale=1.0,
    c_scale=1.0,
    l_shift=0.0,
    c_shift=0.0,
    h_shift=0.0,
    alpha=None,
    gamut="reduce",
):
    """Modify a color perceptually in OKLCH space and optionally set alpha.

    Parameters
    ----------
    color : color
        Any Matplotlib-compatible color.
    l : float, optional
        Override OKLCH lightness in ``[0, 1]``.
    c : float, optional
        Override normalized OKLCH chroma (same scale as :func:`color_oklch`,
        where ``1.0`` corresponds to native OKLCH chroma ``0.4``).
    h : float, optional
        Override OKLCH hue in ``[0, 1]`` (wraps modulo 1).
    l_scale : float, optional
        Multiply the color's OKLCH lightness by this factor (ignored if ``l``
        is given). Default is 1.0.
    c_scale : float, optional
        Multiply the color's OKLCH chroma by this factor (ignored if ``c`` is
        given). Default is 1.0.
    l_shift : float, optional
        Add this offset to OKLCH lightness after ``l_scale`` (clamped to
        ``[0, 1]``, ignored if ``l`` is given). Default is 0.0.
    c_shift : float, optional
        Add this offset to normalized OKLCH chroma after ``c_scale`` (clamped
        to ``>= 0``, ignored if ``c`` is given). Default is 0.0.
    h_shift : float, optional
        Rotate OKLCH hue by this fraction of a full turn in ``[0, 1]``
        (ignored if ``h`` is given). Default is 0.0.
    alpha : float, optional
        Override the alpha channel in ``[0, 1]``. Default preserves the
        input color's alpha.
    gamut : {"reduce", "clip", "raise"}, optional
        How to handle colors outside the sRGB gamut. Default is ``"reduce"``.

    Returns
    -------
    color : tuple[float, float, float, float]
        The modified RGBA color with channels in ``[0, 1]``.

    See Also
    --------
    color_oklch, color_mix, color_darken

    Notes
    -----
    A gray has no defined hue, so the hue of a gray input comes from rounding
    noise. When adding chroma to a gray with ``c``, ``c_scale`` or
    ``c_shift``, also set ``h``.
    """
    if gamut not in {"clip", "reduce", "raise"}:
        raise ValueError("gamut must be 'clip', 'reduce', or 'raise'")
    if l is not None and not 0.0 <= l <= 1.0:
        raise ValueError("l must be in the interval [0, 1]")
    if c is not None and c < 0.0:
        raise ValueError("c must be non-negative")
    if alpha is not None and not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must be in the interval [0, 1]")

    r, g, b, a_in = mpl.colors.to_rgba(color)
    l0, a0, b0 = _linear_rgb_to_oklab(_srgb_decode((r, g, b)))
    c0 = hypot(a0, b0) / 0.4
    h0 = (atan2(b0, a0) / (2.0 * pi)) % 1.0

    if l is not None:
        l_new = float(l)
    else:
        l_new = min(max(l0 * float(l_scale) + float(l_shift), 0.0), 1.0)

    if c is not None:
        c_new = float(c)
    else:
        c_new = max(c0 * float(c_scale) + float(c_shift), 0.0)

    if h is not None:
        h_new = float(h) % 1.0
    else:
        h_new = (h0 + float(h_shift)) % 1.0

    c_native = 0.4 * c_new
    rgb = _oklab_to_srgb_gamut(
        l_new,
        c_native * cos(2.0 * pi * h_new),
        c_native * sin(2.0 * pi * h_new),
        gamut=gamut,
    )
    a_out = a_in if alpha is None else float(alpha)
    return (*rgb, float(a_out))


def color_get(
    which,
    alpha=1.0,
    hue_factor=0.0,
    sat_factor=1.0,
    val_factor=1.0,
):
    """Get a color by name, optionally modifying its alpha, hue, saturation
    or value.

    These colorblind friendly colors were popularized in an article by Wong
    (https://www.nature.com/articles/nmeth.1618) but originally come from
    Okabe & Ito (https://jfly.uni-koeln.de/color/).

    Parameters
    ----------
    which : {'blue', 'orange', 'green', 'red', 'yellow', 'pink', 'bluedark'}
        The name of the color to get.
    alpha : float, optional
        The alpha channel value to set for the color. Default, or ``None``,
        is 1.0.
    hue_factor : float, optional
        The amount to shift the hue of the color. Default is 0.0.
    sat_factor : float, optional
        The amount to scale the saturation of the color. Default is 1.0.
    val_factor : float, optional
        The amount to scale the value of the color. Default is 1.0.

    Returns
    -------
    color : tuple[float, float, float, float]
        The RGBA color as a tuple of floats.
    """
    import matplotlib as mpl

    h = _COLORS_DEFAULT[which]
    rgb = mpl.colors.to_rgb(h)
    h, s, v = mpl.colors.rgb_to_hsv(rgb)
    h = (h + hue_factor) % 1.0
    s = min(max(0.0, s * sat_factor), 1.0)
    v = min(max(0.0, v * val_factor), 1.0)
    r, g, b = mpl.colors.hsv_to_rgb((h, s, v))
    alpha = 1.0 if alpha is None else alpha
    return (float(r), float(g), float(b), float(alpha))


get_color = color_get
get_wong_color = color_get


_COLORS_SORTED = [
    _COLORS_DEFAULT["bluedark"],
    _COLORS_DEFAULT["blue"],
    _COLORS_DEFAULT["green"],
    _COLORS_DEFAULT["yellow"],
    _COLORS_DEFAULT["orange"],
    _COLORS_DEFAULT["red"],
    _COLORS_DEFAULT["pink"],
]


def mod_sat(c, mod=None, alpha=None):
    """Modify the saturation of color ``c``, optionally set the ``alpha``
    channel, and return the final color as an RGBA tuple."""
    import matplotlib as mpl

    r, g, b, a = mpl.colors.to_rgba(c)
    if alpha is None:
        alpha = a

    if mod is not None:
        h, s, v = mpl.colors.rgb_to_hsv((r, g, b))
        r, g, b = mpl.colors.hsv_to_rgb((h, mod * s, v))
    return (float(r), float(g), float(b), float(alpha))


def color_auto(nc, alpha=None, default_sequence=False):
    """Generate a nice sequence of ``nc`` colors. By default this uses an
    interpolation between the colorblind friendly colors of Okabe & Ito in hue
    sorted order, with luminosity moderated by a sine function to increase
    local distinguishability.

    Parameters
    ----------
    nc : int
        The number of colors to generate.
    alpha : float, optional
        The alpha channel value to set for all colors. Default is 1.0.
    default_sequence : bool, optional
        If ``True``, take from the default sequence of 7 colors, un-sorted and
        un-modulated.

    Returns
    -------
    colors : list[tuple[float, float, float, float]]
    """
    import math

    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap

    if default_sequence:
        if nc > 7:
            raise ValueError(
                "Can only generate 7 colors with default sequence"
            )
        return [
            mod_sat(c, alpha=alpha)
            for c in tuple(_COLORS_DEFAULT.values())[:nc]
        ]

    cmap = LinearSegmentedColormap.from_list("colorblind", _COLORS_SORTED)

    xs = list(map(cmap, np.linspace(0, 1.0, nc)))

    # modulate color saturation with sine to generate local distinguishability
    # ... but only turn on gradually for increasing number of nodes
    sat_mod_period = min(4, nc / 7)
    sat_mod_factor = max(0.0, 2 / 3 * math.tanh((nc - 7) / 4))

    if alpha is None:
        alpha = 1.0

    return [
        mod_sat(
            c,
            1 - sat_mod_factor * math.sin(math.pi * i / sat_mod_period) ** 2,
            alpha,
        )
        for i, c in enumerate(xs)
    ]


auto_colors = color_auto


def color_darken(color, factor=2 / 3):
    """Take ``color`` and darken it by scaling RGB channels by ``factor``.

    Parameters
    ----------
    color : color
        Any Matplotlib-compatible color.
    factor : float, optional
        Multiplicative scale applied to RGB channels (``0`` is black, ``1``
        leaves the color unchanged). Values above 1 lighten the color, with
        channels clipped to ``[0, 1]``. Default is ``2 / 3``.

    Returns
    -------
    color : tuple[float, float, float, float]
        The darkened RGBA color.

    See Also
    --------
    color_modify, color_mix
    """
    r, g, b, a = mpl.colors.to_rgba(color)
    return (
        *(min(max(factor * c, 0.0), 1.0) for c in (r, g, b)),
        float(a),
    )


darken_color = color_darken


def average_color(colors):
    """Take a sequence of colors and return the RMS average in RGB space."""
    return color_average(colors, space="rms")


def color_jitter(color, factor=0.05):
    """Take ``color`` and add a random offset to its saturation and value.

    Parameters
    ----------
    color : color
        Any Matplotlib-compatible color.
    factor : float, optional
        Width of the uniform random jitter range applied to HSV saturation
        and value. Default is 0.05.

    Returns
    -------
    color : tuple[float, float, float, float]
        The jittered RGBA color.
    """
    import random

    rgba = mpl.colors.to_rgba(color)
    hsv = mpl.colors.rgb_to_hsv(rgba[:3])
    hsv = (
        hsv[0],
        min(max(0, hsv[1] + random.uniform(-factor / 2, factor / 2)), 1),
        min(max(0, hsv[2] + random.uniform(-factor / 2, factor / 2)), 1),
    )
    r, g, b = mpl.colors.hsv_to_rgb(hsv)
    return (float(r), float(g), float(b), float(rgba[3]))


jitter_color = color_jitter


COLORING_SEED = 8  # 8, 10


def set_coloring_seed(seed):
    """Set the seed for the random color generator.

    Parameters
    ----------
    seed : int
        The seed to use.
    """
    global COLORING_SEED
    COLORING_SEED = seed


def _hash_repr(x):
    """Build a deterministic string for ``x``. This matches ``repr`` for
    containers, but sorts sets and dicts at every level so the result does not
    depend on ``PYTHONHASHSEED``. Other objects use ``str``.
    """
    if isinstance(x, (str, bytes)):
        return repr(x)
    if isinstance(x, (bytearray, memoryview)):
        return repr(bytes(x))
    if isinstance(x, tuple):
        items = [_hash_repr(item) for item in x]
        if len(items) == 1:
            return f"({items[0]},)"
        return "(" + ", ".join(items) + ")"
    if isinstance(x, list):
        return "[" + ", ".join(_hash_repr(item) for item in x) + "]"
    if isinstance(x, (set, frozenset)):
        name = "frozenset" if isinstance(x, frozenset) else "set"
        if not x:
            return f"{name}()"
        body = "{" + ", ".join(sorted(_hash_repr(item) for item in x)) + "}"
        return f"frozenset({body})" if name == "frozenset" else body
    if isinstance(x, dict):
        items = sorted(
            f"{_hash_repr(k)}: {_hash_repr(v)}" for k, v in x.items()
        )
        return "{" + ", ".join(items) + "}"
    string = str(x)
    if re.search(r" at 0x[0-9a-fA-F]+", string):
        warnings.warn(
            f"The string form of {type(x).__name__!r} instance {string!r} "
            "contains a memory address, so its hashed color will change "
            "between runs. Give it a custom __str__ or __repr__, or hash a "
            "label instead.",
            UserWarning,
            stacklevel=2,
        )
    return string


def hash_to_nvalues(x, nval, seed=None):
    """Hash ``x`` to ``nval`` deterministic floats in ``[0, 1]``."""
    import hashlib

    if seed is None:
        seed = COLORING_SEED

    m = hashlib.sha256()
    m.update(f"{seed}".encode())
    # strings and bytes hash directly, other values by their canonical repr
    if isinstance(x, str):
        m.update(x.encode("utf-8"))
    elif isinstance(x, (bytes, bytearray, memoryview)):
        m.update(bytes(x))
    else:
        m.update(_hash_repr(x).encode("utf-8"))
    hsh = m.hexdigest()

    b = len(hsh) // nval
    if b == 0:
        raise ValueError(
            f"Can't extract {nval} values from hash of length {len(hsh)}"
        )
    return tuple(
        int(hsh[i * b : (i + 1) * b], 16) / 16**b for i in range(nval)
    )


def _parse_hash_range(val, lo_override, hi_override, name, wrap=False):
    if isinstance(val, numbers.Real):
        lo = hi = float(val)
    else:
        lo, hi = (float(v) for v in val)
    if lo_override is not None:
        lo = float(lo_override)
    if hi_override is not None:
        hi = float(hi_override)
    if not wrap and not (0.0 <= lo <= 1.0 and 0.0 <= hi <= 1.0):
        raise ValueError(f"{name} bounds must be in the interval [0, 1]")
    return lo, hi


def color_hash(
    x,
    h=(0.0, 1.0),
    s=(0.45, 0.85),
    l=(0.6, 0.78),
    *,
    space="okhsl",
    alpha=1.0,
    seed=None,
    hmin=None,
    hmax=None,
    smin=None,
    smax=None,
    lmin=None,
    lmax=None,
    vmin=None,
    vmax=None,
):
    """Generate a deterministic color for ``x`` using OKHSL by default.

    Parameters
    ----------
    x : Any
        The label to color. Strings and bytes are hashed directly. Other
        values are hashed by their ``repr``, with sets and dicts sorted at
        every level, so ``1`` gives the same color as ``"1"``. Objects other
        than containers use ``str``.
    h : float or tuple[float, float], optional
        Hue range, or a single float to fix hue. Hue wraps modulo 1, so a
        range such as ``(0.9, 1.1)`` crosses zero. Default is ``(0.0, 1.0)``.
    s : float or tuple[float, float], optional
        Saturation (or chroma for ``space="oklch"``) range in ``[0, 1]``, or a
        single float to fix it. Default is ``(0.45, 0.85)``.
    l : float or tuple[float, float], optional
        Lightness (or value for ``space="okhsv"`` / ``"hsv"``) range in
        ``[0, 1]``, or a single float to fix it. Default is ``(0.6, 0.78)``.
    space : {"okhsl", "okhsv", "oklch", "hsv"}, optional
        Color space used to map the hashed coordinates. Default is ``"okhsl"``
        for uniform perceptual lightness across hues.
    alpha : float, optional
        Alpha channel in ``[0, 1]``. Default, or ``None``, is 1.0.
    seed : int, optional
        Seed for the hash. Default uses the module-level ``COLORING_SEED``
        (set via :func:`set_coloring_seed`).
    hmin, hmax, smin, smax, lmin, lmax, vmin, vmax : float, optional
        Optional lower/upper overrides for the ``h``, ``s``, and ``l`` ranges
        (``vmin``/``vmax`` also override ``l`` for backward compatibility).

    Returns
    -------
    color : tuple[float, float, float, float]
        A Matplotlib-compatible RGBA color with channels in ``[0, 1]``.

    See Also
    --------
    hash_to_color, color_okhsl, color_okhsv, color_oklch, set_coloring_seed
    """
    if space not in {"okhsl", "okhsv", "oklch", "hsv"}:
        raise ValueError("space must be 'okhsl', 'okhsv', 'oklch', or 'hsv'")
    alpha = 1.0 if alpha is None else alpha
    if not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must be in the interval [0, 1]")

    h_lo, h_hi = _parse_hash_range(h, hmin, hmax, "h", wrap=True)
    s_lo, s_hi = _parse_hash_range(s, smin, smax, "s")
    l_lo, l_hi = _parse_hash_range(
        l,
        lmin if lmin is not None else vmin,
        lmax if lmax is not None else vmax,
        "l",
    )

    uh, us, ul = hash_to_nvalues(x, 3, seed=seed)
    hv = (h_lo + uh * (h_hi - h_lo)) % 1.0
    sv = s_lo + us * (s_hi - s_lo)
    lv = l_lo + ul * (l_hi - l_lo)

    if space == "okhsl":
        return color_okhsl(hv, sv, lv, alpha=alpha)
    if space == "okhsv":
        return color_okhsv(hv, sv, lv, alpha=alpha)
    if space == "oklch":
        return color_oklch(lv, sv, hv, gamut="reduce", alpha=alpha)
    r, g, b = mpl.colors.hsv_to_rgb((hv, sv, lv))
    return (float(r), float(g), float(b), float(alpha))


def hash_to_color(x, *args, alpha=None, **kwargs):
    """Generate a deterministic hex color for ``x``.

    Parameters
    ----------
    x : Any
        The label to color, see :func:`color_hash`.
    alpha : float, optional
        Alpha channel in ``[0, 1]``. If given, the hex string includes it.
    args, kwargs
        Supplied to :func:`color_hash`.

    Returns
    -------
    color : str
        The color as ``"#rrggbb"``, or ``"#rrggbbaa"`` if ``alpha`` is given.

    See Also
    --------
    color_hash
    """
    rgba = color_hash(x, *args, alpha=alpha, **kwargs)
    return mpl.colors.to_hex(rgba, keep_alpha=alpha is not None)


def mean(xs):
    """Get the mean of a list of numbers."""
    s = 0
    i = 0
    for x in xs:
        s += x
        i += 1
    return s / i


def distance(pa, pb):
    """Get the distance between two points, in arbtirary dimensions."""
    d = 0.0
    for a, b in zip(pa, pb):
        d += (a - b) ** 2
    return d**0.5


def get_angle(pa, pb):
    """Get the angle between the line from p1 to p2 and the x-axis."""
    (xa, ya), (xb, yb) = pa, pb
    return atan2(yb - ya, xb - xa)


def get_rotator_and_inverse(pa, pb):
    """Get a rotation matrix that rotates points by theta radians about
    the origin and then translates them by offset.
    """
    theta = get_angle(pa, pb)
    ct = cos(theta)
    st = sin(theta)
    cmt = ct
    smt = -st
    dx, dy = pa

    def forward(x, y):
        """Rotate and translate a point."""
        x, y = x - dx, y - dy
        x, y = (x * cmt - y * smt, x * smt + y * cmt)
        return x, y

    def inverse(x, y):
        """Rotate and translate a point."""
        x, y = x * ct - y * st, x * st + y * ct
        return x + dx, y + dy

    return forward, inverse


def get_rotator_and_inverse_3d(pa, pb):
    """Get forward and inverse functions that translate ``pa`` to the
    origin and rotate so that ``pb`` lies along the positive x-axis.
    """
    xa, ya, za = pa
    xb, yb, zb = pb
    vx, vy, vz = xb - xa, yb - ya, zb - za
    r = (vx * vx + vy * vy + vz * vz) ** 0.5
    ux, uy, uz = vx / r, vy / r, vz / r

    # rotation axis k = u × e_x = (0, uz, -uy); s = |k|, c = u · e_x
    ky, kz = uz, -uy
    s = (ky * ky + kz * kz) ** 0.5
    c = ux

    if s < 1e-12:
        if ux > 0:

            def forward(x, y, z):
                return x - xa, y - ya, z - za

            def inverse(x, y, z):
                return x + xa, y + ya, z + za
        else:
            # 180° about the y-axis
            def forward(x, y, z):
                return -(x - xa), y - ya, -(z - za)

            def inverse(x, y, z):
                return -x + xa, y + ya, -z + za

        return forward, inverse

    ky, kz = ky / s, kz / s
    C = 1 - c

    # Rodrigues matrix (kx = 0)
    r11 = c
    r12 = -kz * s
    r13 = ky * s
    r21 = kz * s
    r22 = c + ky * ky * C
    r23 = ky * kz * C
    r31 = -ky * s
    r32 = ky * kz * C
    r33 = c + kz * kz * C

    def forward(x, y, z):
        """Translate then rotate a point."""
        x, y, z = x - xa, y - ya, z - za
        return (
            r11 * x + r12 * y + r13 * z,
            r21 * x + r22 * y + r23 * z,
            r31 * x + r32 * y + r33 * z,
        )

    def inverse(x, y, z):
        """Inverse rotate then translate a point."""
        return (
            r11 * x + r21 * y + r31 * z + xa,
            r12 * x + r22 * y + r32 * z + ya,
            r13 * x + r23 * y + r33 * z + za,
        )

    return forward, inverse


def _check_coordinate_dimensions(coos):
    ndims = {len(coo) for coo in coos}
    if len(ndims) > 1:
        raise ValueError(
            "Can't mix 2D and 3D coordinates in one call, got "
            f"coordinates of lengths {sorted(ndims)}."
        )


def shorten_line(pa, pb, amount):
    pa, pb = tuple(pa), tuple(pb)
    if pa == pb:
        return pa, pb
    if len(pa) == 3:
        forward, inverse = get_rotator_and_inverse_3d(pa, pb)
        zero_tail = (0.0, 0.0)
    else:
        forward, inverse = get_rotator_and_inverse(pa, pb)
        zero_tail = (0.0,)
    R = forward(*pb)[0]
    try:
        start, end = amount
    except TypeError:
        start = end = amount
    ra = (start, *zero_tail)
    rb = (R - end, *zero_tail)
    return inverse(*ra), inverse(*rb)


def shorten_path(coos, amount):
    """Shorten a path by moving its first and last points inwards, along its
    first and last segments.

    Parameters
    ----------
    coos : sequence[tuple[float, ...]]
        The 2D or 3D points of the path, at least two.
    amount : float or tuple[float, float]
        The distance to move each end. If a tuple, the first value is for the
        start, the second for the end.

    Returns
    -------
    list[tuple[float, ...]]
        The points, with the first and last replaced.
    """
    try:
        start, end = amount
    except TypeError:
        start = end = amount
    coos = list(coos)
    _check_coordinate_dimensions(coos)
    # both ends from the original points, so a large start can't flip the end
    first, _ = shorten_line(coos[0], coos[1], (start, 0))
    _, last = shorten_line(coos[-2], coos[-1], (0, end))
    coos[0], coos[-1] = first, last
    return coos


def get_control_points(pa, pb, pc, spacing=1 / 3):
    """Get two points that can be used to construct a bezier curve that
    passes smoothly through the angle `pa`, `pb`, `pc`.
    """
    # rotate onto x-axis (ra always (0, 0))
    forward, inverse = get_rotator_and_inverse(pa, pb)
    _, rb, rc = [forward(*p) for p in [pa, pb, pc]]

    # flip so third point is always above axis
    flip_y = rc[1] < 0
    if flip_y:
        rc = rc[0], -rc[1]

    phi = get_angle(rb, rc) / 2

    # lengths of the two lines
    lab = rb[0]
    lbc = distance(rb, rc)

    # lengths of perpendicular offsets
    oab = lab * cos(phi)
    obc = lbc * cos(phi)

    dx_ab = spacing * oab * cos(phi)
    dy_ab = spacing * oab * sin(phi)

    dx_bc = spacing * obc * cos(phi)
    dy_bc = spacing * obc * sin(phi)

    # get control points in this reference frame
    rc_ab = rb[0] - dx_ab, rb[1] - dy_ab
    rc_bc = rb[0] + dx_bc, rb[1] + dy_bc

    # unflip and un rotate
    if flip_y:
        rc_ab = rc_ab[0], -rc_ab[1]
        rc_bc = rc_bc[0], -rc_bc[1]

    c_ab, c_bc = inverse(*rc_ab), inverse(*rc_bc)

    return c_ab, c_bc


def convex_hull_2d(points):
    """Compute the convex hull of a set of 2D points using Andrew's monotone
    chain algorithm.

    Parameters
    ----------
    points : sequence[tuple[float, float]]
        The 2D points. Each item must support indexing as ``p[0]``, ``p[1]``.

    Returns
    -------
    list[int]
        Indices into ``points`` of the hull vertices, in counter-clockwise
        order, matching the convention of ``scipy.spatial.ConvexHull.vertices``
        for 2D inputs. Collinear points along a hull edge are excluded.
    """
    # (x, y, original_index), sorted lexicographically
    pts = sorted((points[i][0], points[i][1], i) for i in range(len(points)))

    def cross(o, a, b):
        # z-component of (a - o) x (b - o)
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)

    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)

    # concatenate, dropping the last point of each chain (repeated start
    # of the other); result is counter-clockwise
    return [p[2] for p in lower[:-1]] + [p[2] for p in upper[:-1]]


def gen_points_around(coo, radius=1, resolution=12):
    """Generate points around a circle."""
    x, y = coo
    dphi = 2 * pi / resolution
    phis = (i * dphi for i in range(resolution))
    for phi in phis:
        xa = x + radius * cos(phi)
        ya = y + radius * sin(phi)
        yield xa, ya
