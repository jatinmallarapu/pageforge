"""Bounded input contracts and declarative repairs keep model output reviewable."""

import hashlib
import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Brief(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9-]{1,60}$")
    product: str = Field(min_length=1, max_length=100)
    audience: str = Field(min_length=1, max_length=150)
    goal: str = Field(min_length=1, max_length=300)
    cta: str = Field(default="Book a demo", min_length=1, max_length=60)
    required_sections: list[str] = Field(
        default_factory=lambda: ["hero", "features", "proof", "footer"], max_length=8
    )

    @field_validator("required_sections")
    @classmethod
    def safe_sections(cls, value):
        if not all(re.fullmatch(r"[a-z-]{1,30}", item) for item in value):
            raise ValueError("Section names must be lowercase slugs")
        return list(dict.fromkeys(value))


class Brand(StrictModel):
    name: str = Field(default="Evergreen", min_length=1, max_length=100)
    colors: dict[str, str] = Field(
        default_factory=lambda: {
            "surface": "#f4f3ed",
            "ink": "#172c25",
            "accent": "#d2ed89",
            "muted": "#53665d",
            "white": "#ffffff",
        }
    )
    fonts: list[str] = Field(default_factory=lambda: ["Arial", "sans-serif"], max_length=5)
    spacing: list[int] = Field(
        default_factory=lambda: [0, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96]
    )
    banned_phrases: list[str] = Field(
        default_factory=lambda: ["guaranteed profits", "risk-free", "best in the world"],
        max_length=20,
    )
    disclaimer: str = Field(
        default="Illustrative demo. No customer outcomes are guaranteed.",
        min_length=1,
        max_length=300,
    )

    @field_validator("colors")
    @classmethod
    def hex_tokens(cls, value):
        if not {"surface", "ink", "accent", "muted", "white"}.issubset(value):
            raise ValueError("Missing required palette tokens")
        if len(value) > 16 or any(
            not re.fullmatch(r"[a-z]{1,20}", k) or not re.fullmatch(r"#[0-9a-fA-F]{6}", v)
            for k, v in value.items()
        ):
            raise ValueError("Colors must be named six-digit hex tokens")
        return value

    @field_validator("fonts")
    @classmethod
    def plain_font_names(cls, value):
        if not value or any(not re.fullmatch(r"[a-zA-Z -]{1,50}", font) for font in value):
            raise ValueError("Use plain font family names")
        return value

    @field_validator("spacing")
    @classmethod
    def valid_spacing(cls, value):
        if not value or 0 not in value or any(x < 0 or x > 256 for x in value):
            raise ValueError("Spacing must include zero and stay within 0–256px")
        return sorted(set(value))

    def fingerprint(self) -> str:
        return hashlib.sha256(json.dumps(self.model_dump(), sort_keys=True).encode()).hexdigest()


class Patch(StrictModel):
    kind: Literal["set_style", "set_text", "set_attribute", "add_cta", "add_disclaimer"]
    target: str = Field(min_length=1, max_length=100)
    key: str = Field(default="", max_length=40)
    value: str | int | float = Field(default="")


class Generation(StrictModel):
    source: str = Field(min_length=40, max_length=60000)


class Repair(StrictModel):
    patches: list[Patch] = Field(max_length=30)


class RunRequest(StrictModel):
    brief: Brief
    brand: Brand = Field(default_factory=Brand)
    audiences: list[str] = Field(default_factory=list, max_length=4)
    config: Literal["single", "repair", "grounded", "memory"] = "grounded"
    provider: Literal["fixture", "openai", "ollama"] = "fixture"

    @field_validator("audiences")
    @classmethod
    def bounded_audiences(cls, value):
        if any(not x.strip() or len(x) > 150 for x in value):
            raise ValueError("Each audience must contain 1–150 characters")
        return value
