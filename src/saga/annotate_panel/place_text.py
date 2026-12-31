## { MODULE

##
## === DEPENDENCIES
##

## personal (remote)
from heimdall import validate_types

## local
from saga import (
    box_positions,
    manage_figure,
    style_figure,
)
from saga.annotate_panel import color_types, draw_boxes

##
## === TEXT ON A PANEL
##


def add_text(
    *,
    panel: manage_figure.Panel,
    x_pos_fraction: float,
    y_pos_fraction: float,
    label: str,
    x_alignment: box_positions.Positions.PositionLike = box_positions.Positions.Center.Center,
    y_alignment: box_positions.Positions.PositionLike = box_positions.Positions.Center.Center,
    text_size_pt: float | None = None,
    text_color: color_types.ColorType | None = None,
    box_alpha: float = 0.0,
    box_color: color_types.ColorType | None = None,
    box_padding_em: float = 0.3,
    box_edge_fade_em: float = 0.0,
    box_corner_style: str = "round",
    rotate_deg: float | None = None,
    figure_params: style_figure.FigureParams | None = None,
):
    """
    Add a text label to a panel at a position given in panel coordinates [0, 1].
    A background box is drawn when `box_alpha > 0`.

    `text_size_pt` defaults to the active annotation text size, and the colours to the
    active theme, so a label stays legible when the theme changes. The box wraps the text
    with `box_padding_em` on every side, in multiples of the text size. Along its edge, a band
    `box_edge_fade_em` wide fades in from clear to `box_alpha`, so the text sits on the full
    `box_alpha` while the band is no wider than the padding. At zero fade the box is solid and
    outlined; a faded box has no outline and cannot follow rotated text.
    """
    if figure_params is None:
        figure_params = style_figure.get_figure_params()
    theme_params = figure_params.theme_params
    if text_size_pt is None:
        text_size_pt = figure_params.text_size_params.annotation_size_pt
    if text_color is None:
        text_color = theme_params.foreground_color
    if box_color is None:
        box_color = theme_params.background_color
    ## validate position in panel coordinates [0, 1]
    validate_types.ensure_in_bounds(
        param=x_pos_fraction,
        param_name="x_pos_fraction",
        allow_none=False,
        min_value=0.0,
        max_value=1.0,
    )
    validate_types.ensure_in_bounds(
        param=y_pos_fraction,
        param_name="y_pos_fraction",
        allow_none=False,
        min_value=0.0,
        max_value=1.0,
    )
    ## validate text style
    validate_types.ensure_finite_scalar(
        param=text_size_pt,
        param_name="text_size_pt",
        allow_none=False,
        require_positive=True,
        allow_zero=False,
    )
    ## validate box opacity and fade; box is not drawn if alpha is zero
    validate_types.ensure_in_bounds(
        param=box_alpha,
        param_name="box_alpha",
        allow_none=False,
        min_value=0.0,
        max_value=1.0,
    )
    validate_types.ensure_finite_float(
        param=box_edge_fade_em,
        param_name="box_edge_fade_em",
        allow_none=False,
        require_positive=True,
        allow_zero=True,
    )
    ## validate optional rotation
    validate_types.ensure_finite_float(
        param=rotate_deg,
        param_name="rotate_deg",
        allow_none=True,
    )
    box_is_drawn = (box_alpha > 0.0)
    box_is_faded = box_is_drawn and (box_edge_fade_em > 0.0)
    text_is_rotated = (rotate_deg is not None) and (rotate_deg != 0.0)
    if box_is_faded and text_is_rotated:
        raise ValueError(
            "a faded box cannot follow rotated text; set `box_edge_fade_em` to 0 or drop `rotate_deg`.",
        )
    x_anchor = box_positions.as_mpl_ha(x_alignment)
    y_anchor = box_positions.as_mpl_va(y_alignment)
    ## Matplotlib spells the box's padding `pad` inside its style string, so the house name
    ## is what is written here and the translation happens at the boundary
    if box_is_drawn and not box_is_faded:
        box_params = {
            "facecolor": box_color,
            "edgecolor": theme_params.foreground_color,
            "alpha": box_alpha,
            "boxstyle": f"{box_corner_style},pad={box_padding_em}",
        }
    else:
        box_params = None
    text = panel.text(
        x=x_pos_fraction,
        y=y_pos_fraction,
        s=label,
        ha=x_anchor.value,
        va=y_anchor.value,
        color=text_color,
        fontsize=text_size_pt,
        rotation=rotate_deg,
        transform=panel.transAxes,
        bbox=box_params,
    )
    if box_is_faded:
        draw_boxes.add_faded_text_box(
            panel=panel,
            text=text,
            color=box_color,
            alpha=box_alpha,
            padding_pt=box_padding_em * text_size_pt,
            edge_fade_pt=box_edge_fade_em * text_size_pt,
        )


##
## === LABELS THAT PANELS SHARE
##


def add_shared_axis_label(
    *,
    panels: manage_figure.Panel | manage_figure.PanelGrid,
    label: str,
    side: box_positions.Positions.PositionLike = box_positions.Positions.Side.Left,
    gap_pt: float | None = None,
    text_size_pt: float | None = None,
    text_color: color_types.ColorType | None = None,
    figure_params: style_figure.FigureParams | None = None,
) -> None:
    """
    Add one axis label naming what several panels share, outside their own labels.

    Where it goes is not known when it is added, since it sits beyond tick labels that have
    yet to be drawn; the figure places it when it is fitted. `gap_pt` is the room left
    between it and those labels, defaulting to the gap the style leaves an axis label.
    """
    if figure_params is None:
        figure_params = style_figure.get_figure_params()
    if text_size_pt is None:
        text_size_pt = figure_params.text_size_params.axis_label_size_pt
    if text_color is None:
        text_color = figure_params.theme_params.foreground_color
    if gap_pt is None:
        gap_pt = figure_params.frame_params.axis_label_gap_pt
    validate_types.ensure_finite_float(
        param=gap_pt,
        param_name="gap_pt",
        allow_none=False,
        require_positive=True,
        allow_zero=True,
    )
    side = box_positions.as_box_side(side=side)
    labelled_panels = manage_figure.as_panel_list(panels=panels)
    figure = manage_figure.get_figure(panels=labelled_panels)
    is_beside_panels = side in (
        box_positions.Positions.Side.Left,
        box_positions.Positions.Side.Right,
    )
    if is_beside_panels:
        rotate_deg = 90.0
    else:
        rotate_deg = 0.0
    text = figure.text(
        0.5,
        0.5,
        label,
        ha="center",
        va="center",
        rotation=rotate_deg,
        fontsize=text_size_pt,
        color=text_color,
    )
    manage_figure.register_shared_label(
        text=text,
        panels=labelled_panels,
        side=side,
        gap_pt=gap_pt,
    )


## } MODULE
