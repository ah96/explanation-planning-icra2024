"""The generated files of the simulation, and the scenario."""

import math
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
import yaml

from explanation_planning_sim import make_tiago, make_world

PACKAGE = Path(__file__).resolve().parents[1]
ONTOLOGY = PACKAGE.parent / "explanation_planning" / "data" / "office" / "ontology.csv"


@pytest.fixture(scope="module")
def models():
    world = ET.parse(PACKAGE / "worlds" / "office.sdf").getroot().find("world")
    return {m.get("name"): [float(v) for v in m.find("pose").text.split()]
            for m in world.findall("model") if m.find("pose") is not None}


def test_the_committed_world_is_what_the_script_writes():
    text = make_world.build(PACKAGE / "worlds" / "ros1" / "icra_office_w_floor_and_people.world", ONTOLOGY, "office")
    assert text == (PACKAGE / "worlds" / "office.sdf").read_text()


def test_the_committed_robot_is_what_the_script_writes():
    pal = PACKAGE / "models" / "tiago"
    assert make_tiago.build(str(pal / "tiago.urdf"), str(pal)) == (PACKAGE / "models" / "tiago_gz.urdf").read_text()


def test_every_object_of_the_ontology_is_in_the_world(models):
    names = [line.split(",")[1] for line in ONTOLOGY.read_text().splitlines()[1:]]
    assert {n for n in names if not n.startswith("wall")} <= set(models)
    assert {"human_1", "human_2", "human_3", "walls"} <= set(models)


def test_the_moved_chair_and_person_exist_and_really_move(models):
    spec = yaml.safe_load((PACKAGE / "config" / "office.yaml").read_text())
    assert spec["world"] == "office"
    for move in spec["moves"]:
        x, y = models[move["object"]][:2]
        assert math.hypot(move["to"]["x"] - x, move["to"]["y"] - y) > 0.4
