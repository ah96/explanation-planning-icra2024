"""The reported numbers of the user studies, recomputed from the answers.

The answers are not part of this repository. Without them these tests are skipped.
"""

import csv
from pathlib import Path

import pytest

from explanation_planning.studies import compare, mean_and_sd, participants, pooled

REPO = Path(__file__).resolve().parents[2]
ANSWERS = REPO.parent / "explanation-planning-icra2024-data" / "studies"
needs_answers = pytest.mark.skipif(not ANSWERS.is_dir(), reason="the answers are not in this repository")


@needs_answers
def test_the_study_on_representation_gives_the_reported_statistics():
    c = compare(ANSWERS, "representation")
    assert len(c.first) == len(c.second) == 42
    visual, both = mean_and_sd(pooled(c.first)), mean_and_sd(pooled(c.second))
    assert round(visual[0], 2) == 4.24
    assert visual[1] == pytest.approx(0.99, abs=0.01)  # 0.9989, printed as 0.99
    assert (round(both[0], 2), round(both[1], 2)) == (4.62, 0.58)
    assert round(c.t, 1) == -5.6
    assert c.p == pytest.approx(3.28e-08, rel=0.01)
    ages, _ = participants(ANSWERS, "representation")
    assert (len(ages), min(ages), max(ages)) == (84, 19, 40)
    assert tuple(round(v, 2) for v in mean_and_sd(ages)) == (22.75, 4.23)


@needs_answers
def test_the_study_on_extroversion_gives_the_reported_means():
    c = compare(ANSWERS, "extroversion")
    assert len(c.first) == len(c.second) == 10
    assert tuple(round(v, 2) for v in mean_and_sd(pooled(c.first))) == (3.47, 1.21)
    assert round(mean_and_sd(pooled(c.second))[0], 2) == 3.77
    assert c.p > 0.05  # no significant difference, as reported
    ages, sexes = participants(ANSWERS, "extroversion")
    assert (len(ages), min(ages), max(ages)) == (20, 21, 40)
    assert tuple(round(v, 2) for v in mean_and_sd(ages)) == (27.45, 5.47)
    assert sexes.count("Male") == 12


def test_the_repository_holds_no_answers_of_participants():
    for path in REPO.rglob("*.csv"):
        if not {"outputs", ".venv", "build", "install", "log"} & set(path.relative_to(REPO).parts):
            with open(path, newline="") as fh:
                header = {h.lower() for h in next(csv.reader(fh))}
            assert not header & {"age", "sex", "q1"}, path.name
