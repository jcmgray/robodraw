"""Ergonomic, programmatic drawing of 2D and pseudo-3D diagrams, built on
matplotlib.

Documentation: https://robodraw.readthedocs.io
Quickref: https://robodraw.readthedocs.io/en/latest/quickref/index.html
"""

from importlib.metadata import PackageNotFoundError as _PackageNotFoundError
from importlib.metadata import version as _version

try:
    __version__ = _version("robodraw")
except _PackageNotFoundError:
    try:
        # fallback for source trees where hatch-vcs has generated _version.py.
        from ._version import version as __version__
    except ImportError:
        __version__ = "0.0.0+unknown"


from .schematic import (
    Drawing,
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
    get_color,
    hash_to_color,
)

__all__ = (
    "Drawing",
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
)
