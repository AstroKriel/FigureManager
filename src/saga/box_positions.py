## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from enum import Enum
from typing import TypeAlias, cast

## personal (remote)
from heimdall import validate_enums

##
## === POSITIONS
##


class Positions:
    """
    Public namespace for box position enums; use for both type annotations and value selection.

    For mpl-specific usage, prefer `MPLPositions`, which pre-filters members to what each mpl
    parameter actually accepts.
    """

    PositionLike: TypeAlias = validate_enums.EnumMemberLike

    class Center(str, Enum):
        Center = "center"

    class Corner(str, Enum):
        TopLeft = "upper left"
        TopRight = "upper right"
        BottomLeft = "lower left"
        BottomRight = "lower right"

    class Edge(str, Enum):
        Top = "upper center"
        Left = "center left"
        Right = "center right"
        Bottom = "lower center"

    class Side(str, Enum):
        Top = "top"
        Left = "left"
        Right = "right"
        Bottom = "bottom"


##
## === MPL POSITIONS
##


class MPLPositions:
    """
    `Positions` organised by mpl parameter concept.

    Use instead of `Positions` when selecting a value for a specific mpl parameter; the
    sub-class pre-filters members to what that parameter actually accepts, so no knowledge
    of the underlying geometry types is required.
    """

    class Anchor:
        """Valid positions for mpl `loc`."""

        Corner = Positions.Corner
        Edge = Positions.Edge
        Center = Positions.Center

    class Align:
        """Valid positions for mpl `ha` and `va` (text horizontal and vertical alignment)."""

        Side = Positions.Side
        Center = Positions.Center


##
## === TYPE ALIASES
## mpl-specific subsets; private because callers select from Positions.* members.
##

_AnchorLike: TypeAlias = Positions.Corner | Positions.Edge | Positions.Center
_AlignLike: TypeAlias = Positions.Side | Positions.Center

##
## === RUNTIME TYPES
## derived from `Positions` for isinstance-based validation inside `ensure_*`/`as_*`.
##


class RuntimeTypes:
    """Runtime type tuples derived from `Positions` for `isinstance`-based validation."""

    class Box:
        """Runtime types for box geometry position enums."""

        Center = validate_enums.as_enum_type_tuple(Positions.Center)
        Corner = validate_enums.as_enum_type_tuple(Positions.Corner)
        Edge = validate_enums.as_enum_type_tuple(Positions.Edge)
        Side = validate_enums.as_enum_type_tuple(Positions.Side)

    class MPL:
        """Runtime types for matplotlib anchor and alignment position enums."""

        AnchorLike = validate_enums.as_enum_type_tuple(type_hint=_AnchorLike)
        AlignLike = validate_enums.as_enum_type_tuple(type_hint=_AlignLike)


##
## === BOX RULES
##


def ensure_box_corner(
    corner: Positions.PositionLike,
    *,
    param_name: str = "<param>",
) -> None:
    """Ensure `corner` is a valid box corner position."""
    validate_enums.ensure_valid_member(
        member=corner,
        valid_enums=RuntimeTypes.Box.Corner,
        param_name=param_name,
    )


def ensure_box_edge(
    edge: Positions.PositionLike,
    *,
    param_name: str = "<param>",
) -> None:
    """Ensure `edge` is a valid box edge position."""
    validate_enums.ensure_valid_member(
        member=edge,
        valid_enums=RuntimeTypes.Box.Edge,
        param_name=param_name,
    )


def ensure_box_center(
    center: Positions.PositionLike,
    *,
    param_name: str = "<param>",
) -> None:
    """Ensure `center` is a valid box center position."""
    validate_enums.ensure_valid_member(
        member=center,
        valid_enums=RuntimeTypes.Box.Center,
        param_name=param_name,
    )


def ensure_box_side(
    side: Positions.PositionLike,
    *,
    param_name: str = "<param>",
) -> None:
    """Ensure `side` is a valid box side position."""
    validate_enums.ensure_valid_member(
        member=side,
        valid_enums=RuntimeTypes.Box.Side,
        param_name=param_name,
    )


def as_box_corner(
    corner: Positions.PositionLike,
) -> Positions.Corner:
    """Resolve `corner` to a `Positions.Corner` enum member."""
    resolved_corner = validate_enums.as_valid_member(
        member=corner,
        valid_enums=RuntimeTypes.Box.Corner,
        param_name="corner",
    )
    return cast(Positions.Corner, resolved_corner)


def as_box_edge(
    edge: Positions.PositionLike,
) -> Positions.Edge:
    """Resolve `edge` to a `Positions.Edge` enum member."""
    resolved_edge = validate_enums.as_valid_member(
        member=edge,
        valid_enums=RuntimeTypes.Box.Edge,
        param_name="edge",
    )
    return cast(Positions.Edge, resolved_edge)


def as_box_center(
    center: Positions.PositionLike,
) -> Positions.Center:
    """Resolve `center` to a `Positions.Center` enum member."""
    resolved_center = validate_enums.as_valid_member(
        member=center,
        valid_enums=RuntimeTypes.Box.Center,
        param_name="center",
    )
    return cast(Positions.Center, resolved_center)


def as_box_side(
    side: Positions.PositionLike,
) -> Positions.Side:
    """Resolve `side` to a `Positions.Side` enum member."""
    resolved_side = validate_enums.as_valid_member(
        member=side,
        valid_enums=RuntimeTypes.Box.Side,
        param_name="side",
    )
    return cast(Positions.Side, resolved_side)


##
## === MATPLOTLIB RULES
##

_MPL_HA_MEMBERS: tuple[_AlignLike, ...] = (
    Positions.Side.Left,
    Positions.Side.Right,
    Positions.Center.Center,
)
_MPL_VA_MEMBERS: tuple[_AlignLike, ...] = (
    Positions.Side.Top,
    Positions.Side.Bottom,
    Positions.Center.Center,
)


def ensure_mpl_anchor(
    position: Positions.PositionLike,
    *,
    param_name: str = "<param>",
) -> None:
    """Ensure `position` is valid for mpl-loc placement."""
    validate_enums.ensure_valid_member(
        member=position,
        valid_enums=RuntimeTypes.MPL.AnchorLike,
        param_name=param_name,
    )


def ensure_mpl_ha(
    ha: Positions.PositionLike,
    *,
    param_name: str = "<param>",
) -> None:
    """Ensure `ha` is valid for mpl-ha."""
    validate_enums.ensure_member_in(
        member=ha,
        valid_members=_MPL_HA_MEMBERS,
        param_name=param_name,
    )


def ensure_mpl_va(
    va: Positions.PositionLike,
    *,
    param_name: str = "<param>",
) -> None:
    """Ensure `va` is valid for mpl-va."""
    validate_enums.ensure_member_in(
        member=va,
        valid_members=_MPL_VA_MEMBERS,
        param_name=param_name,
    )


def as_mpl_anchor(
    position: Positions.PositionLike,
) -> _AnchorLike:
    """Resolve `position` to an anchor enum member for mpl-loc placement."""
    resolved_position = validate_enums.as_valid_member(
        member=position,
        valid_enums=RuntimeTypes.MPL.AnchorLike,
        param_name="position",
    )
    return cast(_AnchorLike, resolved_position)


def as_mpl_ha(
    ha: Positions.PositionLike,
) -> _AlignLike:
    """Resolve `ha` to an enum member valid for mpl-ha."""
    resolved_ha = validate_enums.as_member_in(
        member=ha,
        valid_members=_MPL_HA_MEMBERS,
        param_name="ha",
    )
    return cast(_AlignLike, resolved_ha)


def as_mpl_va(
    va: Positions.PositionLike,
) -> _AlignLike:
    """Resolve `va` to an enum member valid for mpl-va."""
    resolved_va = validate_enums.as_member_in(
        member=va,
        valid_members=_MPL_VA_MEMBERS,
        param_name="va",
    )
    return cast(_AlignLike, resolved_va)


## } MODULE
