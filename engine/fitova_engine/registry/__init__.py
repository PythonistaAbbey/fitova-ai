"""Version-controlled registry of anatomical measurement definitions."""
from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources
from typing import Literal

from pydantic import BaseModel, ConfigDict

Kind = Literal["circumference", "linear", "surface_length", "angle", "preference"]
Feasibility = Literal["tier_1_candidate", "tier_2_specialized", "tier_3_manual_first"]
Capture = Literal["standard_rotation_a_pose", "bent_arm_pose", "seated_pose", "manual_only"]


class MeasurementDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    version: int
    name: str
    category: str
    kind: Kind
    unit: Literal["cm", "deg", "none"]
    side: Literal["none", "left", "right"]
    method: str
    feasibility: Feasibility
    capture: Capture
    posture: str
    plane: str | None = None
    start_landmark: str | None = None
    end_landmark: str | None = None
    level_landmark: str | None = None
    path: str | None = None
    iso_8559_1_term: str | None = None
    provisional_target_mae_cm: float | None = None
    notes: str = ""
    aliases: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        """Stable identity used by validation records: id + definition version."""
        return f"{self.id}@v{self.version}"


class Registry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    registry_version: str
    status: str
    definitions: list[MeasurementDefinition]

    def get(self, measurement_id: str) -> MeasurementDefinition:
        for d in self.definitions:
            if d.id == measurement_id:
                return d
        raise KeyError(measurement_id)

    def ids(self) -> list[str]:
        return [d.id for d in self.definitions]


@lru_cache(maxsize=1)
def load_registry() -> Registry:
    raw = resources.files(__package__).joinpath("definitions.json").read_text(encoding="utf-8")
    reg = Registry.model_validate(json.loads(raw))
    ids = reg.ids()
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate measurement ids in registry")
    return reg
