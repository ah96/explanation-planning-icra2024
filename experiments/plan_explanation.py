"""The plan of one explanation, for a given extroversion and distance to the human.

    python -m experiments.plan_explanation --extroversion 1.0 --distance 2.0
    python -m experiments.plan_explanation --extroversion 0.0 --distance 2.0 --write outputs/pddl

It answers: when, how and for how long does this robot explain? With a distance
of 2 m, the extroversions 1.0 and 0.0 give the two plans of the publication.
``--write`` saves the domain and the problem, for use with another planner.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from explanation_planning.personality import Personality
from explanation_planning.problem import EVENTS, domain_text, plan_explanation, problem_text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--event", choices=EVENTS, default="failure")
    p.add_argument("--extroversion", type=float, default=1.0, help="0 (introverted) to 1 (extroverted)")
    p.add_argument("--distance", type=float, default=2.0, help="distance to the human, in metres")
    p.add_argument("--write", type=Path, help="folder for the domain and the problem file")
    args = p.parse_args(argv)

    personality = Personality(args.extroversion)
    plan = plan_explanation(args.event, personality, args.distance)
    for step in plan.steps:
        print(step)
    print(f"representation threshold {personality.representation_threshold:.2f} m, human at "
          f"{args.distance:.2f} m: {plan.representation}, after {plan.starts_after:g} s, for {plan.lasts:g} s")
    if args.write:
        args.write.mkdir(parents=True, exist_ok=True)
        (args.write / "domain.pddl").write_text(domain_text(args.event, personality))
        (args.write / "problem.pddl").write_text(problem_text(args.event, personality, args.distance))
        print(f"written to {args.write}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
