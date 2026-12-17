"""The textual explanation: short statements of what happened and what the robot does.

The sentences are those of the ROS 1 node of the office scenario.
"""

from __future__ import annotations


def explanation_text(event: str, label: str) -> str:
    """The statement for an object that made the robot deviate or stop."""
    if event == "deviation":
        return f"Obstruction: '{label}'. Rerouting."
    if event == "failure":
        return f"Moving obstruction: '{label}'. '{label.capitalize()}, please move!'"
    raise ValueError(f"unknown event '{event}'")
