"""The pose of the robot."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Pose2D:
    """A planar pose in the map frame (metres, radians)."""

    x: float
    y: float
    theta: float = 0.0
