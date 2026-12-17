"""The explanation node.

While the robot drives, the node shows the objects around it as a heat map. When
the robot leaves its route (deviation) or cannot go on (failure), the node has
the explanation of this event planned and carries out the plan. The robot's
extroversion and the distance to the nearest human decide when, how and for how
long it explains.

It listens to

* ``/plan`` (``nav_msgs/Path``), the global plan of Nav2,
* ``/navigate_to_pose/_action/status``, which tells whether the navigation failed,
* ``/model_poses`` (``tf2_msgs/TFMessage``), the poses of the objects and of the
  people, named as in the simulator,
* TF, for the pose of the robot in the map,

and publishes

* ``/explanation_layer`` (``sensor_msgs/PointCloud2``), the visual explanation,
* ``/textual_explanation`` (``std_msgs/String``),
* ``/explanation_plan`` (``std_msgs/String``), each plan as POPF writes it,
* ``/explanation_ended`` (``std_msgs/String``), the event whose explanation is over,
* ``/path_markers`` and ``/old_path_markers``, the current global path and the one
  the robot left,
* ``/movement_arrows``, the sides to which the shown objects can be moved,
* ``/semantic_map`` and ``/semantic_labels``, the ontology, and
* ``/textual_explanation_marker``, the text next to the robot for RViz.

Everything is in the frame ``map``. The ontology and the simulator have their
origin elsewhere, at the point ``world_origin`` of the map.
"""

from __future__ import annotations

import math
import os
import queue
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path as FilePath

import numpy as np
import rclpy
from action_msgs.msg import GoalStatus, GoalStatusArray
from ament_index_python.packages import get_package_share_directory
from nav_msgs.msg import Path
from rclpy._rclpy_pybind11 import RCLError
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.time import Time
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import Header, String
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer, TransformException, TransformListener
from visualization_msgs.msg import MarkerArray

from . import messages
from .action_interface import ActionInterface
from .geometry import Pose2D
from .layer import FREE_GREY, OBJECT_GREY, LayerResult
from .ontology import load_ontology
from .personality import VISUAL_TEXTUAL, Personality
from .planning_system import PlanningError, PlanningSystem
from .semantic_map import load_map_info
from .text import explanation_text
from .world import World

MAP_FRAME = "map"
#: whatever stopped the robot may have moved only just now, and is sensed a moment later, in seconds
SENSING_DELAY = 0.5
_ACTIVE = (GoalStatus.STATUS_ACCEPTED, GoalStatus.STATUS_EXECUTING, GoalStatus.STATUS_CANCELING)
_FAILED = (GoalStatus.STATUS_ABORTED, GoalStatus.STATUS_CANCELED)


@dataclass
class Event:
    """Something the robot has to explain."""

    #: ``"deviation"`` or ``"failure"``
    kind: str
    #: id of the object or person that caused it. At a failure it is looked up later.
    cause: int | None = None
    #: the route the robot left, at a deviation
    left_plan: np.ndarray | None = None
    #: the explanation, from the moment it is formed
    layer: LayerResult | None = None


class ExplanationNode(Node):

    def __init__(self) -> None:
        super().__init__("explanation_node")
        office = FilePath(get_package_share_directory("explanation_planning")) / "data" / "office"
        self.declare_parameter("extroversion", 1.0)
        self.declare_parameter("ontology", str(office / "ontology.csv"))
        self.declare_parameter("map_info", str(office / "map_info.csv"))
        self.declare_parameter("world_origin", [9.0, -9.0])
        self.declare_parameter("robot_frame", "base_footprint")
        self.declare_parameter("tick_period", 0.35)

        self.personality = Personality(float(self.get_parameter("extroversion").value))
        self._shift = tuple(float(v) for v in self.get_parameter("world_origin").value)
        self.world = World(load_ontology(FilePath(self.get_parameter("ontology").value)).shifted(*self._shift),
                           load_map_info(FilePath(self.get_parameter("map_info").value)).shifted(*self._shift))
        self._robot_frame = self.get_parameter("robot_frame").value
        #: protects everything below and the world, since callbacks and actions run in several threads
        self._lock = threading.RLock()
        self._robot: Pose2D | None = None
        self._event: Event | None = None
        self._showing = False
        self._failed_goals: set[bytes] = set()
        self._events: queue.Queue[Event] = queue.Queue()

        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self._pub_layer = self.create_publisher(PointCloud2, "/explanation_layer", 1)
        self._pub_text = self.create_publisher(String, "/textual_explanation", 1)
        self._pub_text_marker = self.create_publisher(MarkerArray, "/textual_explanation_marker", 1)
        self._pub_path = self.create_publisher(MarkerArray, "/path_markers", 1)
        self._pub_old_path = self.create_publisher(MarkerArray, "/old_path_markers", 1)
        self._pub_arrows = self.create_publisher(MarkerArray, "/movement_arrows", 1)
        self._pub_map = self.create_publisher(PointCloud2, "/semantic_map", latched)
        self._pub_labels = self.create_publisher(MarkerArray, "/semantic_labels", latched)
        self._pub_plan = self.create_publisher(String, "/explanation_plan", latched)
        self._pub_ended = self.create_publisher(String, "/explanation_ended", 10)

        self._planning = PlanningSystem(self)
        self._actions = ActionInterface(self, self._planning, representation=self._fitting_representation,
                                        form=self._form, show=self._show, hide=self._hide)
        self._tf = Buffer()
        self._tf_listener = TransformListener(self._tf, self)
        self.create_subscription(Path, "/plan", self._on_plan, 1)
        self.create_subscription(TFMessage, "/model_poses", self._on_models, 1)
        self.create_subscription(GoalStatusArray, "/navigate_to_pose/_action/status", self._on_status, latched)
        self._publish_semantic_map()
        self.create_timer(float(self.get_parameter("tick_period").value), self._on_tick)
        threading.Thread(target=self._explain_events, daemon=True).start()
        p = self.personality
        self.get_logger().info(f"extroversion {p.extroversion:.1f}: threshold {p.representation_threshold:.1f} m, "
                               f"timing and duration {p.timing:g} s")

    # -- input -------------------------------------------------------------

    def _on_plan(self, msg: Path) -> None:
        if not msg.poses:
            return
        with self._lock:
            cause = self.world.set_plan(np.array([[p.pose.position.x, p.pose.position.y] for p in msg.poses]))
            if cause is not None:
                self._events.put(Event("deviation", cause, left_plan=self.world.left_plan))

    def _on_models(self, msg: TFMessage) -> None:
        with self._lock:
            for t in msg.transforms:
                x, y = t.transform.translation.x + self._shift[0], t.transform.translation.y + self._shift[1]
                moved = self.world.place(t.child_frame_id, (x, y))
                if moved is not None:
                    self._publish_semantic_map()
                    self.get_logger().info(f"{moved.label} has moved")

    def _on_status(self, msg: GoalStatusArray) -> None:
        with self._lock:
            goals = {bytes(s.goal_info.goal_id.uuid): s.status for s in msg.status_list}
            new = {g for g, status in goals.items() if status in _FAILED} - self._failed_goals
            self._failed_goals |= new
            # a goal that was replaced by another one has not failed
            if new and self._robot is not None and not any(status in _ACTIVE for status in goals.values()):
                self.world.plan = None
                self._events.put(Event("failure"))

    def _on_tick(self) -> None:
        try:
            t = self._tf.lookup_transform(MAP_FRAME, self._robot_frame, Time()).transform
        except TransformException:
            return
        with self._lock:
            self._robot = Pose2D(t.translation.x, t.translation.y, 2 * math.atan2(t.rotation.z, t.rotation.w))
            self._planning.sense_distance(self.world.distance_to_human(self._robot))
            self._pub_path.publish(messages.path_markers(self.world.plan, self._header(), messages.CURRENT_PATH))
            if not self._showing:
                self._publish_layer(self.world.layer(self._robot, self.personality.representation_threshold))

    # -- the explanation ---------------------------------------------------

    def _explain_events(self) -> None:
        """Explains one event after the other, in a thread of its own."""
        while True:
            event = self._events.get()
            if event.cause is None:
                time.sleep(SENSING_DELAY)
            with self._lock:
                if event.cause is None:
                    event.cause = self.world.failed(self._robot)
                self._event = event
            self.get_logger().info(f"{event.kind}, caused by {self.world.ontology.by_id(event.cause).label}")
            try:
                self._planning.explain(event.kind, on_plan=self._publish_plan)
                self.get_logger().info(f"the explanation of the {event.kind} has ended")
            except PlanningError as error:
                self.get_logger().error(f"the {event.kind} is not explained: {error}")
            self._pub_ended.publish(String(data=event.kind))

    def _publish_plan(self, steps) -> None:
        text = "\n".join(map(str, steps))
        self._pub_plan.publish(String(data=text))
        self.get_logger().info(f"plan to explain the {self._event.kind}:\n{text}")

    def _fitting_representation(self) -> str:
        with self._lock:
            return self.personality.representation(self.world.distance_to_human(self._robot))

    def _form(self) -> None:
        with self._lock:
            self._event.layer = self.world.layer(self._robot, self.personality.representation_threshold,
                                                 cause=self._event.cause)

    def _show(self, representation: str) -> None:
        with self._lock:
            event, header = self._event, self._header()
            self._showing = True
            cause = self.world.ontology.by_id(event.cause)
            text = explanation_text(event.kind, cause.label) if representation == VISUAL_TEXTUAL else ""
            self._publish_layer(event.layer, event.cause)
            self._pub_old_path.publish(messages.path_markers(event.left_plan, header, messages.LEFT_PATH))
            self._pub_text.publish(String(data=text))
            self._pub_text_marker.publish(messages.text_marker(text, (self._robot.x, self._robot.y), header))
            self._pub_labels.publish(messages.label_markers(self.world.ontology, header, red=frozenset({event.cause})))
            self.get_logger().info(f"explanation of the {event.kind}: {text or '(visual only)'}")

    def _hide(self) -> None:
        with self._lock:
            header = self._header()
            self._showing = False
            self._pub_old_path.publish(messages.path_markers(None, header, messages.LEFT_PATH))
            self._pub_text.publish(String())
            self._pub_text_marker.publish(messages.text_marker("", (0.0, 0.0), header))
            self._pub_labels.publish(messages.label_markers(self.world.ontology, header))

    # -- output ------------------------------------------------------------

    def _publish_layer(self, layer: LayerResult, cause: int | None = None) -> None:
        header = self._header()
        shown = layer.rgb.copy()
        shown[(shown == OBJECT_GREY).all(axis=2)] = FREE_GREY  # grey objects are in the semantic map already
        self._pub_layer.publish(messages.cloud(shown, self.world.map_info, header, messages.LAYER_Z))
        ids = set(layer.object_ids) | ({cause} if cause is not None else set())
        movable = [o for o in self.world.ontology if o.id in ids and o.movable]
        self._pub_arrows.publish(messages.arrow_markers(movable, layer, self.world.map_info, header))

    def _publish_semantic_map(self) -> None:
        header = self._header()
        rgb = np.full(self.world.label_map.shape + (3,), FREE_GREY, dtype=np.uint8)
        rgb[self.world.label_map > 0] = OBJECT_GREY
        self._pub_map.publish(messages.cloud(rgb, self.world.map_info, header, messages.SEMANTIC_MAP_Z))
        red = frozenset({self._event.cause}) if self._showing else frozenset()
        self._pub_labels.publish(messages.label_markers(self.world.ontology, header, red=red))

    def _header(self) -> Header:
        return Header(frame_id=MAP_FRAME, stamp=self.get_clock().now().to_msg())


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    executor = MultiThreadedExecutor(num_threads=6)
    executor.add_node(ExplanationNode())
    try:
        executor.spin()
        rclpy.try_shutdown()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except RCLError:  # the shutdown can come while the executor collects its work
        if rclpy.ok():
            raise
    sys.stdout.flush()
    os._exit(0)  # the threads of a plan that is still carried out would otherwise hold up the exit
