## { MODULE

##
## === DEPENDENCIES
##

## third-party
from matplotlib import figure as mpl_figure
from matplotlib import transforms as mpl_transforms

## local
from saga import box_positions, style_figure
from saga.layout_figure import (
    figure_sizes,
    measure_overflow,
    resolved_layouts,
)

##
## === PLACING SHARED LABELS
##


def place_shared_labels(
    *,
    figure: mpl_figure.Figure,
    resolved_layout: resolved_layouts.ResolvedLayout,
    panel_overflow: measure_overflow.SideOverflow,
) -> None:
    """Put each shared label just outside the labels each panel draws on its own, centred on the panels."""
    renderer = measure_overflow.get_renderer(figure=figure)
    figure_size = figure_sizes.FigureSize(figure=figure)
    figure_width_pt = figure_size.width_pt
    figure_height_pt = figure_size.height_pt
    pt_per_pixel = style_figure.PT_PER_INCH / figure.dpi
    for shared_label_placement in resolved_layout.shared_labels:
        is_horizontal = shared_label_placement.side in (
            box_positions.Positions.Side.Left,
            box_positions.Positions.Side.Right,
        )
        panel_pixel_bounding_box = measure_overflow.compute_panel_pixel_bounding_box(
            panels=shared_label_placement.panels,
            renderer=renderer,
        )
        ## converted once, rather than coordinate by coordinate as each is used below
        panel_bounding_box_pt = mpl_transforms.Bbox(pt_per_pixel * panel_pixel_bounding_box.get_points())
        text_pixel_bounding_box = shared_label_placement.text.get_window_extent(renderer)
        if is_horizontal:
            text_pixel_thickness = text_pixel_bounding_box.width
        else:
            text_pixel_thickness = text_pixel_bounding_box.height
        text_thickness_pt = pt_per_pixel * text_pixel_thickness
        panel_overflow_pt = panel_overflow.value_for_side(side=shared_label_placement.side)
        offset_pt = panel_overflow_pt + shared_label_placement.gap_pt + 0.5 * text_thickness_pt
        if shared_label_placement.side in (
                box_positions.Positions.Side.Left,
                box_positions.Positions.Side.Bottom,
        ):
            offset_sign = -1.0
        else:
            offset_sign = 1.0
        if shared_label_placement.side is box_positions.Positions.Side.Left:
            edge_pt = panel_bounding_box_pt.x0
        elif shared_label_placement.side is box_positions.Positions.Side.Right:
            edge_pt = panel_bounding_box_pt.x1
        elif shared_label_placement.side is box_positions.Positions.Side.Bottom:
            edge_pt = panel_bounding_box_pt.y0
        elif shared_label_placement.side is box_positions.Positions.Side.Top:
            edge_pt = panel_bounding_box_pt.y1
        else:
            raise ValueError(
                f"unexpected side: {shared_label_placement.side!r}.",
            )
        if is_horizontal:
            x_position = (edge_pt + offset_sign * offset_pt) / figure_width_pt
            y_position = 0.5 * (panel_bounding_box_pt.y0 + panel_bounding_box_pt.y1) / figure_height_pt
        else:
            x_position = 0.5 * (panel_bounding_box_pt.x0 + panel_bounding_box_pt.x1) / figure_width_pt
            y_position = (edge_pt + offset_sign * offset_pt) / figure_height_pt
        shared_label_placement.text.set_position((x_position, y_position))


## } MODULE
