## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses
import weakref

## third-party
from matplotlib import figure as mpl_figure
from matplotlib import text as mpl_text

## personal (remote)
from heimdall import validate_types

## local
from saga import box_positions, style_figure
from saga.layout_figure import panel_types

##
## === DATA TYPES
##


@dataclasses.dataclass(kw_only=True)
class _PanelGroup:
    """A set of neighbouring panels, and how much of the grid they span."""

    panels: list[panel_types.Panel]
    num_rows: int
    num_cols: int

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_flat_list(
            param=self.panels,
            param_name="panels",
            valid_elem_types=panel_types.Panel,
        )


@dataclasses.dataclass(kw_only=True)
class _ColorbarPlacement:
    """Where one colorbar sits, in the terms its bounds were computed from."""

    colorbar_panel: panel_types.Panel
    neighbouring_panels: _PanelGroup
    side: box_positions.Positions.Side
    length_fraction: float
    alignment: box_positions.Positions.Side | box_positions.Positions.Center
    inner_gap_pt: float
    aspect_ratio: float
    gap_pt: float

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_type(
            param=self.colorbar_panel,
            param_name="colorbar_panel",
            valid_types=panel_types.Panel,
        )
        validate_types.ensure_type(
            param=self.neighbouring_panels,
            param_name="neighbouring_panels",
            valid_types=_PanelGroup,
        )


@dataclasses.dataclass(kw_only=True)
class _SharedLabelPlacement:
    """
    A label naming an axis that several panels share.

    It sits outside the tick and axis labels each panel draws on its own, so where it
    goes is not known until those are measured; only its text is fixed.
    """

    text: mpl_text.Text
    panels: list[panel_types.Panel]
    side: box_positions.Positions.Side
    gap_pt: float

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_type(
            param=self.text,
            param_name="text",
            valid_types=mpl_text.Text,
        )
        validate_types.ensure_flat_list(
            param=self.panels,
            param_name="panels",
            valid_elem_types=panel_types.Panel,
        )


@dataclasses.dataclass(kw_only=True)
class ResolvedLayout:
    """What a figure needs to be fitted to its contents."""

    num_panel_rows: int
    num_panel_cols: int
    panel_width_pt: float | None = None
    panel_aspect_ratio: float
    panel_row_gap_pt: float
    panel_col_gap_pt: float
    figure_padding: style_figure.FigurePadding
    shared_labels: list[_SharedLabelPlacement] = dataclasses.field(default_factory=list)
    colorbars: list[_ColorbarPlacement] = dataclasses.field(default_factory=list)


##
## === LAYOUT OF EACH FIGURE
##

## a figure is fitted from what it holds, so what it holds is recorded as it is built; kept
## beside the figure rather than on it, so nothing is attached to any Matplotlib object
RESOLVED_LAYOUTS: weakref.WeakKeyDictionary[mpl_figure.Figure, ResolvedLayout] = weakref.WeakKeyDictionary()


def _get_resolved_layout(
    *,
    panels: list[panel_types.Panel],
) -> ResolvedLayout | None:
    """The layout recorded for the figure `panels` belong to, if it was built to be fitted."""
    figure = panel_types.get_figure(
        panels=panels,
        param_name="panels",
    )
    return RESOLVED_LAYOUTS.get(figure)


##
## === RECORDING WHAT A FIGURE HOLDS
##


def _count_panel_rows_and_cols(
    *,
    panels: list[panel_types.Panel],
) -> tuple[int, int]:
    """How many rows and columns of the grid `panels` covers between them."""
    rows: set[int] = set()
    cols: set[int] = set()
    for panel in panels:
        mpl_subplotspec = panel.get_subplotspec()
        if mpl_subplotspec is None:
            continue
        rows.update(
            range(
                mpl_subplotspec.rowspan.start,
                mpl_subplotspec.rowspan.stop,
            ),
        )
        cols.update(
            range(
                mpl_subplotspec.colspan.start,
                mpl_subplotspec.colspan.stop,
            ),
        )
    return (
        max(len(rows), 1),
        max(len(cols), 1),
    )


def register_colorbar(
    *,
    colorbar_panel: panel_types.Panel,
    neighbouring_panels: list[panel_types.Panel],
    side: box_positions.Positions.Side,
    length_fraction: float,
    alignment: box_positions.Positions.Side | box_positions.Positions.Center,
    inner_gap_pt: float,
    aspect_ratio: float,
    gap_pt: float,
) -> None:
    """Record a colorbar against its figure, so it can be measured and replaced once resolved."""
    resolved_layout = _get_resolved_layout(panels=neighbouring_panels)
    if resolved_layout is None:
        return
    num_panel_rows, num_panel_cols = _count_panel_rows_and_cols(panels=neighbouring_panels)
    resolved_layout.colorbars.append(
        _ColorbarPlacement(
            colorbar_panel=colorbar_panel,
            neighbouring_panels=_PanelGroup(
                panels=neighbouring_panels,
                num_rows=num_panel_rows,
                num_cols=num_panel_cols,
            ),
            side=side,
            length_fraction=length_fraction,
            alignment=alignment,
            inner_gap_pt=inner_gap_pt,
            aspect_ratio=aspect_ratio,
            gap_pt=gap_pt,
        ),
    )


def register_shared_label(
    *,
    text: mpl_text.Text,
    panels: list[panel_types.Panel],
    side: box_positions.Positions.Side,
    gap_pt: float,
) -> None:
    """Record a shared label against its figure, so it can be placed outside the panels once resolved."""
    resolved_layout = _get_resolved_layout(panels=panels)
    if resolved_layout is None:
        return
    resolved_layout.shared_labels.append(
        _SharedLabelPlacement(
            text=text,
            panels=panels,
            side=side,
            gap_pt=gap_pt,
        ),
    )


## } MODULE
