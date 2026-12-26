"""Loader and hardware-gate validator for Wisrovi project profiles (`profiles/*.toml`)."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ProjectProfile:
    """Declarative workload specification for a Wisrovi project running on wOS."""

    name: str
    description: str
    category: str
    python_min: str
    packages: list[str]
    required_capabilities: list[str]
    preferred_drivers: list[str]
    entrypoint_probe: str


def default_profiles_dir() -> Path:
    return Path(os.environ.get("WOS_PROFILES_DIR", "/opt/wos/profiles"))


def load_profiles(profiles_dir: Path | None = None) -> dict[str, ProjectProfile]:
    """Loads all `.toml` project profiles from `profiles_dir`."""
    directory = profiles_dir or default_profiles_dir()
    profiles: dict[str, ProjectProfile] = {}
    if not directory.exists():
        return profiles

    for toml_path in sorted(directory.glob("*.toml")):
        with toml_path.open("rb") as fh:
            data = tomllib.load(fh)
        proj = data.get("project", {})
        hw = data.get("hardware", {})
        run = data.get("runtime", {})
        name = proj.get("name", toml_path.stem)
        profiles[name] = ProjectProfile(
            name=name,
            description=proj.get("description", ""),
            category=proj.get("category", "general"),
            python_min=run.get("python_min", "3.15"),
            packages=list(run.get("packages", [])),
            required_capabilities=list(hw.get("required_capabilities", [])),
            preferred_drivers=list(hw.get("preferred_drivers", [])),
            entrypoint_probe=run.get("entrypoint_probe", "python3 --version"),
        )
    return profiles


def validate_profile_hardware(profile: ProjectProfile, manifest: dict[str, Any]) -> dict[str, Any]:
    """Checks whether the discovered host hardware/drivers satisfy `profile`."""
    readiness = manifest.get("readiness", {})
    active_drivers = set(readiness.get("active_drivers", []))

    missing_caps = [cap for cap in profile.required_capabilities if not readiness.get(cap, False)]
    matched_drivers = [drv for drv in profile.preferred_drivers if drv in active_drivers]

    return {
        "profile": profile.name,
        "ready": len(missing_caps) == 0,
        "missing_capabilities": missing_caps,
        "matched_drivers": matched_drivers,
        "total_active_drivers": len(active_drivers),
    }
