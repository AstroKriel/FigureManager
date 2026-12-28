## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

## third-party
import matplotlib

from matplotlib import typing as mpl_typing

## local
from saga.style_figure import (
    color_themes,
    page_layouts,
    panel_styles,
    save_styles,
    text_styles,
)

##
## === FULL STYLE
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class FigureParams:
    """
    Every choice that styles a figure, gathered so one value describes the whole style.

    The groups are listed in three tiers, and defined above in the same order:

        1. the theme and the typesetting, which colour and set everything else
        2. the five that each know the rcParams they produce
        3. the two layouts, which saga reads itself rather than handing to Matplotlib
    """

    theme: color_themes.Theme = color_themes.Theme.LIGHT
    latex_params: text_styles.LatexParams = text_styles.LatexParams()
    text_size_params: text_styles.TextSizeParams = text_styles.TextSizeParams()
    artist_params: panel_styles.ArtistParams = panel_styles.ArtistParams()
    frame_params: panel_styles.FrameParams = panel_styles.FrameParams()
    legend_params: panel_styles.LegendParams = panel_styles.LegendParams()
    save_params: save_styles.SaveParams = save_styles.SaveParams()
    figure_layout: page_layouts.FigureLayout = page_layouts.FULL_PAGE_FIGURE_LAYOUT
    colorbar_layout: page_layouts.ColorbarLayout = page_layouts.ColorbarLayout()

    @property
    def theme_params(
        self,
    ) -> color_themes.ThemeParams:
        """The colours the chosen theme sets, for what saga draws itself."""
        return color_themes.THEMES[self.theme]

    def as_rc_params(
        self,
    ) -> dict[mpl_typing.RcKeyType, object]:
        """
        Gather the rcParams every group produces.

        No two groups write the same key, so they are gathered in the order the fields are
        listed rather than in one that would decide who wins. A theme sets only colours,
        which is what keeps switching between them symmetric: applying a Matplotlib style
        sheet instead would change keys no theme sets back.
        """
        return {
            **self.theme_params.as_rc_params(),
            **self.latex_params.as_rc_params(),
            **self.text_size_params.as_rc_params(),
            **self.artist_params.as_rc_params(),
            **self.frame_params.as_rc_params(),
            **self.legend_params.as_rc_params(),
            **self.save_params.as_rc_params(),
        }


##
## === ACTIVE STYLE
##

_active_figure_params: FigureParams | None = None


def get_figure_params() -> FigureParams:
    """
    The parameters set by the most recent `set_figure_params` call.

    Read them here rather than from the store, which `set_figure_params` owns: it also
    pushes the rc-bearing groups into Matplotlib, so writing the store alone leaves the
    two disagreeing. Figures already built keep the layout they were built with.
    """
    if _active_figure_params is None:
        return FigureParams()
    else:
        return _active_figure_params


##
## === STYLE SELECTION
##


def set_figure_params(
    *,
    figure_params: FigureParams | None = None,
) -> None:
    """
    Apply `figure_params` to the global Matplotlib rcParams, and make it the active style.

    Figures made afterwards take their layout from it. To change one part of the style,
    build on what is already active: `dataclasses.replace(get_figure_params(), ...)`.
    """
    global _active_figure_params
    if figure_params is None:
        figure_params = FigureParams()
    _active_figure_params = figure_params
    matplotlib.rcParams.update(figure_params.as_rc_params())


## } MODULE
