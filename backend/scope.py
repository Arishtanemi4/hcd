"""Carries who is asking and what they are allowed to see, so every metrics
function filters rows the same way. One shared definition is what stops each
service from re-implementing the role rules slightly differently."""
from dataclasses import dataclass


@dataclass
class Scope:
    user_id: str
    role: str
    team_id: str
    can_see_all_teams: bool
    can_name_other_teams: bool
