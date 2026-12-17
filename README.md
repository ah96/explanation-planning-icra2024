# explanation-planning-icra2024

A robot whose route is blocked has to decide whether to speak now or later, with a picture or also with words, and for how long. Here, these decisions are part of a plan. The explanation is a sequence of actions in a planning domain, and the robot's personality and the distance to the nearest human set when, how and how long it explains.

This is my code for

> Amar Halilovic and Senka Krivic (2024). Planning of Explanations for Robot Navigation. IEEE International Conference on Robotics and Automation (ICRA 2024), pp. 5478-5484. [doi:10.1109/ICRA57147.2024.10611000](https://doi.org/10.1109/ICRA57147.2024.10611000)

The work used ROSPlan with the planner POPF, ROS 1 and a simulated TIAGo robot. This repository runs without any of them. It has a small temporal planner of its own.

## Results at a glance

- The planner gives the two plans printed in the publication, line by line. The totally extroverted robot waits 1 s and explains for 1 s, visually and in words. The totally introverted robot waits 11 s and explains for 11 s, visually only.
- Users are more satisfied with visual and textual explanations (M = 4.62) than with visual ones (M = 4.24), t = -5.60.
- They are neutral to somewhat satisfied with a totally introverted robot (M = 3.47) and a totally extroverted one (M = 3.77), without a significant difference.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m experiments.plan_explanation --extroversion 0.0 --distance 2.0
python -m pytest
```

## Main commands

| Command | What it does | Time |
|---|---|---|
| `python -m experiments.plan_explanation --extroversion 1.0 --distance 2.0` | the plan of one explanation. `--write <folder>` saves its PDDL files. | 1 s |
| `python -m experiments.run_office --extroversion 1.0` | a scripted run through the office, with one planned explanation per event | 2 s |
| `python -m experiments.check_recorded_plans` | checks the four recorded plans against the recorded domain | 1 s |
| `python -m experiments.recompute_reported` | the reported numbers of the two user studies, needs the answers (see below) | 2 s |
| `python -m pytest` | the tests | 15 s |

Figures go to `outputs/`, which git ignores.

## What is here

```
explanation_planning/            the method: personality, PDDL reader, planner, office run, studies
experiments/                     one script per question
planning/domain_template.pddl    the explanation domain, reconstructed from the publication
planning/recorded/               the recorded domain, four problems and their plans
data/office/                     ontology, map and the three Gazebo worlds
tests/                           the statements above, and the formulas, as tests
TUTORIAL.md                      the method step by step, a tour of the code, and the files
```

## Two planning domains

`planning/recorded/` is the domain I have on file, with the plans POPF found for it. It has separate explanation actions for introverted and extroverted robots. The two plans printed in the publication come from another domain, in which the durations follow from the extroversion. That file is not here. `planning/domain_template.pddl` is a reconstruction from the printed plans and the text.

## The study data

The answers of the participants are not in this repository, since they are personal data. The code of the analysis is in `explanation_planning/studies.py`. The tests that need the answers are skipped without them.

## Related

[explainable_navigation](https://github.com/ah96/explainable_navigation) holds my explanation methods for ROS 2. [explanation-planning-rss2024](https://github.com/ah96/explanation-planning-rss2024) continues this work with probabilistic planning.

## License

MIT, see [LICENSE](LICENSE).
