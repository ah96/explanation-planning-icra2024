"""The plan of one explanation.

    ros2 run explanation_planning plan_explanation --extroversion 0.0 --distance 2.0

It answers: what would a robot of this extroversion do, from the event to the end
of its explanation, with a human at this distance? ``--write <folder>`` saves the
domain and the problem in PDDL.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .domain import EVENTS, domain_text, problem_text
from .personality import Personality
from .popf import solve


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--extroversion", type=float, default=1.0, help="0 (introverted) to 1 (extroverted)")
    p.add_argument("--distance", type=float, default=2.0, help="distance to the nearest human, in metres")
    p.add_argument("--event", choices=EVENTS, default="failure")
    p.add_argument("--write", type=Path, help="folder for domain.pddl and problem.pddl")
    args = p.parse_args(argv)

    personality = Personality(args.extroversion)
    domain, problem = domain_text(personality), problem_text(personality, args.distance, args.event)
    if args.write:
        args.write.mkdir(parents=True, exist_ok=True)
        (args.write / "domain.pddl").write_text(domain)
        (args.write / "problem.pddl").write_text(problem)
    print(f"; threshold {personality.representation_threshold:g} m, timing and duration {personality.timing:g} s")
    for step in solve(domain, problem) or ["; no plan found"]:
        print(step)
