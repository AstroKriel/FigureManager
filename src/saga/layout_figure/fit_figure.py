## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

## third-party
from matplotlib import figure as mpl_figure
from matplotlib import ticker as mpl_ticker

## local
from saga import box_positions, style_figure
from saga.layout_figure import (
    figure_sizes,
    measure_overflow,
    place_colorbars,
    place_shared_labels,
    resolved_layouts,
)

##
## === DATA TYPES
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class _SolvedWidths:
    """The panel and figure width, once whichever one was not pinned is solved for."""

    panel_width_pt: float
    figure_width_pt: float


##
## === SOLVING FOR THE FIGURE SIZE
##


def _solve_widths(
    *,
    figure_width_pt: float,
    resolved_layout: resolved_layouts.ResolvedLayout,
    side_overflow: measure_overflow.SideOverflow,
    padding: style_figure.FigurePadding,
) -> _SolvedWidths:
    """
    Solve for whichever of the panel width and figure width was not pinned.

    The page fixes the width, so the panels are what give horizontally: `figure_width_pt`
    is what the figure currently measures, and stays fixed unless the panel width is pinned
    instead, in which case the figure grows around it.
    """
    colorbar_overflow_left = place_colorbars.compute_colorbar_overflow_terms(
        resolved_layout=resolved_layout,
        side=box_positions.Positions.Side.Left,
    )
    colorbar_overflow_right = place_colorbars.compute_colorbar_overflow_terms(
        resolved_layout=resolved_layout,
        side=box_positions.Positions.Side.Right,
    )
    ## a bar on the left and a bar on the right each eat into the figure independently, so
    ## their overflow adds rather than taking whichever is deeper
    colorbar_overflow_horizontal = colorbar_overflow_left + colorbar_overflow_right
    col_gaps_pt = (resolved_layout.num_panel_cols - 1) * resolved_layout.panel_col_gap_pt
    horizontal_constants_pt = (
        padding.left_pt + padding.right_pt + side_overflow.left_pt + side_overflow.right_pt + col_gaps_pt +
        colorbar_overflow_horizontal.constant_pt
    )
    if resolved_layout.panel_width_pt is not None:
        ## the panel is pinned, so the figure grows around it
        panel_width_pt = resolved_layout.panel_width_pt
        figure_width_pt = (
            horizontal_constants_pt + panel_width_pt *
            (resolved_layout.num_panel_cols + colorbar_overflow_horizontal.panel_coefficient)
        )
    else:
        ## the figure is pinned by the page, so the panels take what its labels leave
        panel_width_pt = (figure_width_pt - horizontal_constants_pt) / (
            resolved_layout.num_panel_cols + colorbar_overflow_horizontal.panel_coefficient
        )
        if panel_width_pt <= 0:
            raise ValueError(
                f"the labels and padding need {horizontal_constants_pt:.1f} pt of a figure only"
                f" {figure_width_pt:.1f} pt wide, so there is no room left for the panels.",
            )
    return _SolvedWidths(
        panel_width_pt=panel_width_pt,
        figure_width_pt=figure_width_pt,
    )


def _solve_figure_height(
    *,
    panel_width_pt: float,
    resolved_layout: resolved_layouts.ResolvedLayout,
    side_overflow: measure_overflow.SideOverflow,
    padding: style_figure.FigurePadding,
) -> float:
    """
    The figure height that fits the panels and everything beyond them (in pt).

    Nothing fixes the height, so it is free to follow from the panel width that was
    already solved for.
    """
    panel_height_pt = panel_width_pt / resolved_layout.panel_aspect_ratio
    colorbar_overflow_bottom = place_colorbars.compute_colorbar_overflow_terms(
        resolved_layout=resolved_layout,
        side=box_positions.Positions.Side.Bottom,
    )
    colorbar_overflow_top = place_colorbars.compute_colorbar_overflow_terms(
        resolved_layout=resolved_layout,
        side=box_positions.Positions.Side.Top,
    )
    ## a bar on the bottom and a bar on the top each eat into the figure independently, so
    ## their overflow adds rather than taking whichever is deeper
    colorbar_overflow_vertical = colorbar_overflow_bottom + colorbar_overflow_top
    row_gaps_pt = (resolved_layout.num_panel_rows - 1) * resolved_layout.panel_row_gap_pt
    panel_rows_height_pt = panel_height_pt * resolved_layout.num_panel_rows
    ## a bar above or below is as long as the panels are wide, so its thickness scales with
    ## the panel width that was just solved for, not with the panel height it eats into
    colorbar_overflow_vertical_pt = colorbar_overflow_vertical.evaluate_at_panel_width(
        panel_width_pt=panel_width_pt,
    )
    return (
        padding.bottom_pt + padding.top_pt + side_overflow.bottom_pt + side_overflow.top_pt + row_gaps_pt +
        panel_rows_height_pt + colorbar_overflow_vertical_pt
    )


def _compute_figure_margins(
    *,
    resolved_layout: resolved_layouts.ResolvedLayout,
    side_overflow: measure_overflow.SideOverflow,
    padding: style_figure.FigurePadding,
    panel_width_pt: float,
) -> figure_sizes.FigureMargins:
    """Margins that hold the labels, the padding, and any colorbar sitting outside the panels."""
    colorbar_overflow_left = place_colorbars.compute_colorbar_overflow_terms(
        resolved_layout=resolved_layout,
        side=box_positions.Positions.Side.Left,
    )
    colorbar_overflow_right = place_colorbars.compute_colorbar_overflow_terms(
        resolved_layout=resolved_layout,
        side=box_positions.Positions.Side.Right,
    )
    colorbar_overflow_bottom = place_colorbars.compute_colorbar_overflow_terms(
        resolved_layout=resolved_layout,
        side=box_positions.Positions.Side.Bottom,
    )
    colorbar_overflow_top = place_colorbars.compute_colorbar_overflow_terms(
        resolved_layout=resolved_layout,
        side=box_positions.Positions.Side.Top,
    )
    colorbar_overflow_left_pt = colorbar_overflow_left.evaluate_at_panel_width(panel_width_pt=panel_width_pt)
    colorbar_overflow_right_pt = colorbar_overflow_right.evaluate_at_panel_width(
        panel_width_pt=panel_width_pt,
    )
    colorbar_overflow_bottom_pt = colorbar_overflow_bottom.evaluate_at_panel_width(
        panel_width_pt=panel_width_pt,
    )
    colorbar_overflow_top_pt = colorbar_overflow_top.evaluate_at_panel_width(panel_width_pt=panel_width_pt)
    return figure_sizes.FigureMargins(
        left_pt=padding.left_pt + side_overflow.left_pt + colorbar_overflow_left_pt,
        right_pt=padding.right_pt + side_overflow.right_pt + colorbar_overflow_right_pt,
        bottom_pt=padding.bottom_pt + side_overflow.bottom_pt + colorbar_overflow_bottom_pt,
        top_pt=padding.top_pt + side_overflow.top_pt + colorbar_overflow_top_pt,
    )


##
## === FITTING A FIGURE TO WHAT IT DRAWS
##


def _freeze_panel_tick_locations(
    *,
    figure: mpl_figure.Figure,
) -> None:
    """
    Pin the ticks of every panel to where they currently sit.

    An automatic locator picks its ticks from the size of the panel, so resizing a panel
    can relabel it and change what its labels take up. Pinning them here lets one
    measurement stand instead of measuring and resizing in turn.
    """
    for panel in figure.axes:
        for axis in (panel.xaxis, panel.yaxis):
            axis.set_major_locator(mpl_ticker.FixedLocator(list(axis.get_majorticklocs())))


def fit_figure_to_content(
    *,
    figure: mpl_figure.Figure,
) -> None:
    """
    Resize `figure` so its labels sit inside it, with the padding the style asks for.

    Does nothing to a figure that was not built to be fitted.
    """
    resolved_layout = resolved_layouts.RESOLVED_LAYOUTS.get(figure)
    if resolved_layout is None:
        return
    padding = resolved_layout.figure_padding
    _freeze_panel_tick_locations(figure=figure)
    panel_overflow = measure_overflow.measure_panel_content_overflow(
        figure=figure,
        resolved_layout=resolved_layout,
    )
    ## a shared label sits beyond the labels each panel draws on its own, so it adds to what
    ## each side holds
    shared_label_overflow = measure_overflow.measure_shared_label_overflow(
        figure=figure,
        resolved_layout=resolved_layout,
    )
    side_overflow = measure_overflow.SideOverflow(
        left_pt=panel_overflow.left_pt + shared_label_overflow.left_pt,
        right_pt=panel_overflow.right_pt + shared_label_overflow.right_pt,
        bottom_pt=panel_overflow.bottom_pt + shared_label_overflow.bottom_pt,
        top_pt=panel_overflow.top_pt + shared_label_overflow.top_pt,
    )
    solved_widths = _solve_widths(
        figure_width_pt=figure_sizes.FigureSize(figure=figure).width_pt,
        resolved_layout=resolved_layout,
        side_overflow=side_overflow,
        padding=padding,
    )
    panel_width_pt = solved_widths.panel_width_pt
    figure_width_pt = solved_widths.figure_width_pt
    figure_height_pt = _solve_figure_height(
        panel_width_pt=panel_width_pt,
        resolved_layout=resolved_layout,
        side_overflow=side_overflow,
        padding=padding,
    )
    figure_margins = _compute_figure_margins(
        resolved_layout=resolved_layout,
        side_overflow=side_overflow,
        padding=padding,
        panel_width_pt=panel_width_pt,
    )
    figure_shape = figure_sizes.BoxShape(
        width_cm=figure_width_pt / style_figure.PT_PER_CM,
        height_cm=figure_height_pt / style_figure.PT_PER_CM,
    )
    figure.set_size_inches(figure_shape.as_mpl_shape)
    figure_sizes.set_figure_margins(
        figure=figure,
        figure_shape=figure_shape,
        figure_margins=figure_margins,
    )
    figure_sizes.set_panel_gaps(
        figure=figure,
        figure_shape=figure_shape,
        figure_margins=figure_margins,
        num_panel_rows=resolved_layout.num_panel_rows,
        num_panel_cols=resolved_layout.num_panel_cols,
        panel_row_gap_pt=resolved_layout.panel_row_gap_pt,
        panel_col_gap_pt=resolved_layout.panel_col_gap_pt,
    )
    ## the panels have moved, so each shared label is placed again just outside their own
    place_shared_labels.place_shared_labels(
        figure=figure,
        resolved_layout=resolved_layout,
        panel_overflow=panel_overflow,
    )
    ## the panels have moved, so every colorbar is placed again against where they are now
    place_colorbars.reposition_colorbars(
        resolved_layout=resolved_layout,
        figure_width_pt=figure_width_pt,
        figure_height_pt=figure_height_pt,
    )


## } MODULE

## } MODULE
