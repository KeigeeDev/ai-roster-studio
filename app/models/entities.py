"""Future editor domain entities (Phase 5+).

These models define the intended roster domain now so parsers, AI, and plugins
can target stable schemas. Fields are placeholders until reverse engineering
confirms layouts — do not assume ROS offsets from these models alone.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Ratings(BaseModel):
    """Player attribute ratings (0–99 style; exact scale TBD)."""

    overall: int | None = None
    attributes: dict[str, int] = Field(default_factory=dict)


class Tendencies(BaseModel):
    """Play-style tendencies."""

    values: dict[str, int] = Field(default_factory=dict)


class Potential(BaseModel):
    """Growth / potential markers."""

    value: int | None = None
    notes: str = ""


class Salary(BaseModel):
    """Contract money figures (units TBD from RE)."""

    amount: int | None = None
    years: int | None = None


class Contract(BaseModel):
    """Player/coach contract stub."""

    salary: Salary | None = None
    options: dict[str, int | str | bool] = Field(default_factory=dict)


class Badge(BaseModel):
    """Hot zone / badge style perk."""

    id: int | None = None
    name: str = ""
    level: int | None = None


class Accessory(BaseModel):
    """Wearable accessory reference."""

    id: int | None = None
    name: str = ""
    slot: str = ""


class Animation(BaseModel):
    """Animation / sig style id."""

    id: int | None = None
    name: str = ""
    category: str = ""


class Portrait(BaseModel):
    """Portrait / headshot asset reference."""

    id: int | None = None
    path_hint: str = ""


class Cyberface(BaseModel):
    """Face scan / cyberface id."""

    id: int | None = None
    variant: int | None = None


class Shoes(BaseModel):
    """Shoe model / colorway."""

    id: int | None = None
    brand: str = ""
    model: str = ""


class Player(BaseModel):
    """Canonical player entity — offsets unknown until Phase 3."""

    index: int | None = None
    first_name: str = ""
    last_name: str = ""
    jersey_number: int | None = None
    team_id: int | None = None
    position: str = ""
    height: int | None = None
    weight: int | None = None
    ratings: Ratings | None = None
    tendencies: Tendencies | None = None
    potential: Potential | None = None
    contract: Contract | None = None
    badges: list[Badge] = Field(default_factory=list)
    accessories: list[Accessory] = Field(default_factory=list)
    animations: list[Animation] = Field(default_factory=list)
    portrait: Portrait | None = None
    cyberface: Cyberface | None = None
    shoes: Shoes | None = None
    raw_offset: int | None = None
    raw_length: int | None = None
    meta: dict[str, str | int | float | bool] = Field(default_factory=dict)


class Coach(BaseModel):
    index: int | None = None
    name: str = ""
    team_id: int | None = None
    raw_offset: int | None = None


class Team(BaseModel):
    index: int | None = None
    name: str = ""
    abbreviation: str = ""
    city: str = ""
    conference: str = ""
    division: str = ""
    raw_offset: int | None = None


class Arena(BaseModel):
    index: int | None = None
    name: str = ""
    team_id: int | None = None
    raw_offset: int | None = None


class Schedule(BaseModel):
    games: list[dict[str, int | str]] = Field(default_factory=list)
    raw_offset: int | None = None


class Playbook(BaseModel):
    index: int | None = None
    name: str = ""
    team_id: int | None = None
    plays: list[int] = Field(default_factory=list)
    raw_offset: int | None = None


class RosterSlot(BaseModel):
    """A slot linking a player to a team roster position."""

    team_id: int | None = None
    slot_index: int | None = None
    player_index: int | None = None
    raw_offset: int | None = None
