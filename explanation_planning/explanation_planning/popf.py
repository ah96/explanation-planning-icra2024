"""Runs the planner POPF on a domain and a problem, without ROS2Plan around it.

The explanation node plans through ROS2Plan. This module is for a look at single
plans and for the tests. It uses the same program, the one that comes with
``ros2plan_planning_system``.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

_STEP = re.compile(r"^(\d+\.\d+): \(([^)]*)\)\s+\[(\d+\.\d+)\]", re.MULTILINE)


@dataclass(frozen=True)
class Step:
    """One action of a plan, in seconds."""

    start: float
    #: name and objects, as in ``wait tiago``
    action: str
    duration: float

    @property
    def name(self) -> str:
        return self.action.split()[0]

    def __str__(self) -> str:
        return f"{self.start:.3f}: ({self.action}) [{self.duration:.3f}]"


#: a search that does not end is stopped here, before it fills the memory of the computer
MAX_SECONDS, MAX_BYTES = 10, 2_000_000_000


def popf_command() -> list[str]:
    """POPF with a limit on time and memory. The domain and the problem follow as arguments."""
    return ["timeout", str(MAX_SECONDS), "prlimit", f"--as={MAX_BYTES}", str(popf_program())]


def popf_program() -> Path:
    from ament_index_python.packages import get_package_share_directory
    return Path(get_package_share_directory("ros2plan_planning_system")) / "common" / "bin" / "popf"


def read_plan(output: str) -> list[Step]:
    """The last plan in the output of POPF. It may print several, each better than the one before."""
    last = output.rsplit("; Plan found", 1)[-1] if "; Plan found" in output else output.rsplit("Solution Found", 1)[-1]
    return [Step(float(start), " ".join(action.split()), float(duration))
            for start, action, duration in _STEP.findall(last)]


def solve(domain: str, problem: str) -> list[Step] | None:
    """A plan for the given PDDL texts, or ``None``."""
    with tempfile.TemporaryDirectory() as folder:
        paths = Path(folder) / "domain.pddl", Path(folder) / "problem.pddl"
        for path, text in zip(paths, (domain, problem)):
            path.write_text(text)
        done = subprocess.run([*popf_command(), *map(str, paths)], capture_output=True, text=True, cwd=folder)
    return read_plan(done.stdout) or None
