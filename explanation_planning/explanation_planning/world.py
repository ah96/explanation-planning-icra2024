"""What the robot knows about the room: the objects, the people, and its own route.

The class knows nothing of ROS. It is told about moved objects, moved people and
new global plans, and answers what an explanation needs: the semantic map, the
distance to the nearest human, and whether the robot has left its route.
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np

from .deviation import DEVIATION_THRESHOLD_M, plan_deviation
from .geometry import Pose2D
from .layer import LayerResult, explanation_layer
from .ontology import ALL_SIDES, ObjectEntry, Ontology
from .semantic_map import SemanticMapInfo, build_semantic_map

#: an object that is further than this from its known place has been moved, in metres
MOVED_M = 0.2
#: the distance to the nearest human when nobody is known, in metres
NOBODY_M = 1000.0
#: side of the square that stands for a person in the semantic map, in metres
PERSON_M = 0.4


class World:

    def __init__(self, ontology: Ontology, map_info: SemanticMapInfo) -> None:
        # people have no size in the ontology, and would be a single cell of the map
        self.ontology = Ontology(tuple(dataclasses.replace(o, dx=PERSON_M, dy=PERSON_M) if is_human(o) else o
                                       for o in ontology))
        self.map_info = map_info
        self.label_map = build_semantic_map(self.ontology, map_info)
        self._walls = frozenset(o.id for o in ontology if o.label.startswith("wall"))
        #: id of the object or person that was moved last and that no explanation has named yet
        self.last_moved: int | None = None
        self.plan: np.ndarray | None = None
        #: the route the robot left at the last deviation
        self.left_plan: np.ndarray | None = None

    def place(self, name: str, xy: tuple[float, float]) -> ObjectEntry | None:
        """Take the sensed position of something. Returns it if it has been moved, otherwise ``None``."""
        found = self.ontology.by_name(name)
        if found is None or not (found.movable or is_human(found)):
            return None
        if math.hypot(xy[0] - found.cx, xy[1] - found.cy) <= MOVED_M:
            return None
        moved = dataclasses.replace(found, cx=xy[0], cy=xy[1], free_sides=ALL_SIDES if found.movable else ())
        self.ontology = Ontology(tuple(moved if o.id == found.id else o for o in self.ontology))
        self.label_map = build_semantic_map(self.ontology, self.map_info)
        self.last_moved = found.id
        return moved

    def set_plan(self, plan: np.ndarray) -> int | None:
        """Take a new global plan. If it deviates after something was moved, returns the id of the cause."""
        previous, self.plan = self.plan, np.asarray(plan, dtype=float).reshape(-1, 2)
        if previous is None or self.last_moved is None:
            return None
        if plan_deviation(previous, self.plan) <= DEVIATION_THRESHOLD_M:
            return None
        cause, self.last_moved, self.left_plan = self.last_moved, None, previous
        return cause

    def failed(self, robot: Pose2D) -> int:
        """The robot cannot reach its goal. Returns the id of the cause.

        It is what was moved last. If nothing was moved, it is the nearest object, since near
        objects are the ones most likely to be in the way.
        """
        cause, self.last_moved = self.last_moved, None
        if cause is not None:
            return cause
        return min((o for o in self.ontology if o.id not in self._walls),
                   key=lambda o: math.hypot(o.cx - robot.x, o.cy - robot.y)).id

    def distance_to_human(self, robot: Pose2D) -> float:
        return min((math.hypot(o.cx - robot.x, o.cy - robot.y) for o in self.ontology if is_human(o)),
                   default=NOBODY_M)

    def layer(self, robot: Pose2D, half_size: float, cause: int | None = None) -> LayerResult:
        """The visual explanation around the robot."""
        return explanation_layer(self.label_map, self.map_info, (robot.x, robot.y), half_size,
                                 wall_ids=self._walls, highlight_id=cause)


def is_human(o: ObjectEntry) -> bool:
    return o.label.startswith("human")
