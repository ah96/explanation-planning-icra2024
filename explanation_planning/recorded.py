"""The recorded planning files: one domain, four problems and their plans.

They model an introverted and an extroverted robot at a deviation and at a
failure. They are not the plans printed in the publication, which have other
actions (see ``problem``). The plans were computed with POPF in ROSPlan and
recorded as graphs: an edge ``a -> b`` with ``[low, high]`` says that ``b``
happens at least ``low`` seconds after ``a``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from .pddl import Task, load_task
from .planner import Step
from .problem import PLANNING_FOLDER

RECORDED = PLANNING_FOLDER / "recorded"
#: the recorded cases: personality, event
CASES = (("extrovert", "deviation"), ("extrovert", "failure"),
         ("introvert", "deviation"), ("introvert", "failure"))

_NODE = re.compile(r'(\d+)\[ label="(\w+)_(start|end)\n\(([^)]*)\)"')
_EDGE = re.compile(r'"(\d+)" -> "(\d+)" \[ label="\[([\d.]+), ([\d.]+|inf)\]"')


@dataclass(frozen=True)
class RecordedPlan:
    """A recorded plan, with every action at its earliest time."""

    steps: tuple[Step, ...]
    #: actions whose recorded duration is not the one of the domain: name, recorded, domain
    other_durations: tuple[tuple[str, float, float], ...]


def recorded_task(personality: str, event: str) -> Task:
    return load_task((RECORDED / "domain_icra.pddl").read_text(),
                     (RECORDED / f"problem_{event}_{personality}_icra.pddl").read_text())


def recorded_plan(personality: str, event: str) -> RecordedPlan:
    """Read a plan graph and place every action at its earliest time."""
    text = (RECORDED / f"{personality}_{event}.dot").read_text()
    edges = [(int(a), int(b), float(low)) for a, b, low, _ in _EDGE.findall(text)]
    nodes = {int(i): (name, when, tuple(args.split(","))) for i, name, when, args in _NODE.findall(text)}
    time = {0: 0.0}
    # the edges point from lower to higher numbers, so one pass in that order is enough
    for node in sorted(nodes):
        time[node] = max(time[a] + low for a, b, low in edges if b == node)
    actions = {(a.name, a.arguments): a for a in recorded_task(personality, event).actions}
    starts = {(name, args): i for i, (name, when, args) in nodes.items() if when == "start"}
    steps, other = [], []
    for i, (name, when, args) in nodes.items():
        if when != "end":
            continue
        begin = starts[name, args]
        action = actions[name, args]
        lasted = round(time[i] - time[begin], 3)
        if lasted != action.duration:
            other.append((name, lasted, action.duration))
            action = replace(action, duration=lasted)
        steps.append(Step(round(time[begin], 3), action))
    return RecordedPlan(steps=tuple(sorted(steps, key=lambda s: s.start)), other_durations=tuple(other))
