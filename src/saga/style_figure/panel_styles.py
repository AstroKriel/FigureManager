## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

## third-party
from matplotlib import typing as mpl_typing

## personal (remote)
from heimdall import validate_types

## local
from saga import box_positions

##
## === MARKS THAT DRAW DATA
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class ArtistParams:
    """
    The marks that draw the data, in pt: lines, markers, and marker edges.

    Narrower than what Matplotlib calls an artist, which is anything drawable; text,
    the panel frame, and the legend are each styled by their own group.

    These are chosen for the medium a figure is bound for rather than derived from its
    size, so a wider figure keeps the same stroke weights: a pt stays a pt.
    """

    line_width_pt: float = 0.9
    marker_size_pt: float = 5.0
    marker_edge_width_pt: float = 0.6

    def __post_init__(
        self,
    ) -> None:
        ## a mark is turned off by giving it no width, so zero is allowed and only a negative is not
        for param_name in (
                "line_width_pt",
                "marker_size_pt",
                "marker_edge_width_pt",
        ):
            validate_types.ensure_finite_scalar(
                param=getattr(self, param_name),
                param_name=param_name,
                allow_none=False,
                require_positive=True,
                allow_zero=True,
            )

    def as_rc_params(
        self,
    ) -> dict[mpl_typing.RcKeyType, object]:
        """Map each mark onto the Matplotlib rcParams that consume it."""
        return {
            "lines.linewidth": self.line_width_pt,
            "lines.markersize": self.marker_size_pt,
            ## an edge holds a marker rather than being it, so it is drawn lighter than the
            ## data line; left unset Matplotlib would outweigh that line instead
            "lines.markeredgewidth": self.marker_edge_width_pt,
        }


##
## === PANEL FRAME
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class FrameParams:
    """
    Panel furniture, in pt: frame, ticks, and the gaps around their labels.

    `line_width_pt` covers the frame, ticks, and any text box; none of them are the data.

    Gaps chain instead of sharing an edge: frame -> `tick_label_gap_pt` -> tick labels ->
    `axis_label_gap_pt` -> axis label. A longer tick label pushes the axis label out on
    its own. `ticks_point_inward` takes tick length from the panel, not the margin.
    """

    line_width_pt: float = 0.4
    major_tick_length_pt: float = 3.0
    minor_tick_length_pt: float = 1.6
    tick_label_gap_pt: float = 2.5
    axis_label_gap_pt: float = 3.0
    ticks_point_inward: bool = True
    ticks_on_all_sides: bool = True
    show_minor_ticks: bool = True

    def __post_init__(
        self,
    ) -> None:
        ## a frame with no ticks asks for a length of zero, so only a negative is refused
        for param_name in (
                "line_width_pt",
                "major_tick_length_pt",
                "minor_tick_length_pt",
                "tick_label_gap_pt",
                "axis_label_gap_pt",
        ):
            validate_types.ensure_finite_scalar(
                param=getattr(self, param_name),
                param_name=param_name,
                allow_none=False,
                require_positive=True,
                allow_zero=True,
            )

    def as_rc_params(
        self,
    ) -> dict[mpl_typing.RcKeyType, object]:
        """Map each part of the frame onto the Matplotlib rcParams that consume it."""
        if self.ticks_point_inward:
            tick_direction = "in"
        else:
            tick_direction = "out"
        return {
            "axes.linewidth": self.line_width_pt,
            ## a box drawn around text is furniture too, and the Matplotlib default of 1.0
            ## would outweigh both the frame and the data
            "patch.linewidth": self.line_width_pt,
            "xtick.major.width": self.line_width_pt,
            "ytick.major.width": self.line_width_pt,
            "xtick.minor.width": self.line_width_pt,
            "ytick.minor.width": self.line_width_pt,
            "xtick.major.size": self.major_tick_length_pt,
            "ytick.major.size": self.major_tick_length_pt,
            "xtick.minor.size": self.minor_tick_length_pt,
            "ytick.minor.size": self.minor_tick_length_pt,
            "xtick.major.pad": self.tick_label_gap_pt,
            "ytick.major.pad": self.tick_label_gap_pt,
            "xtick.minor.pad": self.tick_label_gap_pt,
            "ytick.minor.pad": self.tick_label_gap_pt,
            ## measured against the frame rather than the text, so it sits here
            "axes.labelpad": self.axis_label_gap_pt,
            "xtick.direction": tick_direction,
            "ytick.direction": tick_direction,
            "xtick.top": self.ticks_on_all_sides,
            "ytick.right": self.ticks_on_all_sides,
            "xtick.minor.visible": self.show_minor_ticks,
            "ytick.minor.visible": self.show_minor_ticks,
        }


##
## === LEGEND
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class LegendParams:
    """
    Where a legend sits and how tightly it is packed.

    The five spacings are each measured in em, a multiple of the text size the legend
    uses, as Matplotlib measures them, so they hold their proportions as the text size
    changes.
    """

    entry_row_gap_em: float = 0.2
    entry_col_gap_em: float = 2.0
    entry_text_gap_em: float = 0.8
    frame_margin_em: float = 0.4
    edge_gap_em: float = 0.5
    position: box_positions.Positions.PositionLike = box_positions.Positions.Corner.BottomRight
    show_frame: bool = False

    def __post_init__(
        self,
    ) -> None:
        ## a legend packed hard against its anchor asks for gaps of zero, so only a negative is refused
        for param_name in (
                "entry_row_gap_em",
                "entry_col_gap_em",
                "entry_text_gap_em",
                "frame_margin_em",
                "edge_gap_em",
        ):
            validate_types.ensure_finite_scalar(
                param=getattr(self, param_name),
                param_name=param_name,
                allow_none=False,
                require_positive=True,
                allow_zero=True,
            )
        box_positions.ensure_mpl_anchor(
            position=self.position,
            param_name="position",
        )

    def as_rc_params(
        self,
    ) -> dict[mpl_typing.RcKeyType, object]:
        """Map the legend style onto the Matplotlib rcParams that consume it."""
        return {
            "legend.labelspacing": self.entry_row_gap_em,
            "legend.columnspacing": self.entry_col_gap_em,
            "legend.handletextpad": self.entry_text_gap_em,
            "legend.borderpad": self.frame_margin_em,
            "legend.borderaxespad": self.edge_gap_em,
            "legend.loc": box_positions.as_mpl_anchor(position=self.position).value,
            "legend.frameon": self.show_frame,
        }


## } MODULE
