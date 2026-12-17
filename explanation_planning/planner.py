"""A small temporal planner, and the check of a given plan.

The publication used the planner POPF inside ROSPlan. The tasks here are small,
so a complete search is enough and no planner has to be installed. The search
goes forward in time. In each state it either starts an action whose conditions
hold, or moves on to the moment at which the next running action ends. States
are expanded in the order of the time at which everything that runs has ended,
so the first plan found is a shortest one. Among plans of the same length, one
with the fewest actions is returned.

An action may start at the very moment another one ends. POPF leaves a gap of
0.001 s there, which this planner does not.
"""

from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass

from .pddl import Action, Fact, Task

#: times closer than this are the same moment, in seconds
SAME_MOMENT_S = 1e-6


@dataclass(frozen=True)
class Step:
    """One action of a plan."""

    #: in seconds from the start of the plan
    start: float
    action: Action

    @property
    def end(self) -> float:
        return self.start + self.action.duration

    def __str__(self) -> str:
        return f"{self.start:.3f}: {self.action} [{self.action.duration:.3f}]"


def makespan(plan: list[Step]) -> float:
    return max((s.end for s in plan), default=0.0)


def solve(task: Task) -> list[Step] | None:
    """A shortest plan, in the order of the starts, or ``None`` if there is none."""
    order = itertools.count()
    # (time when all ends, actions so far, tie), time, facts, running (time left, action index), steps
    queue = [((0.0, 0, next(order)), 0.0, task.initial, (), ())]
    seen: set[tuple[frozenset[Fact], tuple]] = set()
    while queue:
        (_, n_actions, _), now, facts, running, steps = heapq.heappop(queue)
        if not running and task.goal.hold_in(facts):
            return list(steps)
        if (facts, running) in seen:
            continue
        seen.add((facts, running))
        active = {i for _, i in running}
        for i, action in enumerate(task.actions):
            if i in active or not action.conditions["start"].hold_in(facts):
                continue
            after = action.effects["start"].applied_to(facts)
            now_running = tuple(sorted((*running, (action.duration, i))))
            if not _invariants_hold(task, now_running, after):
                continue
            rank = (round(now + now_running[-1][0], 6), n_actions + 1, next(order))
            heapq.heappush(queue, (rank, now, after, now_running, (*steps, Step(now, action))))
        if running:
            left, i = running[0]
            action = task.actions[i]
            rest = tuple((round(t - left, 6), j) for t, j in running[1:])
            if action.conditions["end"].hold_in(facts):
                after = action.effects["end"].applied_to(facts)
                if _invariants_hold(task, rest, after):
                    ends = round(now + running[-1][0], 6)
                    heapq.heappush(queue, ((ends, n_actions, next(order)), round(now + left, 6), after, rest, steps))
    return None


def _invariants_hold(task: Task, running: tuple, facts: frozenset[Fact]) -> bool:
    return all(task.actions[i].conditions["all"].hold_in(facts) for _, i in running)


def check(task: Task, plan: list[Step]) -> list[str]:
    """What is wrong with a plan. An empty list means that it reaches the goal.

    The plan is executed event by event. At the same moment, ends come before starts.
    """
    events = sorted([(round(s.end, 6), 0, n, s) for n, s in enumerate(plan)]
                    + [(round(s.start, 6), 1, n, s) for n, s in enumerate(plan)], key=lambda e: e[:3])
    facts, running, problems = task.initial, {}, []
    for _, is_start, n, step in events:
        when = "start" if is_start else "end"
        wanted = step.action.conditions[when]
        if not wanted.hold_in(facts):
            missing = sorted(wanted.positive - facts) + [("not", *f) for f in sorted(wanted.negative & facts)]
            problems.append(f"{step.action} at {when}: " + ", ".join(" ".join(f) for f in missing)
                            + " does not hold")
        facts = step.action.effects[when].applied_to(facts)
        if is_start:
            running[n] = step.action
        else:
            running.pop(n, None)
        problems += [f"{a} over all: condition broken" for a in running.values()
                     if not a.conditions["all"].hold_in(facts)]
    if not task.goal.hold_in(facts):
        problems.append("the goal does not hold at the end")
    return problems
