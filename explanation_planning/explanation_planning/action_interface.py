"""Carries out the actions of an explanation plan.

ROS2Plan dispatches one action at a time on ``/action_dispatch`` and waits for the
feedback. This class gives each action its meaning: it detects, picks, waits and
explains, for as long as the plan says, and then writes the effects of the action
into the knowledge base.

Two actions can fail, and the robot then plans again from the state it is in:

* picking a representation fails if the human has crossed the representation
  threshold since the plan was made. The dispatcher checks facts but no numbers,
  so this is checked here.
* explaining fails if the human has crossed the threshold during the wait. The
  representation then has to be picked anew.
"""

from __future__ import annotations

import queue
import threading
import time
from collections.abc import Callable

from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.node import Node
from ros2plan_dispatch_msgs.msg import ActionDispatch, ActionFeedback

from .personality import VISUAL, VISUAL_TEXTUAL
from .planning_system import PlanningError, PlanningSystem

PICKS = {"pick_visual_representation": VISUAL, "pick_visual_textual_representation": VISUAL_TEXTUAL}
EXPLAINS = ("explain_failure", "explain_deviation")


class ActionInterface:
    """Runs the dispatched actions in a thread of its own.

    ``representation`` tells which representation fits at this moment. ``form`` forms the
    explanation, ``show`` shows it in a representation and ``hide`` takes it back.
    """

    def __init__(self, node: Node, planning: PlanningSystem, representation: Callable[[], str],
                 form: Callable[[], None], show: Callable[[str], None], hide: Callable[[], None]) -> None:
        self._log = node.get_logger()
        self._representation, self._form, self._show, self._hide = representation, form, show, hide
        self._planning = planning
        self._picked = VISUAL
        self._actions: queue.Queue[ActionDispatch] = queue.Queue()
        self._feedback = node.create_publisher(ActionFeedback, "/action_feedback", 10)
        node.create_subscription(ActionDispatch, "/action_dispatch", self._actions.put, 10,
                                 callback_group=ReentrantCallbackGroup())
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        while True:
            action = self._actions.get()
            self._report(action, ActionFeedback.ACTION_ENABLED)
            try:
                done = self._execute(action)
                if done:
                    self._planning.apply_effects(action.name)
            except PlanningError as error:
                self._log.error(f"{action.name}: {error}")
                done = False
            self._report(action, ActionFeedback.ACTION_SUCCEEDED_TO_GOAL_STATE if done else ActionFeedback.ACTION_FAILED)

    def _report(self, action: ActionDispatch, status: int) -> None:
        self._feedback.publish(ActionFeedback(action_id=action.action_id, plan_id=action.plan_id, status=status))

    def _execute(self, action: ActionDispatch) -> bool:
        if action.name in PICKS:
            if self._representation() != PICKS[action.name]:
                self._log.info(f"{action.name}: the human has crossed the threshold")
                return False
            self._picked = PICKS[action.name]
        elif action.name in EXPLAINS:
            if self._representation() != self._picked:
                self._log.info(f"{action.name}: the human has crossed the threshold during the wait")
                self._planning.change(remove=("representation_picked",))
                return False
            self._show(self._picked)
            time.sleep(action.duration)
            self._hide()
            return True
        elif action.name.endswith("_start"):
            self._form()
        time.sleep(action.duration)
        return True
