"""Garment templates: which body measurements a garment needs. Chosen by garment, never by gender."""
from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources
from typing import Literal

from pydantic import BaseModel, ConfigDict

from . import load_registry

UpperBodyProfile = Literal["chest", "bust", "both"]
_PROFILE_IDS = {"chest": {"chest_circ"}, "bust": {"bust_circ"}, "both": {"chest_circ", "bust_circ"}}


class GarmentTemplate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    name: str
    family: str
    mandatory: tuple[str, ...]
    choose_one_or_more_of: tuple[tuple[str, ...], ...]
    optional: tuple[str, ...]
    length_preferences: tuple[str, ...]
    fit_categories: tuple[str, ...]
    ease_rules: dict | None
    notes: str = ""

    def required(self, upper_body: UpperBodyProfile = "both") -> list[str]:
        """Mandatory ids, with each choice group resolved by the customer's upper-body profile."""
        ids = list(self.mandatory)
        for group in self.choose_one_or_more_of:
            picked = [g for g in group if g in _PROFILE_IDS[upper_body]] or list(group)
            ids.extend(picked)
        return sorted(set(ids))

    def needs_manual_verification(self, upper_body: UpperBodyProfile = "both") -> list[str]:
        """Required measurements that the registry marks specialised or manual-first."""
        reg = load_registry()
        return [i for i in self.required(upper_body) if reg.get(i).feasibility != "tier_1_candidate"]


class TemplateSet(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    templates_version: str
    status: str
    principle: str
    templates: tuple[GarmentTemplate, ...]

    def get(self, template_id: str) -> GarmentTemplate:
        for t in self.templates:
            if t.id == template_id:
                return t
        raise KeyError(template_id)


@lru_cache(maxsize=1)
def load_templates() -> TemplateSet:
    raw = resources.files(__package__).joinpath("garment_templates.json").read_text(encoding="utf-8")
    ts = TemplateSet.model_validate(json.loads(raw))
    known = set(load_registry().ids())
    for t in ts.templates:
        refs = set(t.mandatory) | set(t.optional) | {i for g in t.choose_one_or_more_of for i in g}
        missing = refs - known
        if missing:
            raise ValueError(f"template {t.id} references unknown measurements: {sorted(missing)}")
    return ts
