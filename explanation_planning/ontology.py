"""Ontology of the objects around the robot.

A CSV file with one row per object. ``c_map_x`` and ``c_map_y`` are the centre
of its box in the map frame, ``d_map_x`` and ``d_map_y`` the full side lengths
in metres.
"""

from __future__ import annotations

import csv
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ObjectEntry:
    """One object: a row of ``ontology.csv``."""

    id: int
    label: str
    #: centre of the box in the map frame, in metres
    cx: float
    cy: float
    #: full side lengths of the box, in metres
    dx: float
    dy: float


@dataclass(frozen=True)
class Ontology:
    """The objects of one environment."""

    objects: tuple[ObjectEntry, ...]

    def __iter__(self) -> Iterator[ObjectEntry]:
        return iter(self.objects)

    def by_id(self, object_id: int) -> ObjectEntry:
        for o in self.objects:
            if o.id == object_id:
                return o
        raise KeyError(object_id)


def load_ontology(path: Path) -> Ontology:
    """Read an ontology from its CSV file."""
    with open(path, newline="") as fh:
        return Ontology(tuple(
            ObjectEntry(id=int(r["ID"]), label=r["label"],
                        cx=float(r["c_map_x"]), cy=float(r["c_map_y"]),
                        dx=float(r["d_map_x"]), dy=float(r["d_map_y"]))
            for r in csv.DictReader(fh)))
