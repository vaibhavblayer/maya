"""Canonical curriculum definitions used for LLM prompting."""

from __future__ import annotations

from textwrap import dedent
from typing import Dict, Iterable, List

# Minimal curriculum scaffold; expand as the knowledge base grows.
CURRICULUM: Dict[str, List[str]] = {
    "Kinematics": [
        "Motion in One Dimension",
        "Projectile Motion",
        "Relative Velocity",
        "Graphical Analysis",
    ],
    "Laws of Motion": [
        "Newton's Laws",
        "Friction",
        "Circular Motion",
        "Pulleys and Constraints",
    ],
    "Work Energy Power": [
        "Work Energy Theorem",
        "Conservation of Energy",
        "Collisions",
        "Power Calculations",
    ],
    "Gravitation": [
        "Gravitational Field",
        "Satellite Motion",
        "Escape Velocity",
        "Energy of Orbits",
    ],
    "Electrostatics": [
        "Coulomb's Law",
        "Electric Field",
        "Potential and Capacitance",
        "Gauss Theorem",
    ],
    "Magnetic Effects": [
        "Biot Savart Law",
        "Magnetic Force",
        "Ampere Circuital Law",
        "Electromagnetic Induction",
    ],
    "Modern Physics": [
        "Photoelectric Effect",
        "Bohr Model",
        "Nuclear Physics",
        "Semiconductors",
    ],
}


def format_for_prompt() -> str:
    """Return chapters/topics formatted as markdown for LLM prompting."""
    lines: List[str] = ["### Chapter → Topics mapping"]
    for chapter, topics in CURRICULUM.items():
        lines.append(f"- **{chapter}**: {', '.join(topics)}")
    return dedent("\n".join(lines))


def all_topics() -> List[str]:
    """Flatten all topics across chapters."""
    return [topic for topics in CURRICULUM.values() for topic in topics]


__all__ = ["CURRICULUM", "format_for_prompt", "all_topics"]
