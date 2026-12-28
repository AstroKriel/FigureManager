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
from huginn import manage_log

## local
from saga.style_figure import figure_units

##
## === SAVED FILES
##


@dataclasses.dataclass(
    frozen=True,
    kw_only=True,
)
class SaveParams:
    """
    How a figure is written to file.

    `crop_to_ink` is off by default, and deliberately: cropping makes the saved file a
    different size from the figure that was asked for, which is what page anchoring
    exists to prevent.
    """

    pixels_per_cm: float = figure_units.DEFAULT_PIXELS_PER_CM
    crop_to_ink: bool = False
    ink_margin_cm: float = 0.0
    transparent_background: bool = False

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_finite_scalar(
            param=self.pixels_per_cm,
            param_name="pixels_per_cm",
            allow_none=False,
            require_positive=True,
            allow_zero=False,
        )
        validate_types.ensure_finite_scalar(
            param=self.ink_margin_cm,
            param_name="ink_margin_cm",
            allow_none=False,
            require_positive=True,
            allow_zero=True,
        )
        if self.crop_to_ink:
            manage_log.log_outcome(
                "`crop_to_ink` makes the saved file the size of its ink, not the size the"
                " figure was asked for, so its text will no longer sit at the pt size the"
                " page expects. Widen the margins instead of cropping.",
                status=manage_log.OutcomeStatus.WARNING,
            )

    def as_rc_params(
        self,
    ) -> dict[mpl_typing.RcKeyType, object]:
        """Map the save style onto the Matplotlib rcParams that consume it."""
        if self.crop_to_ink:
            savefig_bbox = "tight"
        else:
            savefig_bbox = None
        return {
            "savefig.dpi": self.pixels_per_cm * figure_units.CM_PER_INCH,
            "savefig.bbox": savefig_bbox,
            "savefig.pad_inches": self.ink_margin_cm / figure_units.CM_PER_INCH,
            "savefig.transparent": self.transparent_background,
        }


## } MODULE
