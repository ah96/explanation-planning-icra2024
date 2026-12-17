"""One scripted run through the office, with one extroversion.

    python -m experiments.run_office --extroversion 1.0

It answers: which explanations does a robot with this extroversion plan when a
chair makes it deviate and a human makes it stop? The figures go to
``outputs/office_<percent>/``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from explanation_planning.office import run_office
from explanation_planning.problem import REPO_ROOT
from explanation_planning.render import save_explanation, save_overview


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--extroversion", type=float, default=1.0, help="0 (introverted) to 1 (extroverted)")
    p.add_argument("--out", type=Path, default=REPO_ROOT / "outputs", help="output folder")
    args = p.parse_args(argv)

    run = run_office(args.extroversion)
    out = args.out / f"office_{round(100 * args.extroversion):03d}"
    out.mkdir(parents=True, exist_ok=True)
    save_overview(out / "overview.png", run)
    for e in run.explanations:
        print(f"{e.event}, human at {e.distance_to_human:.2f} m: {e.plan.representation}, "
              f"after {e.plan.starts_after:g} s, for {e.plan.lasts:g} s")
        print(f"    {e.text or '(visual only)'}")
        save_explanation(out / f"{e.event}.png", run, e)
    print(f"written to {out}/")
    return 0 if run.reached_goal else 1


if __name__ == "__main__":
    sys.exit(main())
