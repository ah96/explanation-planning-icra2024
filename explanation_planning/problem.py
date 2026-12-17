"""Writes the planning domain and problem of one explanation.

The robot has to explain an event of its navigation, a failure or a deviation,
to the nearest human. Its extroversion and the distance to that human are facts
of the problem. The durations of ``wait`` and ``explain`` are computed here and
written into the domain, as in the publication.

``planning/domain_template.pddl`` is a reconstruction. See its header.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .pddl import Task, load_task
from .personality import VISUAL, VISUAL_TEXTUAL, Personality
from .planner import Step, solve

REPO_ROOT = Path(__file__).resolve().parents[1]
PLANNING_FOLDER = REPO_ROOT / "planning"
#: what can be explained
EVENTS = ("failure", "deviation")

_PROBLEM = """\
(define (problem explain_{event})
(:domain explanation)
(:objects
    tiago - robot
    explainee - human
)
(:init
    ({event}_happened tiago)
    (= (extroversion_probability tiago) {extroversion})
    (= (representation_threshold tiago) {threshold})
    (= (distance_to_human tiago explainee) {distance})
)
(:goal (explanation_ended tiago explainee))
)
"""


@dataclass(frozen=True)
class ExplanationPlan:
    """The plan of one explanation, and what it decides."""

    steps: tuple[Step, ...]
    #: ``"visual"`` or ``"visual+textual"``
    representation: str
    #: seconds from the event to the start of the explanation
    starts_after: float
    #: how long the explanation is shown, in seconds
    lasts: float


def domain_text(event: str, personality: Personality) -> str:
    if event not in EVENTS:
        raise ValueError(f"unknown event '{event}', expected one of {EVENTS}")
    template = (PLANNING_FOLDER / "domain_template.pddl").read_text()
    return (template.replace("{event}", event).replace("{timing}", f"{personality.timing:g}")
            .replace("{duration}", f"{personality.duration:g}"))


def problem_text(event: str, personality: Personality, distance_to_human: float) -> str:
    return _PROBLEM.format(event=event, extroversion=f"{personality.extroversion:g}",
                           threshold=f"{personality.representation_threshold:.6g}",
                           distance=f"{distance_to_human:.6g}")


def explanation_task(event: str, personality: Personality, distance_to_human: float) -> Task:
    return load_task(domain_text(event, personality), problem_text(event, personality, distance_to_human))


def plan_explanation(event: str, personality: Personality, distance_to_human: float) -> ExplanationPlan:
    """Plan what the robot does from the event to the end of its explanation."""
    steps = solve(explanation_task(event, personality, distance_to_human))
    if steps is None:
        raise RuntimeError(f"no plan to explain a {event}")
    by_name = {s.action.name: s for s in steps}
    explain = by_name[f"explain_{event}"]
    textual = "pick_visual_textual_representation" in by_name
    return ExplanationPlan(steps=tuple(steps), representation=VISUAL_TEXTUAL if textual else VISUAL,
                           starts_after=explain.start, lasts=explain.action.duration)
