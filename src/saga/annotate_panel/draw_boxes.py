## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import typing

## third-party
import numpy

from matplotlib import artist as mpl_artist
from matplotlib import colors as mpl_colors
from matplotlib import image as mpl_image
from matplotlib import patches as mpl_patches
from matplotlib import text as mpl_text
from matplotlib import transforms as mpl_transforms
from matplotlib.backend_bases import RendererBase as mpl_RendererBase
from numpy import typing as numpy_typing

## personal (remote)
from heimdall import validate_types

## local
from saga import (
    layout_figure,
    manage_figure,
    style_figure,
)
from saga.annotate_panel import color_types

##
## === CONSTANTS
##

## by default a box sits above the plotted data and below text, which Matplotlib draws at 3
_BOX_ZORDER: float = 2.9

##
## === BOX ARTISTS
##


def _compute_edge_fade_alphas(
    *,
    width_px: int,
    height_px: int,
    edge_fade_px: float,
    alpha: float,
) -> numpy_typing.NDArray[numpy.float64]:
    """Return the opacity of each pixel, rising linearly from zero at the box edge to `alpha` across a band `edge_fade_px` wide; the band also rounds the corners."""
    half_width = 0.5 * width_px
    half_height = 0.5 * height_px
    corner_radius = min(edge_fade_px, half_width, half_height)
    x_offsets = numpy.abs(numpy.arange(width_px) + 0.5 - half_width) - (half_width - corner_radius)
    y_offsets = numpy.abs(numpy.arange(height_px) + 0.5 - half_height) - (half_height - corner_radius)
    x_grid, y_grid = numpy.meshgrid(x_offsets, y_offsets)
    outside_distances = numpy.hypot(
        numpy.maximum(x_grid, 0.0),
        numpy.maximum(y_grid, 0.0),
    )
    inside_distances = numpy.minimum(
        numpy.maximum(x_grid, y_grid),
        0.0,
    )
    distances_from_edge = corner_radius - outside_distances - inside_distances
    fade_fractions = numpy.clip(
        distances_from_edge / edge_fade_px,
        0.0,
        1.0,
    )
    return alpha * fade_fractions


class _FadedBox(mpl_image.BboxImage):
    """
    A box whose opacity fades to zero at its edge, redrawn at its current size on every draw.

    Redrawing keeps the fade the same width in pt when saving refits the figure or changes its resolution.
    """

    def __init__(
        self,
        *,
        bbox: mpl_transforms.BboxBase | typing.Callable[[mpl_RendererBase | None], mpl_transforms.Bbox],
        color: color_types.ColorType,
        alpha: float,
        edge_fade_pt: float,
        zorder: float,
    ):
        super().__init__(
            bbox,
            interpolation="bilinear",
            origin="lower",
        )
        self._rgb = mpl_colors.to_rgb(color)
        self._box_alpha = alpha
        self._edge_fade_pt = edge_fade_pt
        self.set_zorder(zorder)
        ## Matplotlib checks for data before it asks for the image, which is built at its drawn size
        placeholder_rgba = numpy.zeros((1, 1, 4))
        self.set_data(placeholder_rgba)

    def make_image(
        self,
        renderer: mpl_RendererBase,
        magnification: float = 1.0,
        unsampled: bool = False,
    ) -> tuple[numpy_typing.NDArray[typing.Any], float, float, mpl_transforms.Affine2D]:
        window_extent = self.get_window_extent(renderer)
        width_px = max(int(numpy.ceil(window_extent.width)), 1)
        height_px = max(int(numpy.ceil(window_extent.height)), 1)
        edge_fade_px = float(
            renderer.points_to_pixels(self._edge_fade_pt),  # pyright: ignore[reportArgumentType]
        )
        edge_fade_alphas = _compute_edge_fade_alphas(
            width_px=width_px,
            height_px=height_px,
            edge_fade_px=edge_fade_px,
            alpha=self._box_alpha,
        )
        rgba_sarray = numpy.zeros((height_px, width_px, 4))
        rgba_sarray[..., :3] = self._rgb
        rgba_sarray[..., 3] = edge_fade_alphas
        self.set_data(rgba_sarray)
        return super().make_image(
            renderer,
            magnification,
            unsampled,
        )


class _OutlinedBox(mpl_patches.FancyBboxPatch):
    """A solid box with a rounded outline, refitted to `measure_extent` on every draw."""

    def __init__(
        self,
        *,
        measure_extent: typing.Callable[[mpl_RendererBase | None], mpl_transforms.Bbox],
        corner_radius_pt: float,
        color: color_types.ColorType,
        edge_color: color_types.ColorType,
        alpha: float,
        zorder: float,
    ):
        super().__init__(
            (0.0, 0.0),
            0.0,
            0.0,
            boxstyle="round,pad=0",
            transform=mpl_transforms.IdentityTransform(),
            facecolor=color,
            edgecolor=edge_color,
            alpha=alpha,
            zorder=zorder,
        )
        self._measure_extent = measure_extent
        self._corner_radius_pt = corner_radius_pt

    def draw(
        self,
        renderer: mpl_RendererBase,
    ) -> None:
        box_extent = self._measure_extent(renderer)
        corner_radius_px = float(
            renderer.points_to_pixels(self._corner_radius_pt),  # pyright: ignore[reportArgumentType]
        )
        self.set_bounds(
            box_extent.x0,
            box_extent.y0,
            box_extent.width,
            box_extent.height,
        )
        self.set_boxstyle(
            "round",
            pad=0.0,
            rounding_size=corner_radius_px,
        )
        super().draw(renderer)


##
## === BOXES
##


def add_box(
    *,
    panel: manage_figure.Panel,
    bounds_fraction: tuple[float, float, float, float],
    alpha: float = 0.5,
    color: color_types.ColorType | None = None,
    edge_fade_em: float = 0.0,
    zorder: float = _BOX_ZORDER,
    figure_params: style_figure.FigureParams | None = None,
) -> mpl_image.BboxImage | mpl_patches.Rectangle:
    """
    Draw a box over `panel`; by default above its data and below its text.

    `bounds_fraction` is (x, y, width, height) in the coordinates of the panel itself, so the
    box moves and resizes with the panel. Along its edge, a band `edge_fade_em` wide fades in
    from clear to `alpha`, measured in multiples of the active annotation text size; at zero
    the box is solid with square corners. The colour defaults
    to the active theme background, and the box leaves the axis limits alone. A `zorder`
    below 1 puts the box behind scatter points and patches, and below 0 behind images too.
    """
    if figure_params is None:
        figure_params = style_figure.get_figure_params()
    if color is None:
        color = figure_params.theme_params.background_color
    validate_types.ensure_tuple_of_floats(
        param=bounds_fraction,
        param_name="bounds_fraction",
        seq_length=4,
    )
    for param_name, param_value in zip(
        (
            "bounds_fraction[2]",
            "bounds_fraction[3]",
        ),
            bounds_fraction[2:],
    ):
        validate_types.ensure_finite_float(
            param=param_value,
            param_name=param_name,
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
    validate_types.ensure_finite_float(
        param=edge_fade_em,
        param_name="edge_fade_em",
        allow_none=False,
        require_positive=True,
        allow_zero=True,
    )
    x_min, y_min, width, height = bounds_fraction
    if edge_fade_em == 0.0:
        rectangle = mpl_patches.Rectangle(
            (x_min, y_min),
            width,
            height,
            transform=panel.transAxes,
            facecolor=color,
            edgecolor="none",
            alpha=alpha,
            zorder=zorder,
        )
        panel.add_artist(rectangle)
        return rectangle
    else:
        box_bounds = mpl_transforms.Bbox.from_bounds(
            x_min,
            y_min,
            width,
            height,
        )
        edge_fade_pt = edge_fade_em * figure_params.text_size_params.annotation_size_pt
        faded_box = _FadedBox(
            bbox=mpl_transforms.TransformedBbox(
                box_bounds,
                panel.transAxes,
            ),
            color=color,
            alpha=alpha,
            edge_fade_pt=edge_fade_pt,
            zorder=zorder,
        )
        panel.add_artist(faded_box)
        return faded_box


def add_box_around(
    *,
    panel: manage_figure.Panel,
    artist: mpl_artist.Artist,
    alpha: float = 0.5,
    color: color_types.ColorType | None = None,
    padding_em: float = 0.3,
    edge_fade_em: float = 0.0,
    zorder: float = _BOX_ZORDER,
    figure_params: style_figure.FigureParams | None = None,
) -> mpl_image.BboxImage | mpl_patches.FancyBboxPatch:
    """
    Draw a box on `panel` around everything `artist` draws, such as an inset colorbar with its ticks and label.

    The box is measured each time the figure is drawn, so it still fits after saving refits the figure.
    It wraps the artist with `padding_em` on every side; along its edge, a band `edge_fade_em` wide
    fades in from clear to `alpha`. Both are in multiples of the active annotation text size. At zero
    fade the box is solid with a rounded outline, as `add_text` draws its box; a faded box has no
    outline. The colour defaults to the active theme background and the outline to its foreground.
    """
    if figure_params is None:
        figure_params = style_figure.get_figure_params()
    if color is None:
        color = figure_params.theme_params.background_color
    validate_types.ensure_in_bounds(
        param=alpha,
        param_name="alpha",
        allow_none=False,
        min_value=0.0,
        max_value=1.0,
    )
    for param_name, param_value in zip(
        (
            "padding_em",
            "edge_fade_em",
        ),
        (
            padding_em,
            edge_fade_em,
        ),
    ):
        validate_types.ensure_finite_float(
            param=param_value,
            param_name=param_name,
            allow_none=False,
            require_positive=True,
            allow_zero=True,
        )
    annotation_size_pt = figure_params.text_size_params.annotation_size_pt
    padding_pt = padding_em * annotation_size_pt
    edge_fade_pt = edge_fade_em * annotation_size_pt

    def measure_box_extent(
        renderer: mpl_RendererBase | None,
    ) -> mpl_transforms.Bbox:
        if renderer is None:
            renderer = layout_figure.get_renderer(figure=layout_figure.get_figure(panels=[panel]))
        artist_extent = artist.get_tightbbox(renderer)
        if artist_extent is None:
            artist_extent = mpl_transforms.Bbox.null()
        padding_px = float(renderer.points_to_pixels(padding_pt))  # pyright: ignore[reportArgumentType]
        return artist_extent.padded(padding_px)

    if edge_fade_em == 0.0:
        outlined_box = _OutlinedBox(
            measure_extent=measure_box_extent,
            corner_radius_pt=padding_pt,
            color=color,
            edge_color=figure_params.theme_params.foreground_color,
            alpha=alpha,
            zorder=zorder,
        )
        panel.add_artist(outlined_box)
        return outlined_box
    else:
        faded_box = _FadedBox(
            bbox=measure_box_extent,
            color=color,
            alpha=alpha,
            edge_fade_pt=edge_fade_pt,
            zorder=zorder,
        )
        panel.add_artist(faded_box)
        return faded_box


def add_faded_text_box(
    *,
    panel: manage_figure.Panel,
    text: mpl_text.Text,
    color: color_types.ColorType,
    alpha: float,
    padding_pt: float,
    edge_fade_pt: float,
) -> None:
    """
    Draw a faded box behind `text`, pinned to its anchor point and sized in inches, as the text is.

    Text keeps its size when saving refits the figure, so the box measured now still fits it then.
    """
    figure = layout_figure.get_figure(panels=[panel])
    renderer = layout_figure.get_renderer(figure=figure)
    text_extent = text.get_window_extent(renderer=renderer)
    padding_px = padding_pt * figure.dpi / 72.0
    anchor_px = panel.transAxes.transform(text.get_position())
    lower_corner_inches = (
        numpy.array([text_extent.x0, text_extent.y0]) - padding_px - anchor_px
    ) / figure.dpi
    upper_corner_inches = (
        numpy.array([text_extent.x1, text_extent.y1]) + padding_px - anchor_px
    ) / figure.dpi
    box_bounds = mpl_transforms.Bbox([
        lower_corner_inches,
        upper_corner_inches,
    ])
    ## `transAxes` maps panel fractions to pixels affinely, which is what the translation needs
    axes_transform = typing.cast(mpl_transforms.Affine2DBase, panel.transAxes)
    anchor_translation = mpl_transforms.ScaledTranslation(
        *text.get_position(),
        axes_transform,
    )
    anchored_transform = figure.dpi_scale_trans + anchor_translation
    faded_box = _FadedBox(
        bbox=mpl_transforms.TransformedBbox(
            box_bounds,
            anchored_transform,
        ),
        color=color,
        alpha=alpha,
        edge_fade_pt=edge_fade_pt,
        zorder=_BOX_ZORDER,
    )
    panel.add_artist(faded_box)


## } MODULE
