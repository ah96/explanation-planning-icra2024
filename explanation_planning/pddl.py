"""A reader for the part of PDDL 2.1 that the domains here use.

Typed objects, durative actions with a constant duration, conditions and effects
``at start`` and ``at end``, conditions ``over all``, negation, and comparisons
of numeric functions whose values do not change. Anything else raises an error,
so that a domain is never read wrongly without notice.
"""

from __future__ import annotations

import itertools
import operator
import re
from dataclasses import dataclass, field

Fact = tuple[str, ...]

_COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "=": operator.eq}
_WHEN = {("at", "start"): "start", ("at", "end"): "end", ("over", "all"): "all"}


@dataclass(frozen=True)
class Literals:
    """Facts that have to hold or are added, and facts that must not hold or are deleted."""

    positive: frozenset[Fact] = frozenset()
    negative: frozenset[Fact] = frozenset()

    def hold_in(self, facts: frozenset[Fact]) -> bool:
        return self.positive <= facts and not self.negative & facts

    def applied_to(self, facts: frozenset[Fact]) -> frozenset[Fact]:
        return (facts - self.negative) | self.positive


@dataclass(frozen=True)
class Action:
    """A durative action with its parameters filled in."""

    name: str
    arguments: tuple[str, ...]
    #: in seconds
    duration: float
    #: conditions by the time they are checked: ``"start"``, ``"all"``, ``"end"``
    conditions: dict[str, Literals] = field(hash=False)
    #: effects by the time they happen: ``"start"``, ``"end"``
    effects: dict[str, Literals] = field(hash=False)

    def __str__(self) -> str:
        return f"({' '.join((self.name, *self.arguments))})"


@dataclass(frozen=True)
class Task:
    """A domain and a problem, with every action that is possible in it."""

    name: str
    actions: tuple[Action, ...]
    initial: frozenset[Fact]
    goal: Literals


def parse(text: str) -> list:
    """Nested lists of the words of a PDDL file."""
    text = re.sub(r";.*", "", text).lower().replace(",", " ")
    text = re.sub(r"(?<=[\w)])\?", " ?", text)  # "deviating?r" is "deviating ?r"
    stack: list[list] = [[]]
    for token in re.findall(r"[()]|[^\s()]+", text):
        if token == "(":
            stack.append([])
        elif token == ")":
            if len(stack) == 1:
                raise ValueError("a parenthesis is closed that was not opened")
            closed = stack.pop()
            stack[-1].append(closed)
        else:
            stack[-1].append(token)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("the parentheses do not match")
    return stack[0][0]


def _typed(words: list[str]) -> list[tuple[str, str]]:
    """``a b - t`` as ``[(a, t), (b, t)]``."""
    out: list[tuple[str, str]] = []
    waiting: list[str] = []
    rest = iter(words)
    for word in rest:
        if word == "-":
            kind = next(rest)
            out += [(w, kind) for w in waiting]
            waiting = []
        else:
            waiting.append(word)
    return out + [(w, "object") for w in waiting]


def _conjuncts(expression: list) -> list:
    if not expression:
        return []
    return expression[1:] if expression[0] == "and" else [expression]


def _literals(expressions: list) -> Literals:
    positive, negative = set(), set()
    for e in expressions:
        if e[0] == "not":
            negative.add(tuple(e[1]))
        elif e[0] in ("or", "imply", "forall", "exists", "when", "increase", "decrease", "assign"):
            raise ValueError(f"'{e[0]}' is not supported")
        else:
            positive.add(tuple(e))
    return Literals(frozenset(positive), frozenset(negative))


def _timed(expression: list) -> dict[str, list]:
    out: dict[str, list] = {"start": [], "all": [], "end": []}
    for e in _conjuncts(expression):
        when = _WHEN.get(tuple(e[:2]))
        if when is None:
            raise ValueError(f"expected 'at start', 'at end' or 'over all', got {e}")
        out[when] += _conjuncts(e[2])
    return out


def _substitute(expression: list | str, binding: dict[str, str]) -> list | str:
    if isinstance(expression, str):
        return binding.get(expression, expression)
    return [_substitute(e, binding) for e in expression]


def _value(term: list | str, numbers: dict[Fact, float]) -> float:
    return float(term) if isinstance(term, str) else numbers[tuple(term)]


def _ground(schema: list, objects: dict[str, str], numbers: dict[Fact, float]) -> list[Action]:
    """Every instance of an action schema whose numeric conditions hold."""
    name, parts = schema[1], dict(zip(schema[2::2], schema[3::2]))
    parameters = _typed(parts[":parameters"])
    duration = parts[":duration"]
    if duration[:2] != ["=", "?duration"] or not isinstance(duration[2], str):
        raise ValueError(f"{name}: only a constant duration is supported")
    choices = [[o for o, kind in objects.items() if kind == wanted] for _, wanted in parameters]
    actions = []
    for values in itertools.product(*choices):
        binding = {p: v for (p, _), v in zip(parameters, values)}
        conditions = _timed(_substitute(parts.get(":condition", []), binding))
        effects = _timed(_substitute(parts[":effect"], binding))
        comparisons = [c for group in conditions.values() for c in group if c[0] in _COMPARE]
        if not all(_COMPARE[c[0]](_value(c[1], numbers), _value(c[2], numbers)) for c in comparisons):
            continue
        actions.append(Action(
            name=name, arguments=tuple(values), duration=float(duration[2]),
            conditions={w: _literals([c for c in g if c[0] not in _COMPARE]) for w, g in conditions.items()},
            effects={w: _literals(effects[w]) for w in ("start", "end")},
        ))
    return actions


def load_task(domain_text: str, problem_text: str) -> Task:
    """Read a domain and a problem, and fill in the parameters of the actions."""
    domain, problem = parse(domain_text), parse(problem_text)
    sections = {s[0]: s[1:] for s in problem[1:]}
    if sections[":domain"][0] != domain[1][1]:
        raise ValueError(f"the problem is for domain '{sections[':domain'][0]}', not '{domain[1][1]}'")
    objects = dict(_typed(sections[":objects"]))
    numbers = {tuple(f[1]): float(f[2]) for f in sections[":init"] if f[0] == "="}
    actions = [a for s in domain[2:] if s[0] == ":durative-action" for a in _ground(s, objects, numbers)]
    return Task(
        name=sections["problem"][0], actions=tuple(actions),
        initial=frozenset(tuple(f) for f in sections[":init"] if f[0] != "="),
        goal=_literals(_conjuncts(sections[":goal"][0])),
    )
