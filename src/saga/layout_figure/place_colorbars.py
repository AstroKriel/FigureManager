## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

## third-party
from matplotlib import transforms as mpl_transforms

## personal (remote)
from heimdall import validate_types

## local
from saga import box_positions
from saga.layout_figure import (
    figure_sizes,
    panel_types,
    resolved_layouts,
)

##
## === DATA TYPES
##


@dataclasses.dataclass(frozen=True)
class PanelBounds:
    """Bounding box for a panel in figure coordinates."""

    x_min_fraction: float
    y_min_fraction: float
    x_width_fraction: float
    y_width_fraction: float


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class _ColorbarOverflowTerms:
    """
    How far colorbars overflow past the panels, as a linear function of `panel_width_pt`:
    `panel_coefficient * panel_width_pt + constant_pt`.

    Split this way because `panel_width_pt` is not always known yet when this is computed;
    it is what one caller solves for. Once it is known, `evaluate_at_panel_width` gives the plain value.
    """

    panel_coefficient: float
    constant_pt: float

    def evaluate_at_panel_width(
        self,
        *,
        panel_width_pt: float,
    ) -> float:
        """The overflow, now that `panel_width_pt` is known."""
        return self.constant_pt + panel_width_pt * self.panel_coefficient

    def __add__(
        self,
        other: "_ColorbarOverflowTerms",
    ) -> "_ColorbarOverflowTerms":
        """The combined overflow of two independent bands, as one still-deferred term."""
        return _ColorbarOverflowTerms(
            panel_coefficient=self.panel_coefficient + other.panel_coefficient,
            constant_pt=self.constant_pt + other.constant_pt,
        )


##
## === BOUNDS OF A NEIGHBOURING PANEL
##


def _compute_panel_fractional_bounding_box(
    *,
    panels: list[panel_types.Panel],
) -> mpl_transforms.Bbox:
    """The bounding box `panels` share (in figure coordinates)."""
    return mpl_transforms.Bbox.union([panel.get_position() for panel in panels])


def compute_colorbar_thickness_fraction(
    *,
    neighbouring_panels: panel_types.PanelLike,
    side: box_positions.Positions.Side,
    length_fraction: float,
    aspect_ratio: float,
) -> float:
    """
    Convert the length-over-thickness of a bar into the share Matplotlib uses to measure
    the thickness of a neighbouring panel.

    Length runs along the bar and thickness runs across it, so which dimension is which
    swaps with the side the bar sits on.
    """
    neighbouring_panels = panel_types.as_panel_list(panels=neighbouring_panels)
    figure = panel_types.get_figure(
        panels=neighbouring_panels,
        param_name="neighbouring_panels",
    )
    figure_size = figure_sizes.FigureSize(figure=figure)
    figure_width_pt = figure_size.width_pt
    figure_height_pt = figure_size.height_pt
    panel_fractional_bounding_box = _compute_panel_fractional_bounding_box(panels=neighbouring_panels)
    neighbouring_width_pt = panel_fractional_bounding_box.width * figure_width_pt
    neighbouring_height_pt = panel_fractional_bounding_box.height * figure_height_pt
    if side in (box_positions.Positions.Side.Left, box_positions.Positions.Side.Right):
        length_pt = length_fraction * neighbouring_height_pt
        neighbouring_thickness_pt = neighbouring_width_pt
    else:
        length_pt = length_fraction * neighbouring_width_pt
        neighbouring_thickness_pt = neighbouring_height_pt
    thickness_pt = length_pt / aspect_ratio
    return thickness_pt / neighbouring_thickness_pt


def _compute_aligned_length_fraction(
    *,
    length_fraction: float,
    edge_length_fraction: float,
    inner_gap_fraction: float,
) -> float:
    """Compute the length of a bar along its edge (in figure coordinates), less half the inner gap."""
    aligned_length_fraction = length_fraction * edge_length_fraction - 0.5 * inner_gap_fraction
    if aligned_length_fraction <= 0.0:
        raise ValueError(
            f"`inner_gap_fraction` must leave the bar a positive length; got `length_fraction={length_fraction}` and `inner_gap_fraction={inner_gap_fraction}`.",
        )
    return aligned_length_fraction


def compute_neighbour_panel_fractional_bounds(
    *,
    neighbouring_panels: panel_types.PanelLike,
    side: box_positions.Positions.Side = box_positions.Positions.Side.Right,
    gap_fraction: float = 0.1,
    length_fraction: float = 1.0,
    alignment: box_positions.Positions.PositionLike = box_positions.Positions.Center.Center,
    inner_gap_fraction: float = 0.0,
    thickness_fraction: float = 1.0,
) -> PanelBounds:
    """
    Compute figure bounds for a panel placed neighbouring `neighbouring_panels`.

    The new panel sits on the `side` of `neighbouring_panels`, offset by `gap_fraction`
    (in figure coordinates). `length_fraction` sets its extent parallel to `side`, and
    `alignment` where along that edge it sits: centred, or flush with one end. A bar flush with
    one end is shortened at its other end by half of `inner_gap_fraction` (in figure coordinates),
    so two half-length bars flush with opposite ends sit that gap apart. `thickness_fraction`
    sets its extent perpendicular to `side`, also as a fraction of the corresponding dimension of what it neighbours. Given
    several panels it neighbours all of them, which is how one colorbar comes to
    describe a whole grid.
    """
    validate_types.ensure_finite_float(
        param=length_fraction,
        param_name="length_fraction",
        allow_none=False,
        require_positive=True,
        allow_zero=False,
    )
    validate_types.ensure_finite_float(
        param=thickness_fraction,
        param_name="thickness_fraction",
        allow_none=False,
        require_positive=True,
        allow_zero=False,
    )
    validate_types.ensure_finite_float(
        param=inner_gap_fraction,
        param_name="inner_gap_fraction",
        allow_none=False,
        require_positive=True,
        allow_zero=True,
    )
    if side in (box_positions.Positions.Side.Left, box_positions.Positions.Side.Right):
        resolved_alignment = box_positions.as_mpl_va(alignment)
    else:
        resolved_alignment = box_positions.as_mpl_ha(alignment)
    if (inner_gap_fraction > 0.0) and (resolved_alignment == box_positions.Positions.Center.Center):
        raise ValueError(
            f"`inner_gap_fraction` must be 0 unless the bar is flush with one end of its edge; got `{inner_gap_fraction}`.",
        )
    ## a panel may sit flush against the one it neighbours, so no gap is a gap of zero
    validate_types.ensure_finite_float(
        param=gap_fraction,
        param_name="gap_fraction",
        allow_none=False,
        require_positive=True,
        allow_zero=True,
    )
    neighbouring_fractional_bounding_box = _compute_panel_fractional_bounding_box(
        panels=panel_types.as_panel_list(panels=neighbouring_panels),
    )
    neighbouring_x0_fraction = neighbouring_fractional_bounding_box.x0
    neighbouring_x1_fraction = neighbouring_fractional_bounding_box.x1
    neighbouring_y0_fraction = neighbouring_fractional_bounding_box.y0
    neighbouring_y1_fraction = neighbouring_fractional_bounding_box.y1
    neighbouring_width_fraction = neighbouring_fractional_bounding_box.width
    neighbouring_height_fraction = neighbouring_fractional_bounding_box.height
    if side in (box_positions.Positions.Side.Left, box_positions.Positions.Side.Right):
        panel_x_width_fraction = thickness_fraction * neighbouring_width_fraction
        panel_y_width_fraction = _compute_aligned_length_fraction(
            length_fraction=length_fraction,
            edge_length_fraction=neighbouring_height_fraction,
            inner_gap_fraction=inner_gap_fraction,
        )
        if resolved_alignment == box_positions.Positions.Side.Bottom:
            panel_y_min_fraction = neighbouring_y0_fraction
        elif resolved_alignment == box_positions.Positions.Side.Top:
            panel_y_min_fraction = neighbouring_y1_fraction - panel_y_width_fraction
        else:
            panel_y_min_fraction = (
                neighbouring_y0_fraction + 0.5 * (neighbouring_height_fraction - panel_y_width_fraction)
            )
        if side == box_positions.Positions.Side.Right:
            panel_x_min_fraction = neighbouring_x1_fraction + gap_fraction
        else:
            panel_x_min_fraction = neighbouring_x0_fraction - panel_x_width_fraction - gap_fraction
    elif side in (box_positions.Positions.Side.Top, box_positions.Positions.Side.Bottom):
        panel_y_width_fraction = thickness_fraction * neighbouring_height_fraction
        panel_x_width_fraction = _compute_aligned_length_fraction(
            length_fraction=length_fraction,
            edge_length_fraction=neighbouring_width_fraction,
            inner_gap_fraction=inner_gap_fraction,
        )
        if resolved_alignment == box_positions.Positions.Side.Left:
            panel_x_min_fraction = neighbouring_x0_fraction
        elif resolved_alignment == box_positions.Positions.Side.Right:
            panel_x_min_fraction = neighbouring_x1_fraction - panel_x_width_fraction
        else:
            panel_x_min_fraction = (
                neighbouring_x0_fraction + 0.5 * (neighbouring_width_fraction - panel_x_width_fraction)
            )
        if side == box_positions.Positions.Side.Top:
            panel_y_min_fraction = neighbouring_y1_fraction + gap_fraction
        else:
            panel_y_min_fraction = neighbouring_y0_fraction - panel_y_width_fraction - gap_fraction
    else:
        raise ValueError(f"unexpected side: {side!r}.")  # pyright: ignore[reportUnreachable]
    return PanelBounds(
        x_min_fraction=panel_x_min_fraction,
        y_min_fraction=panel_y_min_fraction,
        x_width_fraction=panel_x_width_fraction,
        y_width_fraction=panel_y_width_fraction,
    )


##
## === ROOM FOR COLORBARS
##


def compute_colorbar_overflow_terms(
    *,
    resolved_layout: resolved_layouts.ResolvedLayout,
    side: box_positions.Positions.Side,
) -> _ColorbarOverflowTerms:
    """
    Colorbar overflow past the panels on `side` (in pt), as `_ColorbarOverflowTerms`.

    A bar spanning several panels is a share of all of them together, so its thickness
    scales with that many panels and with the gaps between them. The deepest bar is taken
    rather than the total, since bars on the same side sit beside each other rather than
    stacking.
    """
    is_horizontal = side in (box_positions.Positions.Side.Left, box_positions.Positions.Side.Right)
    ## a bar beside the panels runs along their height, which is panel width over aspect;
    ## a bar above or below runs along their width
    if is_horizontal:
        span_gap_pt = resolved_layout.panel_row_gap_pt
    else:
        span_gap_pt = resolved_layout.panel_col_gap_pt
    panel_coefficient = 0.0
    constant_pt = 0.0
    for colorbar_placement in resolved_layout.colorbars:
        if colorbar_placement.side is not side:
            continue
        if is_horizontal:
            num_panels = colorbar_placement.neighbouring_panels.num_rows
            panel_length_coefficient = 1.0 / resolved_layout.panel_aspect_ratio
        else:
            num_panels = colorbar_placement.neighbouring_panels.num_cols
            panel_length_coefficient = 1.0
        overflow_coefficient = (
            num_panels * panel_length_coefficient * colorbar_placement.length_fraction /
            colorbar_placement.aspect_ratio
        )
        overflow_constant_pt = (
            colorbar_placement.gap_pt + (num_panels - 1) * span_gap_pt * colorbar_placement.length_fraction /
            colorbar_placement.aspect_ratio
        )
        if overflow_coefficient + overflow_constant_pt > panel_coefficient + constant_pt:
            panel_coefficient = overflow_coefficient
            constant_pt = overflow_constant_pt
    return _ColorbarOverflowTerms(
        panel_coefficient=panel_coefficient,
        constant_pt=constant_pt,
    )


##
## === PLACING COLORBARS
##


def reposition_colorbars(
    *,
    resolved_layout: resolved_layouts.ResolvedLayout,
    figure_width_pt: float,
    figure_height_pt: float,
) -> None:
    """Place every colorbar against where its neighbouring panels now sit."""
    for colorbar_placement in resolved_layout.colorbars:
        is_horizontal = colorbar_placement.side in (
            box_positions.Positions.Side.Left,
            box_positions.Positions.Side.Right,
        )
        ## the inner gap runs along the edge the bar sits on, across the panel gap
        if is_horizontal:
            figure_length_pt = figure_width_pt
            figure_edge_length_pt = figure_height_pt
        else:
            figure_length_pt = figure_height_pt
            figure_edge_length_pt = figure_width_pt
        panel_bounds = compute_neighbour_panel_fractional_bounds(
            neighbouring_panels=colorbar_placement.neighbouring_panels.panels,
            side=colorbar_placement.side,
            gap_fraction=colorbar_placement.gap_pt / figure_length_pt,
            length_fraction=colorbar_placement.length_fraction,
            alignment=colorbar_placement.alignment,
            inner_gap_fraction=colorbar_placement.inner_gap_pt / figure_edge_length_pt,
            thickness_fraction=compute_colorbar_thickness_fraction(
                neighbouring_panels=colorbar_placement.neighbouring_panels.panels,
                side=colorbar_placement.side,
                length_fraction=colorbar_placement.length_fraction,
                aspect_ratio=colorbar_placement.aspect_ratio,
            ),
        )
        colorbar_placement.colorbar_panel.set_position(
            (
                panel_bounds.x_min_fraction,
                panel_bounds.y_min_fraction,
                panel_bounds.x_width_fraction,
                panel_bounds.y_width_fraction,
            ),
        )


## } MODULE
