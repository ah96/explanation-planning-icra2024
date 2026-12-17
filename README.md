# explanation-planning-icra2024

A robot whose route is blocked has to decide whether to speak now or later, with a picture or also with words, and for how long. Here, these decisions are part of a plan. The explanation is a sequence of actions in a planning domain, and the robot's personality and the distance to the nearest human set when, how and how long it explains.

This is the code for

> Amar Halilovic and Senka Krivic (2024). Planning of Explanations for Robot Navigation. IEEE International Conference on Robotics and Automation (ICRA 2024), pp. 5478-5484. [doi:10.1109/ICRA57147.2024.10611000](https://doi.org/10.1109/ICRA57147.2024.10611000)

The work of the publication used ROS 1 with ROSPlan, the planner POPF, `move_base` and Gazebo Classic. This repository holds the implementation for ROS 2. [ROS2Plan](https://github.com/ah96/ROS2Plan), my port of ROSPlan, keeps the state of the world, plans with POPF and dispatches the plan. The office of the publication is a simulation with a TIAGo robot, Nav2 and the current Gazebo. I use it with ROS 2 Lyrical on Ubuntu 26.04.

## Installation

With ROS 2 Lyrical installed and `rosdep` set up (`sudo rosdep init && rosdep update`, once per computer):

```bash
source /opt/ros/lyrical/setup.bash
sudo apt install bison flex default-jdk libboost-filesystem-dev
mkdir -p ~/explanations_ws/src && cd ~/explanations_ws/src
git clone https://github.com/ah96/explanation-planning-icra2024.git
git clone -b lyrical https://github.com/ah96/ROS2Plan.git
cd ..
rosdep install --from-paths src --ignore-src -y
colcon build
source install/setup.bash
```

`rosdep` installs Nav2 (`ros-lyrical-nav2-bringup`) and Gazebo (`ros-lyrical-ros-gz-sim`, `ros-lyrical-ros-gz-bridge`). POPF comes with ROS2Plan.

## Running

```bash
ros2 launch explanation_planning_sim office.launch.py extroversion:=1.0
```

Gazebo and RViz open. The robot drives to the coffee machine. A chair is moved into its way and it takes another route, then a person steps into its way and it stops. It plans an explanation of both events and carries it out. The launch ends when the robot has reached its goal, after about two minutes.

| Command | What it does |
|---|---|
| `ros2 launch explanation_planning_sim office.launch.py extroversion:=0.0` | one run, at any extroversion from 0 to 1. `gui:=false rviz:=false` runs it without windows. |
| `ros2 run explanation_planning plan_explanation --extroversion 0.0 --distance 2.0` | the plan of one explanation, without a robot. `--write <folder>` saves its PDDL files. |
| `ros2 launch explanation_planning explanations.launch.py` | ROS2Plan and the explanation node alone, for a robot that already uses Nav2 |
| `ros2 run explanation_planning evaluate_studies <folder>` | the reported numbers of the two user studies, needs the answers (see below) |
| `colcon test --packages-select explanation_planning explanation_planning_sim && colcon test-result --verbose` | the tests |

All commands run in the workspace folder. The plans appear in the terminal and on the topic `/explanation_plan`.

## Results of the publication

- POPF gives the two plans printed in the publication. The totally extroverted robot waits 1 s and explains for 1 s, visually and in words. The totally introverted robot waits 11 s and explains for 11 s, visually only.
- Users are more satisfied with visual and textual explanations (M = 4.62) than with visual ones (M = 4.24), t = -5.60.
- They are neutral to somewhat satisfied with a totally introverted robot (M = 3.47) and a totally extroverted one (M = 3.77), without a significant difference.

## What is here

```
explanation_planning/       ROS 2 package of the method: the planning domain, the explanation node, its launch file, tests
explanation_planning_sim/   ROS 2 package of the office: world, TIAGo, map, Nav2 parameters, moved chair and person
results/recorded_plans/     a domain, four problems and their plans, recorded with ROSPlan
TUTORIAL.md                 the method step by step, the nodes, the simulation, and what changed from ROS 1
```

## Two planning domains

`results/recorded_plans/` is the domain I have on file, with the plans POPF found for it. It has separate explanation actions for introverted and extroverted robots. The two plans printed in the publication come from another domain, in which the durations follow from the extroversion. That file is not here. The domain of this implementation is a reconstruction from the printed plans and the text.

## The study data

The answers of the participants are not in this repository, since they are personal data. The code of the analysis is in `explanation_planning/explanation_planning/studies.py`. The tests that need the answers are skipped without them.

## Related

[explainable_navigation](https://github.com/ah96/explainable_navigation) holds my explanation methods for ROS 2. [explanation-planning-rss2024](https://github.com/ah96/explanation-planning-rss2024) continues this work with probabilistic planning.

## License

MIT, see [LICENSE](LICENSE). Two parts come from others under the Apache License 2.0: the description of the TIAGo in `explanation_planning_sim/models/tiago/` by PAL Robotics, with its licences in the folder, and the default Nav2 parameters that `explanation_planning_sim/config/nav2.yaml` is based on.
