"""From the robot's extroversion to the attributes of its explanations.

The extroversion is a number between 0 (totally introverted) and 1 (totally
extroverted). It sets

* the **representation threshold**, a distance in metres. It falls linearly from
  3.6 m to 1.2 m, the outer and the inner edge of the social zone in Hall's
  social space. With a human nearer than this the robot explains visually only,
  since introverts accept others less close to them.
* the **timing** and the **duration** in seconds, ``N - N * extroversion + 1``:
  how long the robot waits before it explains, and how long it explains.
  Extroverts pause less and speak faster.
"""

from __future__ import annotations

from dataclasses import dataclass

#: representation threshold of a totally introverted robot, in metres
THRESHOLD_INTROVERT_M = 3.6
#: how much the threshold falls from extroversion 0 to 1, in metres
THRESHOLD_RANGE_M = 2.4
#: the maximum delay N, in seconds
MAX_DELAY_S = 10.0

VISUAL = "visual"
VISUAL_TEXTUAL = "visual+textual"


@dataclass(frozen=True)
class Personality:
    """The explanation attributes of a robot with a given extroversion."""

    #: 0 is totally introverted, 1 is totally extroverted
    extroversion: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.extroversion <= 1.0:
            raise ValueError(f"extroversion must lie in [0, 1], got {self.extroversion}")

    @property
    def representation_threshold(self) -> float:
        return THRESHOLD_INTROVERT_M - THRESHOLD_RANGE_M * self.extroversion

    def representation(self, distance_to_human: float) -> str:
        """Algorithm 1 of the publication."""
        return VISUAL if distance_to_human < self.representation_threshold else VISUAL_TEXTUAL

    @property
    def timing(self) -> float:
        return round(MAX_DELAY_S * (1.0 - self.extroversion) + 1.0, 3)

    @property
    def duration(self) -> float:
        return self.timing
