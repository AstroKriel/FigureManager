## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import typing

## third-party
import numpy

from matplotlib import collections as mpl_collections
from numpy import typing as numpy_typing

## personal (remote)
from heimdall import validate_arrays, validate_types

## local
from saga import manage_figure, style_figure
from saga.annotate_panel import color_types

##
## === CURVES
##


def overlay_curve(
    *,
    panel: manage_figure.Panel,
    x_values: list[float] | numpy_typing.NDArray[typing.Any],
    y_values: list[float] | numpy_typing.NDArray[typing.Any],
    color: color_types.ColorType | None = None,
    linestyle: str = ":",
    linewidth_pt: float | None = None,
    label: str | None = None,
    alpha: float = 1.0,
    zorder: float = 1.0,
    figure_params: style_figure.FigureParams | None = None,
):
    """
    Overlay a 2D curve onto a panel without affecting its axis limits.

    `x_values` and `y_values` must be 1D and the same length, with at least two points.
    The colour and width default to the active style's.
    """
    if figure_params is None:
        figure_params = style_figure.get_figure_params()
    if color is None:
        color = figure_params.theme_params.foreground_color
    if linewidth_pt is None:
        linewidth_pt = figure_params.artist_params.line_width_pt
    ## validate line style
    validate_types.ensure_finite_scalar(
        param=linewidth_pt,
        param_name="linewidth_pt",
        allow_none=False,
        require_positive=True,
        allow_zero=False,
    )
    validate_types.ensure_in_bounds(
        param=alpha,
        param_name="alpha",
        allow_none=False,
        min_value=0.0,
        max_value=1.0,
    )
    ## validate curve data
    x_array = validate_arrays.as_1d_float64_array(
        array_like=x_values,
        param_name="x_values",
    )
    y_array = validate_arrays.as_1d_float64_array(
        array_like=y_values,
        param_name="y_values",
    )
    validate_arrays.ensure_same_shape(
        array_a=x_array,
        array_b=y_array,
        param_name_a="x_values",
        param_name_b="y_values",
    )
    if x_array.size < 2:
        raise ValueError("need at least 2 points to plot a curve.")
    collection = mpl_collections.LineCollection(
        [numpy.column_stack((x_array, y_array))],
        colors=color,
        linestyles=linestyle,
        linewidths=linewidth_pt,
        alpha=alpha,
        zorder=zorder,
        label=label,
    )
    panel.add_collection(collection, autolim=False)


## } MODULE
