"""The node with ROS2Plan: a person who comes nearer during the wait changes the plan.

The robot and its navigation are not simulated. The test publishes the pose of the
robot, two global plans and the poses of the objects itself.
"""

import os
import signal
import subprocess
import time

import pytest

pytest.importorskip("ros2plan_knowledge_msgs")
rclpy = pytest.importorskip("rclpy")

from geometry_msgs.msg import PoseStamped, TransformStamped  # noqa: E402
from nav_msgs.msg import Path  # noqa: E402
from rclpy.qos import DurabilityPolicy, QoSProfile  # noqa: E402
from std_msgs.msg import String  # noqa: E402
from tf2_msgs.msg import TFMessage  # noqa: E402

DOMAIN = "91"
#: longest time until the explanation has ended, in seconds
LIMIT = 60.0
#: in the map, whose origin is at (-9, 9) of the office
ROBOT = (3.0, -4.0)


class FakeRobot:
    """Stands still and publishes what the node listens to."""

    def __init__(self) -> None:
        self.node = rclpy.create_node("fake_robot")
        self.people, self.chair = {"human_4": (3.3, -7.2)}, (-0.25, -1.8)
        self.plans, self.texts, self.ended = [], [], False
        self._tf = self.node.create_publisher(TFMessage, "/tf", 10)
        self._poses = self.node.create_publisher(TFMessage, "/model_poses", 1)
        self._plan = self.node.create_publisher(Path, "/plan", 1)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.node.create_subscription(String, "/explanation_plan", lambda m: self.plans.append(m.data), latched)
        self.node.create_subscription(String, "/textual_explanation", lambda m: self.texts.append(m.data), 10)
        self.node.create_subscription(String, "/explanation_ended", lambda m: setattr(self, "ended", True), 10)
        self.node.create_timer(0.1, self._publish)

    def _publish(self) -> None:
        t = TransformStamped(child_frame_id="base_footprint")
        t.header.frame_id, t.header.stamp = "map", self.node.get_clock().now().to_msg()
        t.transform.translation.x, t.transform.translation.y = ROBOT
        t.transform.rotation.w = 1.0
        self._tf.publish(TFMessage(transforms=[t]))
        out = TFMessage()
        for name, (x, y) in {**self.people, "chair_2": self.chair}.items():
            t = TransformStamped(child_frame_id=name)
            t.transform.translation.x, t.transform.translation.y = x - 9.0, y + 9.0
            out.transforms.append(t)
        self._poses.publish(out)

    def send_plan(self, *points: tuple[float, float]) -> None:
        msg = Path()
        for x, y in points:
            pose = PoseStamped()
            pose.pose.position.x, pose.pose.position.y = x, y
            msg.poses.append(pose)
        self._plan.publish(msg)

    def wait(self, until, limit: float = LIMIT) -> bool:
        end = time.monotonic() + limit
        while time.monotonic() < end:
            rclpy.spin_once(self.node, timeout_sec=0.1)
            if until():
                return True
        return False


@pytest.fixture
def robot(monkeypatch):
    monkeypatch.setenv("ROS_DOMAIN_ID", DOMAIN)
    launch = subprocess.Popen(
        ["ros2", "launch", "explanation_planning", "explanations.launch.py", "extroversion:=0.5", "rviz:=false"],
        start_new_session=True)
    rclpy.init()
    yield FakeRobot()
    rclpy.shutdown()
    os.killpg(launch.pid, signal.SIGINT)
    try:
        launch.wait(15)
    except subprocess.TimeoutExpired:
        os.killpg(launch.pid, signal.SIGKILL)


def test_a_person_who_comes_nearer_during_the_wait_takes_the_words_away(robot):
    assert robot.wait(lambda: robot.node.count_publishers("/complete_plan") > 0
                      and robot.node.count_subscribers("/plan") > 0)
    robot.wait(lambda: False, limit=3.0)
    robot.send_plan((0.0, 0.0), (0.5, -3.0), (0.6, -6.6))
    robot.wait(lambda: False, limit=1.0)
    robot.chair = (0.5, -1.8)
    robot.wait(lambda: False, limit=1.0)
    robot.send_plan((0.0, 0.0), (3.0, -4.0), (0.6, -6.6))

    assert robot.wait(lambda: robot.plans)
    assert "pick_visual_textual_representation" in robot.plans[0]  # nobody within 2.4 m
    robot.wait(lambda: False, limit=8.0)  # the representation is picked after 5 s, and the wait ends after 12 s
    robot.people["human_4"] = (3.3, -5.5)
    assert robot.wait(lambda: robot.ended)

    assert len(robot.plans) == 2
    names = [line.split("(")[1].split()[0] for line in robot.plans[1].splitlines()]
    assert names == ["pick_visual_representation", "explain_deviation", "explain_deviation_ended"]
    assert not any(robot.texts)
