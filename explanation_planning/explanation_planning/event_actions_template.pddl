
(:durative-action detect_{event}
    :parameters (?r - robot)
    :duration (= ?duration 1)
    :condition (at start ({event}_happened ?r))
    :effect (and
        (at end ({event}_detected ?r))
        (at end (event_detected ?r))
    )
)

(:durative-action explain_{event}_start
    :parameters (?r - robot ?h - human)
    :duration (= ?duration 1)
    :condition (and
        (at start ({event}_detected ?r))
        (at start (human_detected ?r ?h))
    )
    :effect (at end (explanation_started ?r))
)

(:durative-action explain_{event}
    :parameters (?r - robot ?h - human)
    :duration (= ?duration {duration})
    :condition (and
        (at start ({event}_detected ?r))
        (at start (human_detected ?r ?h))
        (at start (representation_picked ?r))
        (at start (waited ?r))
    )
    :effect (at end (explained ?r ?h))
)

(:durative-action explain_{event}_ended
    :parameters (?r - robot ?h - human)
    :duration (= ?duration 1)
    :condition (and
        (at start ({event}_detected ?r))
        (at start (explained ?r ?h))
    )
    :effect (at end (explanation_ended ?r ?h))
)
