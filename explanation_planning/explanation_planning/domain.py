"""Writes the planning domain and the problem, in PDDL.

The robot has to explain an event of its navigation, a failure or a deviation,
to the nearest human. The domain is the same for every robot except for the
durations of ``wait`` and ``explain``, which follow from the extroversion. The
problem holds the personality and the distance to the human as numeric facts.
"""

from __future__ import annotations

from pathlib import Path

from .personality import Personality

#: what can be explained
EVENTS = ("failure", "deviation")
#: names of the two objects of every problem
ROBOT, HUMAN = "tiago", "explainee"
#: the facts that one explanation adds, with the objects they speak about
EXPLANATION_FACTS = {
    **{f"{event}_{state}": (ROBOT,) for event in EVENTS for state in ("happened", "detected")},
    "event_detected": (ROBOT,), "human_detected": (ROBOT, HUMAN), "explanation_started": (ROBOT,),
    "timing_calculated": (ROBOT,), "representation_picked": (ROBOT,), "duration_calculated": (ROBOT,),
    "waited": (ROBOT,), "explained": (ROBOT, HUMAN), "explanation_ended": (ROBOT, HUMAN)}

_HERE = Path(__file__).resolve().parent
_PROBLEM = """\
(define (problem explain)
(:domain explanation)
(:objects
    {robot} - robot
    {human} - human
)
(:init
{facts}    (= (extroversion_probability {robot}) {extroversion:g})
    (= (representation_threshold {robot}) {threshold:.6g})
    (= (distance_to_human {robot} {human}) {distance:.6g})
)
(:goal (and (explanation_ended {robot} {human})))
)
"""


def domain_text(personality: Personality) -> str:
    event_actions = (_HERE / "event_actions_template.pddl").read_text()
    text = (_HERE / "domain_template.pddl").read_text().replace(
        "{event_actions}", "".join(event_actions.replace("{event}", event) for event in EVENTS))
    # the header of the template explains the two placeholders and is left out with them
    text = text[text.index("(define"):]
    return text.replace("{timing}", f"{personality.timing:g}").replace("{duration}", f"{personality.duration:g}")


def problem_text(personality: Personality, distance_to_human: float, event: str | None = None) -> str:
    """The problem of one event. Without an event it is the state of a robot that has nothing to explain yet."""
    if event is not None and event not in EVENTS:
        raise ValueError(f"unknown event '{event}', expected one of {EVENTS}")
    facts = f"    ({event}_happened {ROBOT})\n" if event else ""
    return _PROBLEM.format(robot=ROBOT, human=HUMAN, facts=facts, extroversion=personality.extroversion,
                           threshold=personality.representation_threshold, distance=distance_to_human)
