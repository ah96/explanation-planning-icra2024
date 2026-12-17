"""Plans an explanation with ROS2Plan and has the plan dispatched.

ROS2Plan is the port of ROSPlan to ROS 2. Its nodes hold the state of the world
(knowledge base), write it as a PDDL problem, call the planner POPF, read the
plan, and dispatch its actions one after another. This class drives them:

1. the event becomes a fact of the knowledge base,
2. the problem is generated, planned, parsed and dispatched,
3. if an action fails, or its preconditions no longer hold, all of step 2 is
   repeated from the state in which the knowledge base is then.

The services of ROS2Plan hand their results on by topic. Each step therefore waits
for the message of the step before.
"""

from __future__ import annotations

import threading
import time

from diagnostic_msgs.msg import KeyValue
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from ros2plan_dispatch_msgs.msg import CompletePlan
from ros2plan_dispatch_msgs.srv import DispatchService
from ros2plan_knowledge_msgs.msg import KnowledgeItem
from ros2plan_knowledge_msgs.srv import GetDomainOperatorDetailsService, KnowledgeUpdateServiceArray
from std_msgs.msg import String
from std_srvs.srv import Empty

from .domain import EXPLANATION_FACTS, HUMAN, ROBOT
from .popf import Step, read_plan

KNOWLEDGE_BASE = "/ros2plan_knowledge_base"
#: how often one explanation is planned at most
MAX_PLANS = 20
#: longest time for a step of the planning, in seconds. The planner itself has its own limit.
STEP_TIMEOUT = 15.0
#: time for the node of the next step to receive the message as well, in seconds
HAND_OVER = 0.1
_KEYS = {ROBOT: "r", HUMAN: "h"}


class PlanningError(RuntimeError):
    pass


def fact(name: str) -> KnowledgeItem:
    """A fact of the domain about the robot, or about the robot and the human."""
    item = KnowledgeItem(knowledge_type=KnowledgeItem.FACT, attribute_name=name)
    item.values = [KeyValue(key=_KEYS[o], value=o) for o in EXPLANATION_FACTS[name]]
    return item


class PlanningSystem:

    def __init__(self, node: Node) -> None:
        self._log = node.get_logger()
        group = ReentrantCallbackGroup()
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self._update = node.create_client(KnowledgeUpdateServiceArray, f"{KNOWLEDGE_BASE}/update_array",
                                          callback_group=group)
        self._operator = node.create_client(GetDomainOperatorDetailsService,
                                            f"{KNOWLEDGE_BASE}/domain/operator_details", callback_group=group)
        self._steps = {name: node.create_client(Empty, name, callback_group=group)
                       for name in ("/problem_generation_server", "/planning_server", "/parse_plan")}
        self._dispatch = node.create_client(DispatchService, "/dispatch_plan", callback_group=group)
        self._arrived = {name: threading.Event() for name in self._steps}
        self._messages: dict[str, object] = {}
        for step, topic, kind in (("/problem_generation_server", "/problem_instance", String),
                                  ("/planning_server", "/planner_output", String),
                                  ("/parse_plan", "/complete_plan", CompletePlan)):
            node.create_subscription(kind, topic, lambda msg, s=step: self._on_message(s, msg), latched,
                                     callback_group=group)

    def ready(self) -> bool:
        return all(c.service_is_ready() for c in (self._update, self._operator, self._dispatch, *self._steps.values()))

    # -- the state ---------------------------------------------------------

    def change(self, add: tuple[str, ...] = (), remove: tuple[str, ...] = ()) -> None:
        """Add facts to the knowledge base, and remove others."""
        request = KnowledgeUpdateServiceArray.Request()
        for names, kind in ((remove, request.REMOVE_KNOWLEDGE), (add, request.ADD_KNOWLEDGE)):
            for name in names:
                request.knowledge.append(fact(name))
                request.update_type.append(kind)
        if not self._call(self._update, request).success:
            raise PlanningError("the knowledge base did not take the new facts")

    def apply_effects(self, action: str) -> None:
        """Add the facts that an action makes true at its end. No action of the domain makes one false."""
        answer = self._call(self._operator, GetDomainOperatorDetailsService.Request(name=action))
        self.change(add=tuple(effect.name for effect in answer.op.at_end_add_effects))

    def sense_distance(self, metres: float) -> None:
        """Keep the distance to the nearest human up to date. Does not wait for the answer."""
        if not self._update.service_is_ready():
            return
        item = KnowledgeItem(knowledge_type=KnowledgeItem.FUNCTION, attribute_name="distance_to_human",
                             function_value=metres)
        item.values = [KeyValue(key=_KEYS[o], value=o) for o in (ROBOT, HUMAN)]
        self._update.call_async(KnowledgeUpdateServiceArray.Request(
            update_type=[KnowledgeUpdateServiceArray.Request.ADD_KNOWLEDGE], knowledge=[item]))

    # -- planning ----------------------------------------------------------

    def explain(self, event: str, on_plan=lambda steps: None) -> None:
        """Plan and dispatch the explanation of an event, until it has ended.

        ``on_plan`` is called with each new plan. Blocks, so it must not run in a callback.
        """
        self.change(add=(f"{event}_happened",), remove=tuple(EXPLANATION_FACTS))
        for _ in range(MAX_PLANS):
            on_plan(self._plan())
            result = self._call(self._dispatch, DispatchService.Request(), timeout=None)
            if result.goal_achieved:
                return
            self._log.info("the plan no longer fits, planning again from the current state")
        raise PlanningError(f"no plan out of {MAX_PLANS} led to the end of the explanation")

    def _plan(self) -> list[Step]:
        for step, client in self._steps.items():
            self._arrived[step].clear()
            self._call(client, Empty.Request())
            if not self._arrived[step].wait(STEP_TIMEOUT):
                raise PlanningError(f"{step} gave no result")
            time.sleep(HAND_OVER)
        return read_plan(self._messages["/planning_server"].data)

    def _on_message(self, step: str, msg) -> None:
        self._messages[step] = msg
        self._arrived[step].set()

    def _call(self, client, request, timeout: float | None = STEP_TIMEOUT):
        """Call a service and wait for the answer, which another thread of the executor receives."""
        done = threading.Event()
        future = client.call_async(request)
        future.add_done_callback(lambda _: done.set())
        if not done.wait(timeout):
            raise PlanningError(f"no answer from {client.srv_name}")
        return future.result()
