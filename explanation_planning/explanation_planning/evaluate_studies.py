"""The reported numbers of the two user studies, computed from the answers.

    ros2 run explanation_planning evaluate_studies <folder with the answers>

It answers: how satisfied were the groups, and do they differ? The answers of the
participants are not part of this repository (see ``studies.py``). The plots of the
answers go to ``outputs/studies/``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .render import save_answers
from .studies import STUDIES, compare, mean_and_sd, participants, pooled


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path, help="folder with the answers of the participants")
    p.add_argument("--out", type=Path, default=Path("outputs"), help="output folder")
    args = p.parse_args(argv)
    if not args.folder.is_dir():
        p.error(f"there is no folder {args.folder}")
    out = args.out / "studies"
    out.mkdir(parents=True, exist_ok=True)

    for study, groups in STUDIES.items():
        c = compare(args.folder, study)
        ages, sexes = participants(args.folder, study)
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
