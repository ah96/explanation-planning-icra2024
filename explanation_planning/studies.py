"""The two user studies, and their statistics.

The answers are not part of this repository, since they are data of participants.
They are read from the folder named by ``EXPLANATION_PLANNING_STUDIES``, or else
from ``explanation-planning-icra2024-data/studies`` next to this repository. One
file per group and one row per participant:

* ``representation``: 42 participants saw visual explanations, 42 saw visual and
  textual ones.
* ``extroversion``: 10 participants saw the explanations of a totally introverted
  robot, 10 those of a totally extroverted one.

Satisfaction is measured with seven statements, answered from 1 (strongly
disagree) to 5 (strongly agree). All answers of a group are pooled, and two
groups are compared with a two-sample t-test.

Age and sex are in files of their own, sorted, so that no answer can be traced
to a participant.
"""

from __future__ import annotations

import csv
import os
import statistics
from dataclasses import dataclass
from pathlib import Path

from scipy.stats import ttest_ind

from .problem import REPO_ROOT

STUDIES_FOLDER = Path(os.environ.get("EXPLANATION_PLANNING_STUDIES",
                                     REPO_ROOT.parent / "explanation-planning-icra2024-data" / "studies"))
#: study -> its first and its second group
STUDIES = {"representation": ("visual", "visual_textual"), "extroversion": ("introverted", "extroverted")}
#: the answer scale, from 1 to 5
SCALE = ("Strongly disagree", "Somewhat disagree", "Neutral", "Somewhat agree", "Strongly agree")


@dataclass(frozen=True)
class Comparison:
    """Two groups and the test between them."""

    study: str
    #: one row per participant, one answer per statement
    first: tuple[tuple[int, ...], ...]
    second: tuple[tuple[int, ...], ...]
    t: float
    p: float


def load_answers(study: str, group: str) -> tuple[tuple[int, ...], ...]:
    with open(STUDIES_FOLDER / f"{study}_{group}.csv", newline="") as fh:
        return tuple(tuple(int(a) for a in row) for row in list(csv.reader(fh))[1:])


def pooled(answers: tuple[tuple[int, ...], ...]) -> list[int]:
    return [a for row in answers for a in row]


def mean_and_sd(values: list[float]) -> tuple[float, float]:
    """Mean, and the standard deviation of a sample."""
    return statistics.fmean(values), statistics.stdev(values)


def compare(study: str) -> Comparison:
    first, second = (load_answers(study, g) for g in STUDIES[study])
    test = ttest_ind(pooled(first), pooled(second))
    return Comparison(study=study, first=first, second=second, t=float(test.statistic), p=float(test.pvalue))


def participants(study: str) -> tuple[list[float], list[str]]:
    """Ages and sexes. The two lists say nothing about who gave which answer."""
    with open(STUDIES_FOLDER / f"{study}_participants.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return [float(r["age"]) for r in rows], [r["sex"] for r in rows]


def answer_shares(answers: tuple[tuple[int, ...], ...]) -> list[list[float]]:
    """For each statement, the share of the participants per answer of the scale, in percent."""
    return [[100 * column.count(value) / len(column) for value in range(1, len(SCALE) + 1)]
            for column in zip(*answers)]
