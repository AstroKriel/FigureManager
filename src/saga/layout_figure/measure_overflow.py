## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

from collections import abc as collections_abc

## third-party
from matplotlib import artist as mpl_artist
from matplotlib import backend_bases as mpl_backend_bases
from matplotlib import figure as mpl_figure
from matplotlib import transforms as mpl_transforms
from matplotlib.backends import backend_agg as mpl_backend_agg

## personal (remote)
from heimdall import validate_types

## local
from saga import box_positions, style_figure
from saga.layout_figure import panel_types, resolved_layouts

##
## === DATA TYPES
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class SideOverflow:
    """How far something overflows past the panels (per side, in pt)."""

    left_pt: float
    right_pt: float
    bottom_pt: float
    top_pt: float

    def __post_init__(
        self,
    ) -> None:
        for param_name in (
                "left_pt",
                "right_pt",
                "bottom_pt",
                "top_pt",
        ):
            validate_types.ensure_finite_scalar(
                param=getattr(self, param_name),
                param_name=param_name,
                allow_none=False,
                require_positive=True,
                allow_zero=True,
            )

    def value_for_side(
        self,
        *,
        side: box_positions.Positions.Side,
    ) -> float:
        """The overflow on `side`."""
        if side is box_positions.Positions.Side.Left:
            return self.left_pt
        elif side is box_positions.Positions.Side.Right:
            return self.right_pt
        elif side is box_positions.Positions.Side.Bottom:
            return self.bottom_pt
        elif side is box_positions.Positions.Side.Top:
            return self.top_pt
        else:
            raise ValueError(f"unexpected side: {side!r}.")  # pyright: ignore[reportUnreachable]


##
## === RENDERED EXTENTS
##


def get_renderer(
    *,
    figure: mpl_figure.Figure,
) -> mpl_backend_bases.RendererBase:
    """
    The renderer that measures how large the artists of `figure` are drawn.

    Only an Agg canvas can measure. A figure loses its own when its window is closed, and some
    backends never give it one, so such a figure borrows one here.
    """
    figure_canvas = figure.canvas
    if isinstance(figure_canvas, mpl_backend_agg.FigureCanvasAgg):
        return figure_canvas.get_renderer()
    else:
        ## making a canvas attaches it to the figure, so the figure is given its own back
        renderer = mpl_backend_agg.FigureCanvasAgg(figure).get_renderer()
        figure.set_canvas(figure_canvas)
        return renderer


def compute_panel_pixel_bounding_box(
    *,
    panels: list[panel_types.Panel],
    renderer: mpl_backend_bases.RendererBase,
) -> mpl_transforms.Bbox:
    """The rendered extent `panels` share (in pixels)."""
    return mpl_transforms.Bbox.union([panel.get_window_extent(renderer) for panel in panels])


def _compute_content_pixel_bounding_box(
    *,
    figure: mpl_figure.Figure,
    extra_artists: collections_abc.Sequence[mpl_artist.Artist],
    renderer: mpl_backend_bases.RendererBase,
) -> mpl_transforms.Bbox:
    """The rendered extent every panel and figure-level artist shares (in pixels)."""
    panel_tight_bounding_boxes = [panel.get_tightbbox(renderer) for panel in figure.axes]
    panel_content_bounding_boxes = [
        _bounding_box for _bounding_box in panel_tight_bounding_boxes if _bounding_box is not None
    ]
    extra_content_bounding_boxes = [artist.get_window_extent(renderer) for artist in extra_artists]
    return mpl_transforms.Bbox.union(panel_content_bounding_boxes + extra_content_bounding_boxes)


##
## === OVERFLOW PAST THE PANELS
##


def _measure_rendered_colorbar_overflow(
    *,
    resolved_layout: resolved_layouts.ResolvedLayout,
    renderer: mpl_backend_bases.RendererBase,
    pt_per_pixel: float,
) -> SideOverflow:
    """Gap plus thickness of the colorbar that extends beyond the panels (per side); excludes colorbar ticks and labels."""
    left_pt = 0.0
    right_pt = 0.0
    bottom_pt = 0.0
    top_pt = 0.0
    for colorbar_placement in resolved_layout.colorbars:
        panel_pixel_bounding_box = compute_panel_pixel_bounding_box(
            panels=colorbar_placement.neighbouring_panels.panels,
            renderer=renderer,
        )
        is_horizontal = colorbar_placement.side in (
            box_positions.Positions.Side.Left,
            box_positions.Positions.Side.Right,
        )
        if is_horizontal:
            panel_pixel_length = panel_pixel_bounding_box.height
        else:
            panel_pixel_length = panel_pixel_bounding_box.width
        colorbar_pixel_thickness = (
            colorbar_placement.length_fraction * panel_pixel_length
        ) / colorbar_placement.aspect_ratio
        overflow_pt = colorbar_placement.gap_pt + pt_per_pixel * colorbar_pixel_thickness
        if colorbar_placement.side is box_positions.Positions.Side.Left:
            left_pt = max(left_pt, overflow_pt)
        elif colorbar_placement.side is box_positions.Positions.Side.Right:
            right_pt = max(right_pt, overflow_pt)
        elif colorbar_placement.side is box_positions.Positions.Side.Bottom:
            bottom_pt = max(bottom_pt, overflow_pt)
        elif colorbar_placement.side is box_positions.Positions.Side.Top:
            top_pt = max(top_pt, overflow_pt)
        else:
            raise ValueError(
                f"unexpected side: {colorbar_placement.side!r}.",
            )
    return SideOverflow(
        left_pt=left_pt,
        right_pt=right_pt,
        bottom_pt=bottom_pt,
        top_pt=top_pt,
    )


def measure_panel_content_overflow(
    *,
    figure: mpl_figure.Figure,
    resolved_layout: resolved_layouts.ResolvedLayout,
) -> SideOverflow:
    """
    Measure how far the labels overflow past the panels (per side, in pt).

    What is measured is text drawn at absolute pt sizes, so the result does not change
    when the panels are resized. The box of a colorbar is taken off first, since that
    part is proportional to the panel and is solved for rather than measured.
    """
    renderer = get_renderer(figure=figure)
    pt_per_pixel = style_figure.PT_PER_INCH / figure.dpi
    panels = [
        panel for panel in figure.axes if all(
            colorbar_placement.colorbar_panel is not panel for colorbar_placement in resolved_layout.colorbars
        )
    ]
    panel_pixel_bounding_box = compute_panel_pixel_bounding_box(
        panels=panels,
        renderer=renderer,
    )
    ## figure-level text is measured alongside the panels; shared labels are excluded, since
    ## their position is an output of this measurement, not an input to it
    shared_label_texts = [
        shared_label_placement.text for shared_label_placement in resolved_layout.shared_labels
    ]
    extra_artists = [
        artist for artist in (*figure.texts, *figure.legends) if artist not in shared_label_texts
    ]
    content_pixel_bounding_box = _compute_content_pixel_bounding_box(
        figure=figure,
        extra_artists=extra_artists,
        renderer=renderer,
    )
    ## content that stays inside the panel gives a negative raw difference; floor at zero,
    ## since a margin can only be pushed out by overflow, never pulled in by its absence
    content_overflow = SideOverflow(
        left_pt=max(0.0, pt_per_pixel * (panel_pixel_bounding_box.x0 - content_pixel_bounding_box.x0)),
        right_pt=max(0.0, pt_per_pixel * (content_pixel_bounding_box.x1 - panel_pixel_bounding_box.x1)),
        bottom_pt=max(0.0, pt_per_pixel * (panel_pixel_bounding_box.y0 - content_pixel_bounding_box.y0)),
        top_pt=max(0.0, pt_per_pixel * (content_pixel_bounding_box.y1 - panel_pixel_bounding_box.y1)),
    )
    colorbar_overflow = _measure_rendered_colorbar_overflow(
        resolved_layout=resolved_layout,
        renderer=renderer,
        pt_per_pixel=pt_per_pixel,
    )
    ## the box a colorbar draws can exceed what nearby content needs; floor at zero
    ## rather than letting that show up as negative overflow
    return SideOverflow(
        left_pt=max(0.0, content_overflow.left_pt - colorbar_overflow.left_pt),
        right_pt=max(0.0, content_overflow.right_pt - colorbar_overflow.right_pt),
        bottom_pt=max(0.0, content_overflow.bottom_pt - colorbar_overflow.bottom_pt),
        top_pt=max(0.0, content_overflow.top_pt - colorbar_overflow.top_pt),
    )


def measure_shared_label_overflow(
    *,
    figure: mpl_figure.Figure,
    resolved_layout: resolved_layouts.ResolvedLayout,
) -> SideOverflow:
    """How far the shared labels overflow past the labels each panel draws on its own (per side, in pt)."""
    renderer = get_renderer(figure=figure)
    pt_per_pixel = style_figure.PT_PER_INCH / figure.dpi
    left_pt = 0.0
    right_pt = 0.0
    bottom_pt = 0.0
    top_pt = 0.0
    for shared_label_placement in resolved_layout.shared_labels:
        text_pixel_bounding_box = shared_label_placement.text.get_window_extent(renderer)
        is_horizontal = shared_label_placement.side in (
            box_positions.Positions.Side.Left,
            box_positions.Positions.Side.Right,
        )
        if is_horizontal:
            text_pixel_thickness = text_pixel_bounding_box.width
        else:
            text_pixel_thickness = text_pixel_bounding_box.height
        text_thickness_pt = pt_per_pixel * text_pixel_thickness
        overflow_pt = shared_label_placement.gap_pt + text_thickness_pt
        if shared_label_placement.side is box_positions.Positions.Side.Left:
            left_pt = max(left_pt, overflow_pt)
        elif shared_label_placement.side is box_positions.Positions.Side.Right:
            right_pt = max(right_pt, overflow_pt)
        elif shared_label_placement.side is box_positions.Positions.Side.Bottom:
            bottom_pt = max(bottom_pt, overflow_pt)
        elif shared_label_placement.side is box_positions.Positions.Side.Top:
            top_pt = max(top_pt, overflow_pt)
        else:
            raise ValueError(
                f"unexpected side: {shared_label_placement.side!r}.",
            )
    return SideOverflow(
        left_pt=left_pt,
        right_pt=right_pt,
        bottom_pt=bottom_pt,
        top_pt=top_pt,
    )


## } MODULE
