"""The planner and the plan check on tasks with a known answer."""

import pytest

from explanation_planning.pddl import load_task, parse
from explanation_planning.planner import Step, check, makespan, solve

DOMAIN = """
(define (domain kitchen)
(:types cook dish)
(:predicates (free ?c - cook) (cooked ?d - dish) (served ?d - dish) (hot ?d - dish))
(:functions (skill ?c - cook))
(:durative-action cook_dish
  :parameters (?c - cook ?d - dish) :duration (= ?duration 3)
  :condition (and (at start (free ?c)) (at start (>= (skill ?c) 1)))
  :effect (and (at start (not (free ?c))) (at end (free ?c)) (at end (cooked ?d)) (at start (hot ?d))))
(:durative-action serve
  :parameters (?d - dish) :duration (= ?duration 1)
  :condition (and (at start (cooked ?d)) (over all (hot ?d)))
  :effect (at end (served ?d)))
)"""


def _problem(cooks: str, skills: str, goal: str = "(and (served soup) (served rice))") -> str:
    free = " ".join(f"(free {c})" for c in cooks.split())
    return f"""(define (problem dinner) (:domain kitchen)
        (:objects {cooks} - cook soup rice - dish) (:init {free} {skills}) (:goal {goal}))"""


def test_actions_run_at_the_same_time_where_they_can():
    two = solve(load_task(DOMAIN, _problem("ana ben", "(= (skill ana) 1) (= (skill ben) 1)")))
    assert makespan(two) == 4 and len(two) == 4
    one = solve(load_task(DOMAIN, _problem("ana", "(= (skill ana) 1)")))
    assert makespan(one) == 7  # one cook makes one dish after the other


def test_an_action_whose_numeric_condition_fails_is_never_used():
    task = load_task(DOMAIN, _problem("ana ben", "(= (skill ana) 1) (= (skill ben) 0)"))
    assert {a.arguments[0] for a in task.actions if a.name == "cook_dish"} == {"ana"}


def test_a_task_without_a_solution_has_no_plan():
    assert solve(load_task(DOMAIN, _problem("ana", "(= (skill ana) 0)"))) is None


def test_the_check_names_what_is_wrong():
    task = load_task(DOMAIN, _problem("ana", "(= (skill ana) 1)", goal="(served soup)"))
    by_name = {str(a): a for a in task.actions}
    cook, serve = by_name["(cook_dish ana soup)"], by_name["(serve soup)"]
    assert check(task, [Step(0, cook), Step(3, serve)]) == []
    assert "cooked soup" in check(task, [Step(0, cook), Step(2, serve)])[0]
    assert check(task, [Step(0, cook)]) == ["the goal does not hold at the end"]


def test_what_the_reader_does_not_support_is_refused():
    with pytest.raises(ValueError):
        parse("(define (domain x)")
    with pytest.raises(ValueError):
        load_task(DOMAIN.replace("(at start (cooked ?d))", "(at start (or (cooked ?d) (hot ?d)))"),
                  _problem("ana", "(= (skill ana) 1)"))
