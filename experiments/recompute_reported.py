"""The reported numbers of the two user studies, recomputed from the answers.

    python -m experiments.recompute_reported

It answers: how satisfied were the groups, and do they differ? It needs the
answers of the participants, which are not part of this repository (see
``explanation_planning/studies.py``). The plot of the
answers goes to ``outputs/studies/``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from explanation_planning.problem import REPO_ROOT
from explanation_planning.render import save_answers
from explanation_planning.studies import STUDIES, STUDIES_FOLDER, compare, mean_and_sd, participants, pooled


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=REPO_ROOT / "outputs", help="output folder")
    args = p.parse_args(argv)
    if not STUDIES_FOLDER.is_dir():
        print(f"The answers of the studies are not part of this repository. Looked in {STUDIES_FOLDER}")
        return 1
    out = args.out / "studies"
    out.mkdir(parents=True, exist_ok=True)

    for study, groups in STUDIES.items():
        c = compare(study)
        ages, sexes = participants(study)
        mean, sd = mean_and_sd(ages)
        shares = ", ".join(f"{s.lower()} {100 * sexes.count(s) / len(sexes):.2f} %" for s in sorted(set(sexes)))
        print(f"{study}: {len(ages)} participants, age {min(ages):.0f} to {max(ages):.0f}, "
              f"M = {mean:.2f}, SD = {sd:.2f}, {shares}")
        for group, answers in zip(groups, (c.first, c.second)):
            mean, sd = mean_and_sd(pooled(answers))
            print(f"    {group}: n = {len(answers)}, M = {mean:.2f}, SD = {sd:.2f}")
        print(f"    t = {c.t:.2f}, p = {c.p:.3g}")
        save_answers(out / f"{study}.png", c, groups)
    print(f"written to {out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
