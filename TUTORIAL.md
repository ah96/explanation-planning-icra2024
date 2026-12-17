# explanation-planning-icra2024: tutorial

For a reader who is new to the topic. Each section on code names its file. Files without a folder are in `explanation_planning/explanation_planning/`.

## Contents

1. The scenario
2. Planning in short
3. From extroversion to the attributes of an explanation
4. The explanation domain
5. From an event to its explanation
6. The explanation node
7. The simulation
8. From ROS 1 to ROS 2
9. The recorded domain and its plans
10. The user studies and the reported numbers
11. Another room or another robot
12. A tour of the code
13. Open work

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

The domain is in `domain_template.pddl` and `event_actions_template.pddl`. Nine actions form a plan:

1. detect the event, 2. detect the human, 3. start the explanation, 4. calculate the timing, 5. pick the representation, 6. calculate the duration, 7. wait, 8. explain, 9. end the explanation.

The representation is picked by one of two actions. Their conditions compare the distance to the human with the threshold, so exactly one of them is possible. The timing is the duration of `wait`, and the duration of the explanation is the duration of `explain_failure` or `explain_deviation`. All other actions last 1 s.

PDDL has no calculation of durations at planning time. `domain.py` therefore computes the two durations from the extroversion and writes them into the domain when the launch file starts. The extroversion, the threshold and the distance are numeric facts of the problem.

The domain is a reconstruction, since the file behind the printed plans is not among the recorded files. The names, the order and the durations of the actions are those of the printed plans. The predicates are written anew. The printed plans explain a failure, and a deviation is treated in the same way. `test/test_plans.py` compares the plans with the printed ones line by line. POPF leaves 0.001 s between an action and the next one that needs it.

One line of the domain needs an explanation: `detect_human` increases the distance to the human by 0. POPF drops every action with a condition on a number that no action changes, and this line keeps the two actions that pick the representation.

## 5. From an event to its explanation

`planning_system.py` drives the nodes of ROS2Plan:

1. The event becomes a fact of the knowledge base, for example `(failure_happened tiago)`.
2. ROS2Plan writes the state of the knowledge base as a problem, calls POPF, reads the plan, and dispatches its actions one after another.
3. `action_interface.py` carries out each action and reports when it has ended. Its effects go into the knowledge base.

The plan can stop fitting while it is carried out, since people move. Two actions check this:

- **Picking the representation** fails if the human has crossed the threshold since the plan was made.
- **Explaining** fails if the human has crossed the threshold during the wait. The representation then counts as not picked.

After a failed action the robot plans again from the state it is in. A person who comes nearer during the wait, for example, gives a second plan with three actions: pick the visual representation, explain, end. `test/test_replanning.py` shows this case.

Events are explained one after the other. An event that happens during an explanation waits until this one has ended.

## 6. The explanation node

`node.py` connects the method to the robot. While the robot drives, it shows the heat map of the objects around it. During an explanation, the cause is red, with the route the robot left in grey, and with a sentence if the representation has words.

- **A deviation** happens when the middle points of two global plans in a row are more than 1 m apart after something was moved. What was moved is the cause.
- **A failure** happens when the navigation goal is aborted or cancelled. The cause is what was moved last, or else the nearest object.

| Topic | Type | What it is |
|---|---|---|
| in: `/plan` | `nav_msgs/Path` | the global plan of Nav2 |
| in: `/navigate_to_pose/_action/status` | `action_msgs/GoalStatusArray` | whether the navigation failed |
| in: `/model_poses` | `tf2_msgs/TFMessage` | the poses of the movable objects and of the people, with their names |
| in: TF | | the pose of the robot in the map |
| out: `/explanation_layer` | `sensor_msgs/PointCloud2` | the visual explanation |
| out: `/textual_explanation` | `std_msgs/String` | the textual explanation |
| out: `/explanation_plan` | `std_msgs/String` | each plan, as POPF writes it |
| out: `/explanation_ended` | `std_msgs/String` | the event whose explanation is over |
| out: `/path_markers`, `/old_path_markers` | `visualization_msgs/MarkerArray` | the current global plan in light blue, and the one the robot left in grey |
| out: `/movement_arrows` | `visualization_msgs/MarkerArray` | the sides to which the shown objects can be moved |
| out: `/semantic_map`, `/semantic_labels` | `PointCloud2`, `MarkerArray` | the ontology |
| out: `/textual_explanation_marker` | `visualization_msgs/MarkerArray` | the text next to the robot, for RViz |

| Parameter | Default | What it sets |
|---|---|---|
| `extroversion` | 1.0 | the personality, from 0 to 1 |
| `ontology`, `map_info` | the office | the objects of the room, and the size of the semantic map |
| `world_origin` | 9.0, -9.0 | where the origin of the ontology lies in the map |
| `robot_frame` | `base_footprint` | the frame of the robot |
| `tick_period` | 0.35 | seconds between two heat maps |

## 7. The simulation

`office.launch.py` in `explanation_planning_sim` starts Gazebo with the world, the TIAGo, Nav2, ROS2Plan, the explanation node and RViz, and the node `scenario`. `scenario.py` sends the goal and moves the chair and the person when the robot comes nearer than 1.5 m. The positions are in `config/office.yaml`.

When the person steps into the way, the scenario cancels the goal, as in the ROS 1 experiments. Nav2 would find a way around a single person. The person leaves when the robot has explained the failure, and the goal is sent again.

Two files are generated and must not be edited by hand. Run the scripts again after a change, in the folder `explanation_planning_sim`:

```bash
python3 -m explanation_planning_sim.make_world --ros1 worlds/ros1/icra_office_w_floor_and_people.world \
    --ontology ../explanation_planning/data/office/ontology.csv --name office --out worlds/office.sdf
python3 -m explanation_planning_sim.make_tiago
```

- **The world** is built from a world of the ROS 1 experiments and the ontology. Walls and bookshelves are copied. Most of the furniture and the people were meshes of other authors that are not part of this repository, so simple shapes of the same size stand in their place.
- **The robot** is PAL Robotics' TIAGo with its arm tucked. Gazebo drives its wheels directly, without PAL's control software.

The map has its origin where the robot starts. A point `(x, y)` of the ontology and of the world is `(x + 9, y - 9)` in the map. `worlds/ros1/` holds the three worlds for Gazebo Classic: the office, the office without a floor, and the office with a floor and people.

## 8. From ROS 1 to ROS 2

| In the publication | Here |
|---|---|
| ROS 1, `move_base` | ROS 2, Nav2 |
| ROSPlan with POPF | ROS2Plan with POPF |
| Gazebo Classic | the current Gazebo (`gz sim`) |
| `/gazebo/model_states`, `/gazebo/set_model_state` | `/model_poses`, and the service `/world/office/set_pose` |
| PAL's simulation of the TIAGo | `models/tiago_gz.urdf` |

These things differ, each for a reason:

- **Explanations in the office**: in the publication, the office was shown with explanations that did not depend on a personality, and their texts came at fixed times. Here they are planned, so that the office shows the whole method.
- **The person**: they stayed for 8 s. Now they stay until the failure is explained, since the introverted robot begins to explain only after about 17 s.
- **People in the semantic map**: they are squares of 0.4 m. They have no size in the ontology and would be a single cell.
- **Controller**: Regulated Pure Pursuit, since the default controller of Nav2 cuts the corners of narrow aisles.
- **Odometry**: it is exact, so the localisation expects little noise.

## 9. The recorded domain and its plans

`results/recorded_plans/` holds one domain, four problems and four plans: an introverted and an extroverted robot, each at a deviation and at a failure. The publication does not print this domain. Its plans have other actions, see section 4.

The extroverted robot explains as soon as it has seen the event and the human. The introverted robot stops first, waits for a question, and then explains.

The plans are graphs in the DOT format. `test/test_plans.py` shows that POPF still finds the same actions. One duration differs: `explain_failure_introvert` lasts 2 s in the recorded plan and 5 s in the domain.

## 10. The user studies and the reported numbers

The answers of the participants are not in this repository, since they are personal data. `studies.py` describes the files it expects: one file per group and one row per participant, with the answers to seven statements from 1 (strongly disagree) to 5 (strongly agree):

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

## 11. Another room or another robot

For a room of your own:

1. Write an ontology with the columns of `data/office/ontology.csv`, and a map geometry like `data/office/map_info.csv`.
2. Set `world_origin_x` and `world_origin_y` to the place of its origin in your map.
3. Publish the poses of the movable objects and of the people on `/model_poses`, for example from a motion capture system or a detector. The names have to be those of the ontology, and the names of people start with `human`.
4. Start Nav2 as usual, then `explanations.launch.py` with your files.

I have run this only with the simulated TIAGo.

## 12. A tour of the code

In reading order: `personality.py`, the two PDDL templates, `domain.py`, `popf.py`, `plan_explanation.py`. Then the room: `ontology.py`, `semantic_map.py`, `deviation.py`, `layer.py`, `text.py`, `world.py`. Then the robot: `planning_system.py`, `action_interface.py`, `messages.py`, `node.py`. `studies.py`, `render.py` and `evaluate_studies.py` are for the user studies. In `explanation_planning_sim`: `scenario.py`, `model_poses.py`, `make_world.py`, `make_tiago.py`.

## 13. Open work

- The personality is fixed during a run, since the durations are written into the domain. A robot could sense and adapt it.
- The plan has no actions of the navigation itself. The robot could also plan whether it stops to explain.
