# explanation-planning-icra2024: tutorial

For a reader who is new to the topic. Each section on code names its file.

## Contents

1. The scenario
2. Planning in short
3. From extroversion to the attributes of an explanation
4. The explanation domain
5. The planner
6. The recorded domain and its plans
7. The office run
8. The user studies and the reported numbers
9. A tour of the code
10. Using the files with another planner or a simulation
11. Open work

## 1. The scenario

A robot fetches coffee in an office. A chair is moved into its way, and it takes another route: a deviation. Later a human steps into its way, no route is left, and it stops: a failure. After both events the robot owes the people around it an explanation. What it explains, when, how and how long is decided by a plan.

## 2. Planning in short

A planning domain lists actions. Each action has conditions, effects and, here, a duration. A problem lists the facts that hold at the start and the goal. A planner finds a sequence of actions that leads from the start to the goal. Domain and problem are written in the Planning Domain Definition Language (PDDL).

## 3. From extroversion to the attributes of an explanation

The extroversion `e` is a number from 0 (totally introverted) to 1 (totally extroverted). `personality.py` computes from it:

| Attribute | Formula | e = 0 | e = 1 |
|---|---|---|---|
| representation threshold | 3.6 - 2.4 e | 3.6 m | 1.2 m |
| timing, the wait before the explanation | N - N e + 1, with N = 10 | 11 s | 1 s |
| duration of the explanation | the same | 11 s | 1 s |

If the human is nearer than the threshold, the explanation is visual only. Otherwise it is visual and textual. The threshold spans the social zone in Hall's theory of social space, since extroverts accept others closer to them.

## 4. The explanation domain

`planning/domain_template.pddl` has ten actions. Nine of them form the plan:

1. detect the event, 2. detect the human, 3. start the explanation, 4. calculate the timing, 5. pick the representation, 6. calculate the duration, 7. wait, 8. explain, 9. end the explanation.

The representation is picked by one of two actions. Their conditions compare the distance to the human with the threshold, so exactly one of them is possible. The timing is the duration of `wait`, and the duration of the explanation is the duration of `explain_failure`. All other actions last 1 s.

`problem.py` fills the two durations into the template and writes the problem, with the extroversion, the threshold and the distance as facts.

The template is a reconstruction, since the domain file behind the printed plans is not among the recorded files. The names, the order and the durations of the actions are those of the printed plans. The predicates are written anew. The printed plans explain a failure, and the template treats a deviation in the same way. `tests/test_published_plans.py` compares the result with the printed plans line by line.

## 5. The planner

`pddl.py` reads the domain and the problem, and fills in the parameters of every action. It supports what these domains use and refuses everything else.

`planner.py` searches forward in time. In each state it starts an action whose conditions hold, or moves on to the end of the next running action. It expands the state first whose running actions end earliest, so the first plan it finds is a shortest one. The search is complete and meant for tasks of this size. `check` executes a given plan and names every condition that does not hold.

The publication used POPF, which leaves a gap of 0.001 s between an action and the next one that needs it. This planner leaves none.

## 6. The recorded domain and its plans

`planning/recorded/` holds one domain, four problems and four plans: an introverted and an extroverted robot, each at a deviation and at a failure. The publication does not print this domain. Its plans have other actions, see section 4.

The extroverted robot explains as soon as it has seen the event and the human. The introverted robot stops first, waits for a question, and then explains.

The plans are graphs in the DOT format. `recorded.py` places every action at its earliest time. `python -m experiments.check_recorded_plans` shows that all four reach their goal and that the planner of this repository finds the same actions. One duration differs: `explain_failure_introvert` lasts 2 s in the recorded plan and 5 s in the domain.

## 7. The office run

`office.py` moves the robot along its route without a simulator. It has the ontology, the start, the goal and the moved objects of the ROS 1 node. At each event it measures the distance to the nearest human, plans the explanation, and forms what the plan decides:

- the visual explanation (`layer.py`), a map in which near objects are yellow, far ones green, and the cause red,
- the textual explanation (`text.py`), with the sentences of the ROS 1 node.

The route is the shortest path on the map (`route.py`), not the one of the ROS navigation stack. The run uses no random number.

In the publication, the office was shown with explanations that did not depend on a personality. The combination of the office with planned explanations is made in this repository.

## 8. The user studies and the reported numbers

The answers of the participants are not in this repository, since they are personal data. `studies.py` describes the files it expects and where it looks for them: one file per group and one row per participant, with the answers to seven statements from 1 (strongly disagree) to 5 (strongly agree):

| | Statement |
|---|---|
| Q1 | I am able to understand the actions/behavior of the robot with the given explanation. |
| Q2 | I am satisfied with the explanation provided. |
| Q3 | The explanation provides sufficient details of the robot's actions and behaviors. |
| Q4 | The explanation accurately describes the movement and actions of the robot. |
| Q5 | The explanation provides reliable information about the robot's actions. |
| Q6 | The explanation describes the robot's actions efficiently. |
| Q7 | The explanation describes the robot's actions and situation completely. |

`studies.py` pools all answers of a group and compares two groups with a t-test, as in the publication.

| Study | Quantity | Reported | From the files |
|---|---|---|---|
| representation | participants, age | 84, M = 22.75, SD = 4.23 | the same |
| | share of female and male participants | 60.71 % and 38.10 % | 38.10 % and 60.71 % |
| | visual | M = 4.24, SD = 0.99 | M = 4.24, SD = 1.00 |
| | visual and textual | M = 4.62, SD = 0.58 | the same |
| | t-test | t = -5.6, p = 3.28e-08 | t = -5.60, p = 3.29e-08 |
| extroversion | participants, age, share of male participants | 20, M = 27.45, SD = 5.47, 60 % | the same |
| | introverted | M = 3.47, SD = 1.21 | the same |
| | extroverted | M = 3.77, SD = 0.77 | M = 3.77, SD = 0.87 |

Two differences are roundings, the SD of the visual group (0.9989) and the p-value (3.286e-08). The shares of female and male participants are exchanged, and the SD of the extroverted group differs in one digit.

## 9. A tour of the code

In reading order: `personality.py`, `planning/domain_template.pddl`, `problem.py`, `pddl.py`, `planner.py`, `recorded.py`. Then the office: `ontology.py`, `semantic_map.py`, `route.py`, `deviation.py`, `layer.py`, `text.py`, `office.py`. Then `studies.py` and `render.py`, and the four scripts in `experiments/`.

## 10. Using the files with another planner or a simulation

`python -m experiments.plan_explanation --write <folder>` saves a domain and a problem in PDDL 2.1. They need a temporal planner with numeric conditions. I have not run them with another planner.

`data/office/worlds/` holds three worlds for Gazebo Classic: the office, the office without a floor, and the office with a floor and people. `data/office/map/` is the map for the ROS navigation stack. A point of the map frame is `(x - 9, y + 9)` in the coordinates of the ontology and the worlds.

## 11. Open work

- The personality is fixed during a plan. A robot could sense and adapt it.
- The distance to the human is measured once, at the event. A human who moves during the wait would need a new plan.
