## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

## third-party
from matplotlib import figure as mpl_figure

## personal (remote)
from heimdall import validate_types

## local
from saga import style_figure

##
## === DATA TYPES
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class BoxShape:
    """Width and height of a rectangle (in cm)."""

    width_cm: float
    height_cm: float

    def __post_init__(
        self,
    ) -> None:
        for param_name in (
                "width_cm",
                "height_cm",
        ):
            validate_types.ensure_finite_scalar(
                param=getattr(self, param_name),
                param_name=param_name,
                allow_none=False,
                require_positive=True,
                allow_zero=False,
            )

    @property
    def as_mpl_shape(
        self,
    ) -> tuple[float, float]:
        """The pair, width first and in inches, in the order the Matplotlib `figsize` argument wants."""
        return (
            self.width_cm / style_figure.CM_PER_INCH,
            self.height_cm / style_figure.CM_PER_INCH,
        )

    @property
    def aspect_ratio(
        self,
    ) -> float:
        """Width over height."""
        return self.width_cm / self.height_cm


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class FigureSize:
    """The current size of a figure (in pt)."""

    figure: mpl_figure.Figure

    @property
    def width_pt(
        self,
    ) -> float:
        return style_figure.PT_PER_INCH * float(self.figure.get_size_inches()[0])

    @property
    def height_pt(
        self,
    ) -> float:
        return style_figure.PT_PER_INCH * float(self.figure.get_size_inches()[1])


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class FigureMargins:
    """Space between the figure edge and the axes (in pt; 1 pt = 1/72 inch)."""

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


## zero margin lets every panel start as large as possible, so its ticks come from a fixed size
INITIAL_FIGURE_MARGINS: FigureMargins = FigureMargins(
    left_pt=0.0,
    right_pt=0.0,
    bottom_pt=0.0,
    top_pt=0.0,
)


##
## === MARGINS AND GAPS
##


def set_figure_margins(
    *,
    figure: mpl_figure.Figure,
    figure_shape: BoxShape,
    figure_margins: FigureMargins,
) -> None:
    """
    Leave `figure_margins` clear around the panels in `figure`.

    Margins are in pt; `figure_shape` converts them to the fractions Matplotlib places
    panels with.
    """
    figure_width_pt = style_figure.PT_PER_CM * figure_shape.width_cm
    figure_height_pt = style_figure.PT_PER_CM * figure_shape.height_cm
    if (figure_margins.left_pt + figure_margins.right_pt) >= figure_width_pt:
        raise ValueError(
            f"margins `left_pt` + `right_pt` ({figure_margins.left_pt + figure_margins.right_pt} pt)"
            f" leave no room for the panels in a figure {figure_width_pt:.1f} pt wide.",
        )
    if (figure_margins.bottom_pt + figure_margins.top_pt) >= figure_height_pt:
        raise ValueError(
            f"margins `bottom_pt` + `top_pt` ({figure_margins.bottom_pt + figure_margins.top_pt} pt)"
            f" leave no room for the panels in a figure {figure_height_pt:.1f} pt tall.",
        )
    ## Matplotlib positions panels from the left and bottom edges of the figure; the right
    ## and top margins are measured back from the far edge
    left_position = figure_margins.left_pt / figure_width_pt
    right_position = 1.0 - (figure_margins.right_pt / figure_width_pt)
    bottom_position = figure_margins.bottom_pt / figure_height_pt
    top_position = 1.0 - (figure_margins.top_pt / figure_height_pt)
    figure.subplots_adjust(
        left=left_position,
        right=right_position,
        bottom=bottom_position,
        top=top_position,
    )


def _compute_mpl_panel_gap(
    *,
    param_name: str,
    panel_gap_pt: float,
    figure_length_pt: float,
    margin_lo_pt: float,
    margin_hi_pt: float,
    num_panels: int,
) -> float:
    """
    Convert the gap between two panels (in pt) into the fraction of a panel Matplotlib wants.

    Matplotlib measures a gap against the panel beside it. The panels share whatever the
    margins leave, so a gap comes out of that length before the panels do.
    """
    total_gap_pt = panel_gap_pt * (num_panels - 1)
    total_length_pt = figure_length_pt - margin_lo_pt - margin_hi_pt
    if total_gap_pt >= total_length_pt:
        raise ValueError(
            f"`{param_name}` ({panel_gap_pt} pt) leaves no room for {num_panels} panels"
            f" in the {total_length_pt:.1f} pt the margins leave.",
        )
    panel_length_pt = (total_length_pt - total_gap_pt) / num_panels
    return panel_gap_pt / panel_length_pt


def set_panel_gaps(
    *,
    figure: mpl_figure.Figure,
    figure_shape: BoxShape,
    figure_margins: FigureMargins,
    num_panel_rows: int,
    num_panel_cols: int,
    panel_row_gap_pt: float,
    panel_col_gap_pt: float,
) -> None:
    """
    Leave `panel_row_gap_pt` and `panel_col_gap_pt` between each pair of panels in `figure`.

    Gaps are in pt like the margins, since a gap holds the tick and axis labels of the
    neighbouring panel; `figure_shape` and `figure_margins` give the length they are
    measured in.
    """
    figure_width_pt = style_figure.PT_PER_CM * figure_shape.width_cm
    figure_height_pt = style_figure.PT_PER_CM * figure_shape.height_cm
    figure.subplots_adjust(
        wspace=_compute_mpl_panel_gap(
            param_name="panel_col_gap_pt",
            panel_gap_pt=panel_col_gap_pt,
            figure_length_pt=figure_width_pt,
            margin_lo_pt=figure_margins.left_pt,
            margin_hi_pt=figure_margins.right_pt,
            num_panels=num_panel_cols,
        ),
        hspace=_compute_mpl_panel_gap(
            param_name="panel_row_gap_pt",
            panel_gap_pt=panel_row_gap_pt,
            figure_length_pt=figure_height_pt,
            margin_lo_pt=figure_margins.bottom_pt,
            margin_hi_pt=figure_margins.top_pt,
            num_panels=num_panel_rows,
        ),
    )


## } MODULE
