## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses
import math
import shutil

## third-party
from matplotlib import typing as mpl_typing

## personal (remote)
from heimdall import validate_types

##
## === TYPESETTING
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class LatexParams:
    """
    How the text of a figure is typeset, when LaTeX sets it.

    `use_tex` routes every string through LaTeX rather than the mathtext Matplotlib
    provides on its own, so a figure is set in the same face as the document it is bound
    for. Plain strings then come out upright and `$...$` italic, which is why words read
    heavier than maths.

    `font_package` names the face the document loads; `font_family` picks which shape of
    that face text is set in. `math_packages` are bare package names the labels need, so
    a package that takes options does not belong here.
    """

    use_tex: bool = True
    font_package: str = "lmodern"
    font_family: str = "serif"
    math_packages: tuple[str, ...] = ("amsmath", )

    def _get_packages(
        self,
    ) -> str:
        """The `\\usepackage` lines, the face first so the maths is set to match it."""
        return "\n".join(
            f"\\usepackage{{{package_name}}}" for package_name in (self.font_package, *self.math_packages)
            if package_name
        )

    def as_rc_params(
        self,
    ) -> dict[mpl_typing.RcKeyType, object]:
        """
        Map the typesetting onto the Matplotlib rcParams that consume it.

        LaTeX is only requested when installed; otherwise the figure falls back to the
        mathtext Matplotlib provides, rather than not drawing text at all. The face is
        set regardless, since that shapes the text rather than typesets it.
        """
        available_and_requested = self.use_tex and (shutil.which("latex") is not None)
        if available_and_requested:
            latex_preamble = self._get_packages()
        else:
            latex_preamble = ""
        return {
            "font.family": self.font_family,
            "text.usetex": available_and_requested,
            "text.latex.preamble": latex_preamble,
        }


##
## === FONT SIZES
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class TextSizeParams:
    """
    Point sizes for each kind of text that appears on a figure.

    A single scale sets every size: `largest_size_pt` is the biggest text on the figure, and
    each kind of text sits some number of steps down from it. Each kind is named by what
    it does rather than by how big it is, so moving one leaves the others where they are.

    `size_ratio` sets how far apart the steps are: raise it for a stronger hierarchy,
    lower it for a flatter one. Each `*_level` is how many steps down that kind of text
    sits, and levels need not be whole steps.
    """

    largest_size_pt: float = 12.0
    size_ratio: float = 1.16
    axis_label_level: float = 0.0
    tick_label_level: float = 2.0
    annotation_level: float = 2.0
    legend_level: float = 1.0

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_finite_scalar(
            param=self.largest_size_pt,
            param_name="largest_size_pt",
            allow_none=False,
            require_positive=True,
            allow_zero=False,
        )
        validate_types.ensure_finite_scalar(
            param=self.size_ratio,
            param_name="size_ratio",
            allow_none=False,
        )
        if not (self.size_ratio > 1):
            raise ValueError(
                f"`size_ratio` must be greater than one, but got {self.size_ratio}."
                " A ratio of one or less would step text up rather than down.",
            )
        for param_name in (
                "axis_label_level",
                "tick_label_level",
                "annotation_level",
                "legend_level",
        ):
            validate_types.ensure_finite_scalar(
                param=getattr(self, param_name),
                param_name=param_name,
                allow_none=False,
                require_positive=True,
                allow_zero=True,
            )

    @property
    def axis_label_size_pt(
        self,
    ) -> float:
        return self.compute_size_at_level(level=self.axis_label_level)

    @property
    def tick_label_size_pt(
        self,
    ) -> float:
        return self.compute_size_at_level(level=self.tick_label_level)

    @property
    def annotation_size_pt(
        self,
    ) -> float:
        return self.compute_size_at_level(level=self.annotation_level)

    @property
    def legend_size_pt(
        self,
    ) -> float:
        return self.compute_size_at_level(level=self.legend_level)

    def compute_size_at_level(
        self,
        *,
        level: float,
    ) -> float:
        """
        Point size of text sitting `level` steps below `largest_size`.

        Levels need not be whole steps, so a one-off label that wants to sit between two
        of the named kinds of text can ask for the size in between.
        """
        validate_types.ensure_finite_scalar(
            param=level,
            param_name="level",
            allow_none=False,
            require_positive=True,
            allow_zero=True,
        )
        return self.largest_size_pt * self.size_ratio**(-level)

    def compute_level_at_size(
        self,
        *,
        text_size_pt: float,
    ) -> float:
        """
        Level that `text_size_pt` sits at, inverting `compute_size_at_level`.

        Sizes are set by level rather than in pt, so asking for a size a little under one of
        the named kinds of text means finding the level it falls at.
        """
        validate_types.ensure_finite_scalar(
            param=text_size_pt,
            param_name="text_size_pt",
            allow_none=False,
            require_positive=True,
            allow_zero=False,
        )
        if text_size_pt > self.largest_size_pt:
            raise ValueError(
                f"`text_size_pt` ({text_size_pt}) is larger than `largest_size_pt` ({self.largest_size_pt}),"
                " and no text may be larger than that.",
            )
        return math.log(self.largest_size_pt / text_size_pt) / math.log(self.size_ratio)

    def as_rc_params(
        self,
    ) -> dict[mpl_typing.RcKeyType, object]:
        """Map each kind of text onto the Matplotlib rcParams that consume it."""
        return {
            "font.size": self.axis_label_size_pt,
            "axes.labelsize": self.axis_label_size_pt,
            ## figure-level x/y labels shared across a grid of axes
            "figure.labelsize": self.axis_label_size_pt,
            ## titles are not used, but a stray one should match the labels rather than
            ## fall back to the Matplotlib default of larger-than-everything
            "axes.titlesize": self.axis_label_size_pt,
            "figure.titlesize": self.axis_label_size_pt,
            "xtick.labelsize": self.tick_label_size_pt,
            "ytick.labelsize": self.tick_label_size_pt,
            "legend.fontsize": self.legend_size_pt,
        }


## } MODULE
