"""The four recorded plans: are they valid, and does the built-in planner find the same actions?

    python -m experiments.check_recorded_plans
"""

from __future__ import annotations

import sys

from explanation_planning.planner import check, makespan, solve
from explanation_planning.recorded import CASES, recorded_plan, recorded_task


def main() -> int:
    failed = False
    for personality, event in CASES:
        task, plan = recorded_task(personality, event), recorded_plan(personality, event)
        own = solve(task)
        problems = check(task, list(plan.steps))
        same = own is not None and {str(s.action) for s in own} == {str(s.action) for s in plan.steps}
        failed |= bool(problems) or not same
        print(f"{personality}, {event}: {'valid' if not problems else 'NOT VALID'}, "
              f"{len(plan.steps)} actions, {makespan(list(plan.steps)):.3f} s, "
              f"built-in planner: {'same actions' if same else 'OTHER ACTIONS'}, {makespan(own or []):.3f} s")
        for step in plan.steps:
            print(f"    {step}")
        for problem in problems:
            print(f"    problem: {problem}")
        for name, recorded, domain in plan.other_durations:
            print(f"    note: {name} lasts {recorded:g} s in the recorded plan and {domain:g} s in the domain")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
