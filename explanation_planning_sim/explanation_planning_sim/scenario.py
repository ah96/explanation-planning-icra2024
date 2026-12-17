"""Runs a scenario: sends the robot to its goal and moves objects and people into its way.

The scenario is a YAML file, see ``config/office.yaml``. The node waits until
Nav2 and ROS2Plan are ready, sends the goal, and watches the position of the robot.
When the robot comes near a trigger point, the object of this trigger is moved in
Gazebo. A person with ``leaves_to`` stops the robot: the goal is cancelled, and sent
again when the robot has explained the failure and the person has left.
The node ends when the robot has reached its goal or has given up, and with it
the launch file that started it.
"""

from __future__ import annotations

import math
import sys

import rclpy
import yaml
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy._rclpy_pybind11 import RCLError
from rclpy.node import Node
from rclpy.time import Time
from ros_gz_interfaces.msg import Entity
from ros_gz_interfaces.srv import SetEntityPose
from std_msgs.msg import String
from tf2_ros import Buffer, TransformException, TransformListener


class Scenario(Node):

    def __init__(self) -> None:
        super().__init__("scenario")
        self.declare_parameter("scenario_file", "")
        with open(self.get_parameter("scenario_file").value) as fh:
            self.spec = yaml.safe_load(fh)
        self.waiting = list(self.spec["moves"])
        #: set when the run is over: whether the robot reached its goal
        self.reached: bool | None = None
        self._tf = Buffer()
        self._tf_listener = TransformListener(self._tf, self)
        self._navigate = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self._set_pose = self.create_client(SetEntityPose, f"/world/{self.spec['world']}/set_pose")
        self._goal_sent = False
        self._handle = None
        #: the move of the person who stands in the way now
        self._blocked_by: dict | None = None
        self.create_subscription(String, "/explanation_ended", self._on_explained, 10)
        self.create_timer(0.1, self._on_timer)

    def in_map(self, x: float, y: float) -> tuple[float, float]:
        """A point of the world in the map, whose origin is the start of the robot."""
        return x - self.spec["start"]["x"], y - self.spec["start"]["y"]

    def _robot(self) -> tuple[float, float] | None:
        try:
            t = self._tf.lookup_transform("map", "base_footprint", Time()).transform.translation
        except TransformException:
            return None
        return t.x, t.y

    def _on_timer(self) -> None:
        robot = self._robot()
        if robot is None:
            return
        if not self._goal_sent:
            if (self._navigate.server_is_ready() and self._set_pose.service_is_ready()
                    and self.count_publishers("/complete_plan") > 0):
                self._goal_sent = True
                self._send_goal()
            return
        for move in list(self.waiting):
            trigger = move["trigger"]
            x, y = self.in_map(trigger["x"], trigger["y"])
            if math.hypot(robot[0] - x, robot[1] - y) < trigger["radius"]:
                self.waiting.remove(move)
                self._move(move["object"], move["to"])
                self.get_logger().info(f"{move['object']} moves into the way of the robot")
                if "leaves_to" in move:
                    self._blocked_by = move
                    self._handle.cancel_goal_async()

    def _on_explained(self, event: String) -> None:
        if event.data == "failure" and self._blocked_by is not None:
            move, self._blocked_by = self._blocked_by, None
            self._move(move["object"], move["leaves_to"])
            self.get_logger().info(f"{move['object']} leaves")
            self._goal_sent = False

    def _send_goal(self) -> None:
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = "map"
        goal.pose.pose.position.x, goal.pose.pose.position.y = self.in_map(self.spec["goal"]["x"], self.spec["goal"]["y"])
        yaw = self.spec["goal"]["yaw"]
        goal.pose.pose.orientation.z, goal.pose.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        self._navigate.send_goal_async(goal).add_done_callback(self._on_accepted)

    def _on_accepted(self, future) -> None:
        handle = future.result()
        if not handle.accepted:  # Nav2 answers before it is active
            self._goal_sent = False
            return
        self.get_logger().info("the robot drives to its goal")
        self._handle = handle
        handle.get_result_async().add_done_callback(self._on_result)

    def _on_result(self, future) -> None:
        if future.result().status == GoalStatus.STATUS_CANCELED:
            self.get_logger().info("the robot stops")
            return
        self.reached = future.result().status == GoalStatus.STATUS_SUCCEEDED
        self.get_logger().info("the robot reached its goal" if self.reached else "the robot gave up")

    def _move(self, name: str, to: dict) -> None:
        request = SetEntityPose.Request(entity=Entity(name=name, type=Entity.MODEL))
        request.pose.position.x, request.pose.position.y = to["x"], to["y"]
        request.pose.orientation.z, request.pose.orientation.w = math.sin(to["yaw"] / 2), math.cos(to["yaw"] / 2)
        self._set_pose.call_async(request)


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = Scenario()
    try:
        while rclpy.ok() and node.reached is None:
            rclpy.spin_once(node, timeout_sec=1.0)
        rclpy.try_shutdown()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except RCLError:  # the shutdown can come while the executor collects its work
        if rclpy.ok():
            raise
    sys.exit(0 if node.reached else 1)
