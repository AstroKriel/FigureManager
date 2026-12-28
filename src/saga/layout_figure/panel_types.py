## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import typing

from collections import abc as collections_abc

## third-party
import numpy

from matplotlib import axes as mpl_axes
from matplotlib import figure as mpl_figure
from numpy import typing as numpy_typing

##
## === TYPE ALIASES
##

Panel: typing.TypeAlias = mpl_axes.Axes
PanelGrid: typing.TypeAlias = numpy_typing.NDArray[numpy.object_]
PanelLike: typing.TypeAlias = Panel | PanelGrid | collections_abc.Sequence[Panel]

##
## === PANELS ON A FIGURE
##


def as_panel_list(
    *,
    panels: PanelLike,
) -> list[Panel]:
    """Flatten however a caller names one panel or many into a plain list."""
    if isinstance(panels, mpl_axes.Axes):
        return [panels]
    elif isinstance(panels, numpy.ndarray):
        return [panel for panel in panels.flatten().tolist()]
    else:
        return list(panels)


def get_figure(
    *,
    panels: list[Panel],
    param_name: str = "panels",
) -> mpl_figure.Figure:
    """The root figure `panels` belong to; raises if `panels` is empty or not all on one figure."""
    if not panels:
        raise ValueError(f"`{param_name}` must name at least one panel.")
    figure = panels[0].get_figure(root=True)
    if figure is None:
        raise ValueError(f"`{param_name}` do not belong to a figure.")
    for panel in panels[1:]:
        if panel.get_figure(root=True) is not figure:
            raise ValueError(f"`{param_name}` do not all belong to one figure.")
    return figure


## } MODULE
