## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

## personal (remote)
from heimdall import validate_types

##
## === FIGURE LAYOUT
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class FigurePadding:
    """
    Space left clear outside everything a figure draws, in pt.

    The margins of a figure measure how much room the labels need; this says how much to
    leave beyond them. The extent of a label is not knowable before it is drawn, so a
    figure fitted to its contents measures the labels and is given only this one constant.
    """

    left_pt: float = 6.0
    right_pt: float = 6.0
    bottom_pt: float = 6.0
    top_pt: float = 6.0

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


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class FigureWidth:
    """
    How wide a figure is drawn, so that its text is sized for the page.

    Drawing a figure at the width it is printed at means a pt of text is a pt on the page,
    rather than being scaled by however much the document resizes the figure. How that
    width is shared between panels depends on the grid, so it is decided when the figure
    is built rather than here.
    """

    ## the widest a figure may be drawn: the full text width of the document the figures
    ## are bound for, which `width_fraction` then takes a share of
    max_width_cm: float = 16.0
    width_fraction: float = 1.0

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_finite_scalar(
            param=self.max_width_cm,
            param_name="max_width_cm",
            allow_none=False,
            require_positive=True,
            allow_zero=False,
        )
        validate_types.ensure_finite_scalar(
            param=self.width_fraction,
            param_name="width_fraction",
            allow_none=False,
            require_positive=True,
            allow_zero=False,
        )
        if self.width_fraction > 1.0:
            raise ValueError(
                f"`width_fraction` must lie in (0, 1], but got {self.width_fraction}."
                " A figure cannot be drawn wider than the page it sits on.",
            )

    @property
    def width_cm(
        self,
    ) -> float:
        """Width the figure is drawn at, being its share of the widest it may be."""
        return self.width_fraction * self.max_width_cm


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class PanelGaps:
    """
    Space between one pair of neighbouring panels, in pt (1 pt = 1/72 inch).

    In pt for the same reason the margins are: a gap holds the tick and axis labels of
    the panel beside it, and those are measured in pt.
    """

    row_pt: float = 10.0
    col_pt: float = 10.0

    def __post_init__(
        self,
    ) -> None:
        for param_name in (
                "row_pt",
                "col_pt",
        ):
            validate_types.ensure_finite_scalar(
                param=getattr(self, param_name),
                param_name=param_name,
                allow_none=False,
                require_positive=True,
                allow_zero=True,
            )


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class FigureLayout:
    """
    How much of the page a figure takes, and how much of that is left clear around it.

    All three are decisions about where a figure sits on a page, so they travel together.
    How tall a figure is, and how many axes it holds, are decided per figure instead.

    Room for the labels is not among them: how much they need is not knowable until they
    are drawn, so a figure is measured and its margins derived when it is saved.
    """

    figure_width: FigureWidth = FigureWidth()
    figure_padding: FigurePadding = FigurePadding()
    panel_gaps: PanelGaps = PanelGaps()


##
## === COLORBAR LAYOUT
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class ColorbarLayout:
    """
    Where a colorbar sits relative to the panel it describes.

    A colorbar is placed as a panel neighbouring its own, so the space between the two is
    a panel gap: `gap.row_pt` above or below, `gap.col_pt` on the left or right. Left
    unset, it defaults to the gap the figure already spaces its panels by.

    `aspect_ratio` is bar length over thickness, so a bar keeps its proportions whatever
    it describes, rather than thickening as a fixed share of a larger panel group.
    """

    gap: PanelGaps | None = None
    aspect_ratio: float = 15.0

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_finite_scalar(
            param=self.aspect_ratio,
            param_name="aspect_ratio",
            allow_none=False,
            require_positive=True,
            allow_zero=False,
        )


##
## === PAGE WIDTHS
##

## a figure spanning the full text width, and one spanning half of it, which is a single
## column of a two-column page
FULL_PAGE_FIGURE_LAYOUT = FigureLayout(figure_width=FigureWidth(width_fraction=1.0))
HALF_PAGE_FIGURE_LAYOUT = FigureLayout(figure_width=FigureWidth(width_fraction=0.5))

## } MODULE
