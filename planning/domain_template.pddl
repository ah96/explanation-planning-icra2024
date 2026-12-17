; The explanation domain of the plans shown in the publication.
;
; This file is a reconstruction, since the domain file that produced those plans
; is not among the recorded planning files. The names, the order and the durations of the actions are those of the
; printed plans, and the choice of the representation is Algorithm 1 of the
; publication. The predicates are mine, written anew.
;
; {event} is "failure" or "deviation". The printed plans explain a failure, and
; a deviation is handled in the same way here. {timing} and {duration} are the
; durations of wait and of explain_{event}, in seconds. explanation_planning/problem.py
; computes them from the extroversion and fills them in.

(define (domain explanation)

(:requirements :strips :typing :fluents :durative-actions)

(:types
    robot
    human
)

(:predicates
    ({event}_happened ?r - robot)
    ({event}_detected ?r - robot)
    (human_detected ?r - robot ?h - human)
    (explanation_started ?r - robot)
    (timing_calculated ?r - robot)
    (representation_picked ?r - robot)
    (duration_calculated ?r - robot)
    (waited ?r - robot)
    (explained ?r - robot ?h - human)
    (explanation_ended ?r - robot ?h - human)
)

(:functions
    (extroversion_probability ?r - robot)
    (representation_threshold ?r - robot)
    (distance_to_human ?r - robot ?h - human)
)

(:durative-action detect_{event}
    :parameters (?r - robot)
    :duration (= ?duration 1)
    :condition (at start ({event}_happened ?r))
    :effect (at end ({event}_detected ?r))
)

(:durative-action detect_human
    :parameters (?r - robot ?h - human)
    :duration (= ?duration 1)
    :condition (at start ({event}_detected ?r))
    :effect (at end (human_detected ?r ?h))
)

(:durative-action explain_{event}_start
    :parameters (?r - robot ?h - human)
    :duration (= ?duration 1)
    :condition (at start (human_detected ?r ?h))
    :effect (at end (explanation_started ?r))
)

(:durative-action calculate_explanation_timing
    :parameters (?r - robot)
    :duration (= ?duration 1)
    :condition (at start (explanation_started ?r))
    :effect (at end (timing_calculated ?r))
)

(:durative-action pick_visual_representation
    :parameters (?r - robot ?h - human)
    :duration (= ?duration 1)
    :condition (and
        (at start (timing_calculated ?r))
        (at start (human_detected ?r ?h))
        (at start (< (distance_to_human ?r ?h) (representation_threshold ?r)))
    )
    :effect (at end (representation_picked ?r))
)

(:durative-action pick_visual_textual_representation
    :parameters (?r - robot ?h - human)
    :duration (= ?duration 1)
    :condition (and
        (at start (timing_calculated ?r))
        (at start (human_detected ?r ?h))
        (at start (>= (distance_to_human ?r ?h) (representation_threshold ?r)))
    )
    :effect (at end (representation_picked ?r))
)

(:durative-action calculate_explanation_duration
    :parameters (?r - robot)
    :duration (= ?duration 1)
    :condition (at start (representation_picked ?r))
    :effect (at end (duration_calculated ?r))
)

(:durative-action wait
    :parameters (?r - robot)
    :duration (= ?duration {timing})
    :condition (at start (duration_calculated ?r))
    :effect (at end (waited ?r))
)

(:durative-action explain_{event}
    :parameters (?r - robot ?h - human)
    :duration (= ?duration {duration})
    :condition (and
        (at start (waited ?r))
        (at start (human_detected ?r ?h))
    )
    :effect (at end (explained ?r ?h))
)

(:durative-action explain_{event}_ended
    :parameters (?r - robot ?h - human)
    :duration (= ?duration 1)
    :condition (at start (explained ?r ?h))
    :effect (at end (explanation_ended ?r ?h))
)

)
