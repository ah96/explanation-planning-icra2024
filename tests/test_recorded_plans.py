"""The recorded plans are valid in the recorded domain, and the planner finds the same actions."""

import pytest

from explanation_planning.planner import check, makespan, solve
from explanation_planning.recorded import CASES, recorded_plan, recorded_task


@pytest.mark.parametrize("personality, event", CASES)
def test_a_recorded_plan_reaches_the_goal(personality, event):
    assert check(recorded_task(personality, event), list(recorded_plan(personality, event).steps)) == []


@pytest.mark.parametrize("personality, event", CASES)
def test_the_planner_finds_the_actions_of_the_recorded_plan(personality, event):
    task, recorded = recorded_task(personality, event), recorded_plan(personality, event)
    plan = solve(task)
    assert check(task, plan) == []
    assert {str(s.action) for s in plan} == {str(s.action) for s in recorded.steps}
    if not recorded.other_durations:  # the recorded plans hold gaps of 0.001 s
        assert makespan(plan) == pytest.approx(makespan(list(recorded.steps)), abs=0.01)


def test_one_recorded_duration_is_not_the_one_of_the_domain():
    other = {case: recorded_plan(*case).other_durations for case in CASES}
    assert other.pop(("introvert", "failure")) == (("explain_failure_introvert", 2.0, 5.0),)
    assert not any(other.values())
