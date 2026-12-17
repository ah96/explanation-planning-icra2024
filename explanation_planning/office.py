"""The office scenario, as a scripted run without a simulator.

The robot crosses an office to fetch coffee. A chair is moved into its way, and
it deviates. Later a human steps into its way, the route planning fails, and the
robot stops until the human has left. At both events the robot plans an
explanation (``problem``) from its extroversion and from the distance to the
nearest human, and the plan decides its representation, its timing and its
duration.

Ontology and map geometry are the files of the simulated run, in
``data/office/``. Start, goal and the moved objects are the values of the ROS 1
node I used then. Coordinates are those of the ontology. The node worked in a
map frame shifted by ``MAP_FRAME_OFFSET``.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, field

import numpy as np

from .deviation import DEVIATION_THRESHOLD_M, plan_deviation
from .geometry import Pose2D
from .layer import LayerResult, explanation_layer
from .ontology import Ontology, load_ontology
from .personality import VISUAL_TEXTUAL, Personality
from .problem import REPO_ROOT, ExplanationPlan, plan_explanation
from .route import plan_route, resample
from .semantic_map import SemanticMapInfo, build_semantic_map, load_map_info
from .text import explanation_text

OFFICE_FOLDER = REPO_ROOT / "data" / "office"
#: a point of the map frame of the simulated run is ``(x - 9, y + 9)`` in ontology coordinates
MAP_FRAME_OFFSET = (-9.0, 9.0)
START = Pose2D(*MAP_FRAME_OFFSET, 0.0)
#: the coffee machine
GOAL = (0.603 + MAP_FRAME_OFFSET[0], -6.632 + MAP_FRAME_OFFSET[1])
#: an object moves when the robot is nearer than this to its new place, in metres
TRIGGER_RADIUS_M = 1.5
#: moved objects: id, new place, and the event this causes
MOVES = ((2, (-8.5, 7.2), "deviation"), (35, (-6.22, 4.16), "failure"))
#: distance between two positions of the robot, in metres
STEP_M = 0.08


@dataclass(frozen=True)
class Explanation:
    """One planned explanation of the run."""

    #: ``"deviation"`` or ``"failure"``
    event: str
    #: id of the object that caused it
    cause_id: int
    #: the robot at the event
    robot: Pose2D
    #: distance to the nearest human at the event, in metres
    distance_to_human: float
    plan: ExplanationPlan
    layer: LayerResult = field(compare=False)
    #: empty when the representation is visual only
    text: str


@dataclass(frozen=True)
class OfficeRun:
    extroversion: float
    explanations: tuple[Explanation, ...]
    reached_goal: bool
    #: every global route of the run, in order
    routes: tuple[np.ndarray, ...]
    #: the positions of the robot
    trace: np.ndarray
    map_info: SemanticMapInfo
    #: the semantic map at the start
    label_map: np.ndarray


def _moved(ontology: Ontology, object_id: int, centre: tuple[float, float]) -> Ontology:
    return Ontology(tuple(dataclasses.replace(o, cx=centre[0], cy=centre[1]) if o.id == object_id else o
                          for o in ontology))


def _distance_to_human(ontology: Ontology, robot: Pose2D) -> float:
    return min(math.hypot(o.cx - robot.x, o.cy - robot.y) for o in ontology if o.label.startswith("human"))


def run_office(extroversion: float, max_steps: int = 5000) -> OfficeRun:
    """Drive through the office once with a robot of the given extroversion."""
    personality = Personality(extroversion)
    info = load_map_info(OFFICE_FOLDER / "map_info.csv")
    before = ontology = load_ontology(OFFICE_FOLDER / "ontology.csv")
    walls = frozenset(o.id for o in ontology if o.label.startswith("wall"))
    first_map = build_semantic_map(ontology, info)

    def route(world: Ontology, pose: Pose2D) -> np.ndarray:
        found = plan_route(build_semantic_map(world, info), info, (pose.x, pose.y), GOAL)
        if found is None:
            raise RuntimeError(f"no route from ({pose.x:.2f}, {pose.y:.2f}) to the goal")
        return resample(found, STEP_M)

    def explain(world: Ontology, pose: Pose2D, event: str, cause_id: int) -> Explanation:
        distance = _distance_to_human(world, pose)
        plan = plan_explanation(event, personality, distance)
        layer = explanation_layer(build_semantic_map(world, info), info, (pose.x, pose.y),
                                  personality.representation_threshold, wall_ids=walls, highlight_id=cause_id)
        text = explanation_text(event, world.by_id(cause_id).label) if plan.representation == VISUAL_TEXTUAL else ""
        return Explanation(event=event, cause_id=cause_id, robot=pose, distance_to_human=distance,
                           plan=plan, layer=layer, text=text)

    pose, path, index = START, route(ontology, START), 0
    routes, trace, explanations, waiting = [path], [], [], list(MOVES)
    for _ in range(max_steps):
        for move in list(waiting):
            object_id, place, event = move
            if math.hypot(pose.x - place[0], pose.y - place[1]) >= TRIGGER_RADIUS_M:
                continue
            waiting.remove(move)
            world = _moved(ontology, object_id, place)
            if event == "failure":  # the robot stops, and the human leaves again
                explanations.append(explain(world, pose, event, object_id))
                world = before
                for moved_id, where, other in MOVES:
                    if other == "deviation":
                        world = _moved(world, moved_id, where)
            new_path = route(world, pose)
            if event == "deviation" and plan_deviation(path[index:], new_path) > DEVIATION_THRESHOLD_M:
                explanations.append(explain(world, pose, event, object_id))
            ontology, path, index = world, new_path, 0
            routes.append(path)
        trace.append((pose.x, pose.y))
        if index >= len(path) - 1:
            break
        index += 1
        dx, dy = path[index] - path[index - 1]
        pose = Pose2D(float(path[index, 0]), float(path[index, 1]), math.atan2(dy, dx))
    return OfficeRun(extroversion=extroversion, explanations=tuple(explanations),
                     reached_goal=index >= len(path) - 1 and not waiting, routes=tuple(routes),
                     trace=np.asarray(trace), map_info=info, label_map=first_map)
