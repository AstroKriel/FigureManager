## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses
import enum

from collections import abc as collections_abc

## third-party
import cycler

from matplotlib import typing as mpl_typing

## personal (remote)
from heimdall import validate_types

##
## === COLOR THEMES
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class ThemeParams:
    """
    Theme colours, named for what they colour rather than their rcParams key; `color_sequence`
    is the list successive artists cycle through when given no colour of their own.
    """

    background_color: str
    foreground_color: str
    tick_color: str
    grid_color: str
    grid_alpha: float
    color_sequence: tuple[str, ...]

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_in_bounds(
            param=self.grid_alpha,
            param_name="grid_alpha",
            allow_none=False,
            min_value=0.0,
            max_value=1.0,
        )
        validate_types.ensure_tuple_of_strings(
            param=self.color_sequence,
            param_name="color_sequence",
            allow_none=False,
        )
        if not self.color_sequence:
            raise ValueError(
                "`color_sequence` must name at least one colour,"
                " since it is what an artist given no colour of its own falls back to.",
            )

    def as_rc_params(
        self,
    ) -> dict[mpl_typing.RcKeyType, object]:
        """Map each colour onto the Matplotlib rcParams that consume it."""
        return {
            "figure.facecolor": self.background_color,
            "axes.facecolor": self.background_color,
            "savefig.facecolor": self.background_color,
            "figure.edgecolor": self.background_color,
            "patch.edgecolor": self.foreground_color,
            "lines.color": self.foreground_color,
            "axes.edgecolor": self.foreground_color,
            "axes.labelcolor": self.foreground_color,
            "text.color": self.foreground_color,
            "axes.titlecolor": self.foreground_color,
            "xtick.color": self.tick_color,
            "ytick.color": self.tick_color,
            "grid.color": self.grid_color,
            "grid.alpha": self.grid_alpha,
            "axes.prop_cycle": cycler.cycler(color=list(self.color_sequence)),
        }


LIGHT_THEME_PARAMS = ThemeParams(
    background_color="white",
    foreground_color="#222222",
    tick_color="#333333",
    grid_color="#dddddd",
    grid_alpha=0.6,
    color_sequence=(
        "#1f77b4",
        "#2ca02c",
        "#d62728",
        "#ff7f0e",
        "#9467bd",
        "#17becf",
        "#8c564b",
        "#e377c2",
        "#7f7f7f",
        "#bcbd22",
    ),
)

DARK_THEME_PARAMS = ThemeParams(
    background_color="#0b0b0e",
    foreground_color="#e6e6e6",
    tick_color="#cfcfd2",
    grid_color="#2e2e35",
    grid_alpha=0.3,
    color_sequence=(
        "#7aa2f7",
        "#9ece6a",
        "#f7768e",
        "#e0af68",
        "#bb9af7",
        "#7dcfff",
        "#f6bd60",
        "#c0caf5",
        "#89ddff",
        "#ff9e64",
    ),
)


class Theme(enum.Enum):
    """Available Matplotlib color themes."""

    LIGHT = "light"
    DARK = "dark"


THEMES: collections_abc.Mapping[Theme, ThemeParams] = {
    Theme.LIGHT: LIGHT_THEME_PARAMS,
    Theme.DARK: DARK_THEME_PARAMS,
}

## } MODULE
