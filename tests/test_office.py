"""The scripted run of the office."""

import numpy as np
import pytest

from explanation_planning.layer import HIGHLIGHT_COLOUR
from explanation_planning.office import run_office


@pytest.fixture(scope="module")
def extrovert():
    return run_office(1.0)


def test_a_chair_makes_the_robot_deviate_and_a_human_makes_it_stop(extrovert):
    assert extrovert.reached_goal
    assert [(e.event, e.cause_id) for e in extrovert.explanations] == [("deviation", 2), ("failure", 35)]


def test_the_extroverted_robot_explains_soon_and_in_words(extrovert):
    assert [e.text for e in extrovert.explanations] == [
        "Obstruction: 'chair_2'. Rerouting.", "Moving obstruction: 'human_4'. 'Human_4, please move!'"]
    assert all((e.plan.starts_after, e.plan.lasts) == (7, 1) for e in extrovert.explanations)


def test_the_introverted_robot_explains_late_and_without_words():
    run = run_office(0.0)
    assert [e.text for e in run.explanations] == ["", ""]
    assert all((e.plan.starts_after, e.plan.lasts) == (17, 11) for e in run.explanations)


def test_the_visual_explanation_shows_the_cause_in_red(extrovert):
    for e in extrovert.explanations:
        assert np.all(e.layer.rgb == HIGHLIGHT_COLOUR, axis=-1).any()


def test_a_run_is_deterministic(extrovert):
    again = run_office(1.0)
    assert again.explanations == extrovert.explanations
    assert np.array_equal(again.trace, extrovert.trace)
