## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

## personal (remote)
from heimdall import validate_types

##
## === INTERNAL HELPERS
##


def _check_braces_are_balanced(
    content: str,
) -> bool:
    """`True` iff every `{` is closed by a later `}`; an escaped brace, such as `\\{`, is a printed character and does not count."""
    num_open_braces = 0
    is_escaped = False
    for character in content:
        if is_escaped:
            is_escaped = False
        elif character == "\\":
            is_escaped = True
        elif character == "{":
            num_open_braces += 1
        elif character == "}":
            num_open_braces -= 1
            if num_open_braces < 0:
                return False
    return num_open_braces == 0


##
## === LATEX LABEL
##


@dataclasses.dataclass(frozen=True)
class LatexLabel:
    """
    Raw LaTeX math-mode content, without the surrounding `$` delimiters.

    Combine labels by embedding `.content` into a new `LatexLabel`, then read `.label`
    once, at the point a string actually needs to be handed to a plot.
    """

    content: str

    def __post_init__(
        self,
    ) -> None:
        validate_types.ensure_nonempty_string(
            param=self.content,
            param_name="content",
        )
        if "$" in self.content:
            raise ValueError(
                f"`content` must not include `$`; read `.label` once instead of embedding it; got `{self.content}`.",
            )
        braces_are_balanced = _check_braces_are_balanced(self.content)
        if not braces_are_balanced:
            raise ValueError(f"`content` must have balanced braces; got `{self.content}`.")

    @property
    def label(
        self,
    ) -> str:
        return f"${self.content}$"


##
## === NUMBER FORMATTING
##


def format_power_of_ten(
    value: float,
    *,
    num_significant_digits: int = 3,
) -> LatexLabel:
    """Write `value` as `a \\times 10^{b}`, dropping trailing zeros in `a` and the `1 \\times` when `a` is one."""
    validate_types.ensure_finite_scalar(
        param=value,
        param_name="value",
    )
    if value == 0:
        raise ValueError("`value` must be nonzero; zero has no power of ten.")
    validate_types.ensure_finite_int(
        param=num_significant_digits,
        param_name="num_significant_digits",
        require_positive=True,
        allow_zero=False,
    )
    scientific_string = f"{value:.{num_significant_digits - 1}e}"
    mantissa_string, exponent_string = scientific_string.split("e")
    if "." in mantissa_string:
        mantissa_string = mantissa_string.rstrip("0").rstrip(".")
    exponent = int(exponent_string)
    if mantissa_string == "1":
        content = f"10^{{{exponent}}}"
    elif mantissa_string == "-1":
        content = f"-10^{{{exponent}}}"
    else:
        content = rf"{mantissa_string} \times 10^{{{exponent}}}"
    return LatexLabel(content=content)


## } MODULE
