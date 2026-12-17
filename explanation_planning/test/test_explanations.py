"""The personality, and what the robot knows about the office."""

from pathlib import Path

import numpy as np
import pytest

from explanation_planning.domain import domain_text, problem_text
from explanation_planning.geometry import Pose2D
from explanation_planning.layer import HIGHLIGHT_COLOUR, RING_COLOURS
from explanation_planning.ontology import load_ontology
from explanation_planning.personality import VISUAL, VISUAL_TEXTUAL, Personality
from explanation_planning.semantic_map import load_map_info
from explanation_planning.text import explanation_text
from explanation_planning.world import World

OFFICE = Path(__file__).resolve().parents[1] / "data" / "office"
CHAIR, HUMAN = 2, 35


@pytest.fixture
def world():
    return World(load_ontology(OFFICE / "ontology.csv"), load_map_info(OFFICE / "map_info.csv"))


def test_the_threshold_spans_the_social_zone():
    assert Personality(0.0).representation_threshold == pytest.approx(3.6)
    assert Personality(1.0).representation_threshold == pytest.approx(1.2)


def test_timing_and_duration_fall_from_eleven_seconds_to_one():
    assert [Personality(p / 10).timing for p in range(11)] == [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]
    assert Personality(0.3).duration == Personality(0.3).timing


def test_a_human_nearer_than_the_threshold_makes_the_explanation_visual_only():
    assert Personality(0.5).representation(2.3) == VISUAL
    assert Personality(0.5).representation(2.5) == VISUAL_TEXTUAL


def test_an_extroversion_outside_zero_to_one_is_refused():
    with pytest.raises(ValueError):
        Personality(1.5)


def test_the_durations_are_written_into_the_domain():
    text = domain_text(Personality(0.5))
    assert text.count("(= ?duration 6)") == 3  # wait, explain_failure and explain_deviation
    assert "{" not in text
    with pytest.raises(ValueError):
        problem_text(Personality(0.5), 2.0, "success")


def test_a_moved_chair_is_the_cause_of_a_deviation(world):
    straight = np.array([[-9.0, 9.0], [-8.5, 6.0], [-8.4, 2.4]])
    around = np.array([[-9.0, 9.0], [-6.5, 5.5], [-8.4, 2.4]])
    assert world.set_plan(straight) is None
    assert world.place("chair_2", (-9.25, 7.25)) is None  # the noise of the sensing is no movement
    assert world.place("chair_2", (-8.5, 7.2)).id == CHAIR
    assert world.set_plan(straight + 0.01) is None
    assert world.set_plan(around) == CHAIR
    assert np.allclose(world.left_plan, straight + 0.01)
    assert world.set_plan(straight) is None  # one cause explains one deviation


def test_the_cause_of_a_failure_is_the_person_who_moved_or_else_the_nearest_object(world):
    robot = Pose2D(-6.2, 5.5)
    assert world.ontology.by_id(world.failed(robot)).label in ("bookshelf_1", "sofa_3", "plant_2")
    world.place("human_4", (-6.22, 4.16))
    assert world.failed(robot) == HUMAN
    assert world.distance_to_human(robot) == pytest.approx(1.34, abs=0.01)


def test_the_cause_is_red_and_near_objects_are_yellow_to_green(world):
    world.place("human_4", (-6.22, 4.16))
    rgb = world.layer(Pose2D(-6.2, 5.5), 2.0, cause=HUMAN).rgb
    assert (rgb[world.label_map == HUMAN] == HIGHLIGHT_COLOUR).all()
    colours = {tuple(int(v) for v in c) for c in np.unique(rgb.reshape(-1, 3), axis=0)}
    assert colours & set(RING_COLOURS)


def test_the_sentences():
    assert explanation_text("deviation", "chair_2") == "Obstruction: 'chair_2'. Rerouting."
    assert explanation_text("failure", "human_4") == "Moving obstruction: 'human_4'. 'Human_4, please move!'"
