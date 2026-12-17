"""POPF gives the plans printed in the publication, and the plans recorded in the experiments."""

import re
from pathlib import Path

import pytest

from explanation_planning.domain import EVENTS, domain_text, problem_text
from explanation_planning.personality import VISUAL, Personality
from explanation_planning.popf import Step, popf_program, solve

try:
    popf_program()
except LookupError:
    pytest.skip("needs POPF from ROS2Plan", allow_module_level=True)

RECORDED = Path(__file__).resolve().parents[2] / "results" / "recorded_plans"
# the two printed plans, for a failure: start, action, duration
EXTROVERT = """\
0.000: (detect_failure tiago) [1.000]
1.000: (detect_human tiago explainee) [1.000]
2.000: (explain_failure_start tiago explainee) [1.000]
3.000: (calculate_explanation_timing tiago) [1.000]
4.000: (pick_visual_textual_representation tiago explainee) [1.000]
5.000: (calculate_explanation_duration tiago) [1.000]
6.000: (wait tiago) [1.000]
7.000: (explain_failure tiago explainee) [1.000]
8.000: (explain_failure_ended tiago explainee) [1.000]"""
INTROVERT = """\
0.000: (detect_failure tiago) [1.000]
1.000: (detect_human tiago explainee) [1.000]
2.000: (explain_failure_start tiago explainee) [1.000]
3.000: (calculate_explanation_timing tiago) [1.000]
4.000: (pick_visual_representation tiago explainee) [1.000]
5.000: (calculate_explanation_duration tiago) [1.000]
6.000: (wait tiago) [11.000]
17.000: (explain_failure tiago explainee) [11.000]
28.000: (explain_failure_ended tiago explainee) [1.000]"""


def plan(extroversion: float, distance: float, event: str = "failure") -> list[Step]:
    personality = Personality(extroversion)
    return solve(domain_text(personality), problem_text(personality, distance, event))


@pytest.mark.parametrize("extroversion, printed", [(1.0, EXTROVERT), (0.0, INTROVERT)])
def test_a_printed_plan(extroversion, printed):
    # POPF leaves 0.001 s between an action and the next one that needs it
    steps = [Step(round(s.start), s.action, s.duration) for s in plan(extroversion, 2.0)]
    assert "\n".join(map(str, steps)) == printed


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("extroversion", [0.0, 0.3, 0.7, 1.0])
def test_the_distance_to_the_human_decides_the_representation(event, extroversion):
    personality = Personality(extroversion)
    for distance in (personality.representation_threshold - 0.1, personality.representation_threshold + 0.1):
        names = [s.name for s in plan(extroversion, distance, event)]
        visual_only = personality.representation(distance) == VISUAL
        assert ("pick_visual_representation" in names) == visual_only
        assert ("pick_visual_textual_representation" in names) != visual_only


@pytest.mark.parametrize("personality", ["extrovert", "introvert"])
@pytest.mark.parametrize("event", ["deviation", "failure"])
def test_a_recorded_plan(personality, event):
    steps = solve((RECORDED / "domain_icra.pddl").read_text(),
                  (RECORDED / f"problem_{event}_{personality}_icra.pddl").read_text())
    graph = (RECORDED / f"{personality}_{event}.dot").read_text()
    recorded = re.findall(r'label="(\w+)_end\n\(([^)]*)\)"', graph)
    assert {s.action for s in steps} == {" ".join([name, *objects.split(",")]) for name, objects in recorded}
