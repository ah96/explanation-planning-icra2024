"""The planner gives the plans printed in the publication, and its formulas."""

import pytest

from explanation_planning.personality import VISUAL, VISUAL_TEXTUAL, Personality
from explanation_planning.planner import check
from explanation_planning.problem import explanation_task, plan_explanation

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


@pytest.mark.parametrize("extroversion, printed", [(1.0, EXTROVERT), (0.0, INTROVERT)])
def test_the_planner_gives_the_printed_plan(extroversion, printed):
    plan = plan_explanation("failure", Personality(extroversion), distance_to_human=2.0)
    assert "\n".join(map(str, plan.steps)) == printed


def test_the_threshold_spans_the_social_zone():
    assert Personality(0.0).representation_threshold == pytest.approx(3.6)
    assert Personality(1.0).representation_threshold == pytest.approx(1.2)


def test_timing_and_duration_fall_from_eleven_seconds_to_one():
    assert [Personality(p / 10).timing for p in range(11)] == [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]
    assert Personality(0.3).duration == Personality(0.3).timing


def test_an_extroversion_outside_zero_to_one_is_refused():
    with pytest.raises(ValueError):
        Personality(1.5)


@pytest.mark.parametrize("event", ["failure", "deviation"])
@pytest.mark.parametrize("tenths", range(11))
def test_a_human_nearer_than_the_threshold_makes_the_explanation_visual_only(event, tenths):
    personality = Personality(tenths / 10)
    threshold = personality.representation_threshold
    for distance, expected in ((threshold - 0.1, VISUAL), (threshold + 0.1, VISUAL_TEXTUAL)):
        plan = plan_explanation(event, personality, distance)
        assert plan.representation == expected
        assert plan.starts_after == 6 + personality.timing
        assert plan.lasts == personality.duration
        assert check(explanation_task(event, personality, distance), list(plan.steps)) == []
