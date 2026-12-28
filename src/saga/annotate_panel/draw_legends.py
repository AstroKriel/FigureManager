## { MODULE

##
## === DEPENDENCIES
##

## third-party
from matplotlib import legend as mpl_legend
from matplotlib import lines as mpl_lines
from matplotlib import typing as mpl_typing

## personal (remote)
from heimdall import validate_types

## local
from saga import (
    box_positions,
    manage_figure,
    style_figure,
)
from saga.annotate_panel import color_types

##
## === CONSTANTS
##

_VALID_MARKERS: list[str] = [
    ".",  # point
    "o",  # circle
    "s",  # square
    "D",  # diamond
    "^",  # triangle up
    "v",  # triangle down
]
_VALID_LINES: list[mpl_typing.LineStyleType] = [
    "-",  # solid
    "--",  # dashed
    "-.",  # dash-dot
    ":",  # dotted
]

##
## === LEGENDS
##


def add_custom_legend(
    *,
    panel: manage_figure.Panel,
    artists: list[str | None],
    labels: list[str],
    colors: list[color_types.ColorType],
    marker_size_pt: float | None = None,
    markers_are_open: bool = False,
    line_width_pt: float | None = None,
    text_size_pt: float | None = None,
    text_color: color_types.ColorType | None = None,
    anchor_point_fraction: tuple[float, float] = (1.0, 1.0),
    anchor_at_corner: box_positions.Positions.PositionLike = box_positions.Positions.Corner.TopRight,
    frame_alpha: float = 0.0,
    num_legend_columns: int = 1,
    entry_col_gap_em: float | None = None,
    edge_gap_em: float | None = None,
    marker_first: bool = True,
    figure_params: style_figure.FigureParams | None = None,
) -> mpl_legend.Legend:
    """
    Add a custom legend to a panel, built from explicit style strings rather than plot handles.

    Each entry in `artists` is a marker (e.g. "o", "s"), a line style (e.g. "-", "--"), or
    `None` for an entry that is text alone, paired with the corresponding entry in `labels`
    and `colors`. Every entry carries a colour: it draws the swatch where there is one, and
    the label itself where there is not, so a legend can key shapes and colours separately.
    Markers are filled with their colour and edged in the foreground colour, or with
    `markers_are_open` drawn hollow and edged in their colour. A legend frame is drawn when
    `frame_alpha > 0`.

    Everything left unset is taken from the active style: the text size, the colours, the
    gap between columns, the gap between the legend and the panel edges at its anchor, and
    the marker and line sizes the data is drawn with, so a swatch matches what it stands
    for. How tightly the legend packs is left to Matplotlib to read
    from the rcParams the style sets, except that a legend whose swatches are all markers
    gets a swatch column as wide as one marker.
    """
    if figure_params is None:
        figure_params = style_figure.get_figure_params()
    text_size_params = figure_params.text_size_params
    artist_params = figure_params.artist_params
    theme_params = figure_params.theme_params
    if text_size_pt is None:
        text_size_pt = text_size_params.legend_size_pt
    if text_color is None:
        text_color = theme_params.foreground_color
    if marker_size_pt is None:
        marker_size_pt = artist_params.marker_size_pt
    if line_width_pt is None:
        line_width_pt = artist_params.line_width_pt
    if entry_col_gap_em is None:
        entry_col_gap_em = figure_params.legend_params.entry_col_gap_em
    if edge_gap_em is None:
        edge_gap_em = figure_params.legend_params.edge_gap_em
    ## validate parallel lists; an artist may be None, for an entry that is text alone
    validate_types.ensure_sequence(
        param=artists,
        param_name="artists",
        valid_seq_types=list,
        valid_elem_types=(str, type(None)),
    )
    validate_types.ensure_list_of_strings(
        param=labels,
        param_name="labels",
    )
    validate_types.ensure_sequence(
        param=colors,
        param_name="colors",
        valid_seq_types=list,
        valid_elem_types=(str, tuple),
    )
    if len(artists) != len(labels) or len(artists) != len(colors):
        raise ValueError("`artists`, `labels`, and `colors` must all have the same length.")
    ## validate frame opacity; frame is skipped when alpha is zero
    validate_types.ensure_in_bounds(
        param=frame_alpha,
        param_name="frame_alpha",
        allow_none=False,
        min_value=0.0,
        max_value=1.0,
    )
    ## validate anchor position in panel coordinates [0, 1]
    validate_types.ensure_tuple_of_numbers(
        param=anchor_point_fraction,
        param_name="anchor_point_fraction",
        seq_length=2,
    )
    validate_types.ensure_in_bounds(
        param=anchor_point_fraction[0],
        param_name="anchor_point_fraction[0]",
        allow_none=False,
        min_value=0.0,
        max_value=1.0,
    )
    validate_types.ensure_in_bounds(
        param=anchor_point_fraction[1],
        param_name="anchor_point_fraction[1]",
        allow_none=False,
        min_value=0.0,
        max_value=1.0,
    )
    anchor_at_corner = box_positions.as_mpl_anchor(position=anchor_at_corner)
    ## build artist handles from style strings, and colour each label by whether its entry
    ## draws a swatch to carry the colour instead
    artists_to_draw = []
    label_colors: list[color_types.ColorType] = []
    for artist, color in zip(artists, colors):
        if artist is not None:
            label_color = text_color
        else:
            label_color = color
        label_colors.append(label_color)
        if artist is None:
            artist_to_draw = mpl_lines.Line2D(
                [0],
                [0],
                linestyle="",
                marker="",
            )
        elif (artist in _VALID_MARKERS) and markers_are_open:
            artist_to_draw = mpl_lines.Line2D(
                [0],
                [0],
                marker=artist,
                linewidth=0,
                markerfacecolor="none",
                markeredgecolor=color,
                markersize=marker_size_pt,
            )
        elif artist in _VALID_MARKERS:
            artist_to_draw = mpl_lines.Line2D(
                [0],
                [0],
                marker=artist,
                color=color,
                linewidth=0,
                markeredgecolor=theme_params.foreground_color,
                markersize=marker_size_pt,
            )
        elif artist in _VALID_LINES:
            artist_to_draw = mpl_lines.Line2D(
                [0],
                [0],
                linestyle=artist,
                color=color,
                linewidth=line_width_pt,
            )
        else:
            raise ValueError(
                f"artist `{artist}` is not a recognized marker or line style.\n"
                f"\t- valid markers: {_VALID_MARKERS}.\n"
                f"\t- valid line styles: {_VALID_LINES}.\n"
                "\t- use `None` for an entry that is text alone.",
            )
        artists_to_draw.append(artist_to_draw)
    ## Matplotlib holds the handle column open at its configured width whatever the handle
    ## draws, so close it when no entry has a swatch to put there, and narrow it to one
    ## marker (in units of the text size) when every swatch is a marker; None leaves both
    ## to the rcParams the style sets
    has_no_swatches = all(artist is None for artist in artists)
    has_only_marker_swatches = all((artist is None) or (artist in _VALID_MARKERS) for artist in artists)
    if has_no_swatches:
        handle_length = 0.0
        handle_gap = 0.0
    elif has_only_marker_swatches:
        handle_length = marker_size_pt / text_size_pt
        handle_gap = None
    else:
        handle_length = None
        handle_gap = None
    ## draw legend; use Legend directly so multiple legends can coexist on the same panel
    legend = mpl_legend.Legend(
        panel,
        handles=artists_to_draw,
        labels=labels,
        bbox_to_anchor=anchor_point_fraction,
        loc=anchor_at_corner.value,
        fontsize=text_size_pt,
        labelcolor=label_colors,
        frameon=(frame_alpha > 0.0),
        framealpha=frame_alpha,
        facecolor=theme_params.background_color,
        edgecolor=theme_params.foreground_color,
        ncol=num_legend_columns,
        columnspacing=entry_col_gap_em,
        borderaxespad=edge_gap_em,
        markerfirst=marker_first,
        handlelength=handle_length,
        handletextpad=handle_gap,
    )
    panel.add_artist(legend)
    return legend


## } MODULE
