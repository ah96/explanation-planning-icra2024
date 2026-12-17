"""The planned explanations, for a robot that already navigates with Nav2.

    ros2 launch explanation_planning explanations.launch.py extroversion:=0.7 \\
        ontology:=/path/to/ontology.csv map_info:=/path/to/map_info.csv

Starts ROS2Plan with the explanation domain, the explanation node and RViz. Without the two files the node uses those of the office.
"""

import os
import tempfile

from ament_index_python.packages import get_package_share_directory
from explanation_planning.domain import domain_text, problem_text
from explanation_planning.personality import Personality
from explanation_planning.popf import popf_command
from explanation_planning.world import NOBODY_M
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def start(context) -> list:
    share = get_package_share_directory("explanation_planning")
    personality = Personality(float(LaunchConfiguration("extroversion").perform(context)))
    # the durations of the actions follow from the personality, so the domain is written for this run
    folder = tempfile.mkdtemp(prefix="explanation_planning_")
    domain, state = os.path.join(folder, "domain.pddl"), os.path.join(folder, "state.pddl")
    with open(domain, "w") as fh:
        fh.write(domain_text(personality))
    with open(state, "w") as fh:
        fh.write(problem_text(personality, NOBODY_M))

    def value(name: str, kind: type) -> ParameterValue:
        return ParameterValue(LaunchConfiguration(name), value_type=kind)

    use_sim_time = value("use_sim_time", bool)
    knowledge_base, problem = {"knowledge_base": "ros2plan_knowledge_base"}, os.path.join(folder, "problem.pddl")
    ros2plan = [
        Node(package="ros2plan_knowledge_base", executable="knowledgeBase", name="ros2plan_knowledge_base",
             parameters=[{"domain_path": domain, "problem_path": state}]),
        Node(package="ros2plan_planning_system", executable="problemInterface",
             parameters=[knowledge_base, {"domain_path": domain, "problem_path": problem, "planning_language": "PDDL"}]),
        Node(package="ros2plan_planning_system", executable="popf_planner_interface",
             parameters=[{"use_problem_topic": True, "domain_path": domain, "problem_path": problem,
                          "data_path": folder + "/",
                          "planner_command": " ".join([*popf_command(), "DOMAIN", "PROBLEM"])}]),
        Node(package="ros2plan_planning_system", executable="pddl_simple_plan_parser", parameters=[knowledge_base]),
        Node(package="ros2plan_planning_system", executable="pddl_simple_plan_dispatcher", parameters=[knowledge_base]),
    ]
    origin = [float(LaunchConfiguration(f"world_origin_{axis}").perform(context)) for axis in "xy"]
    return [
        *ros2plan,
        Node(package="explanation_planning", executable="explanation_node", output="screen",
             parameters=[{"extroversion": value("extroversion", float), "ontology": value("ontology", str),
                          "map_info": value("map_info", str), "robot_frame": value("robot_frame", str),
                          "world_origin": origin, "use_sim_time": use_sim_time}]),
        Node(package="rviz2", executable="rviz2", condition=IfCondition(LaunchConfiguration("rviz")),
             arguments=["-d", os.path.join(share, "rviz", "explanations.rviz")],
             parameters=[{"use_sim_time": use_sim_time}]),
    ]


def generate_launch_description() -> LaunchDescription:
    office = os.path.join(get_package_share_directory("explanation_planning"), "data", "office")
    return LaunchDescription([
        DeclareLaunchArgument("extroversion", default_value="1.0", description="0 (introverted) to 1 (extroverted)"),
        DeclareLaunchArgument("ontology", default_value=os.path.join(office, "ontology.csv")),
        DeclareLaunchArgument("map_info", default_value=os.path.join(office, "map_info.csv")),
        DeclareLaunchArgument("world_origin_x", default_value="9.0",
                              description="origin of the coordinates of the ontology, in the map"),
        DeclareLaunchArgument("world_origin_y", default_value="-9.0"),
        DeclareLaunchArgument("robot_frame", default_value="base_footprint"),
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        DeclareLaunchArgument("rviz", default_value="true", description="show the explanations in RViz"),
        OpaqueFunction(function=start),
    ])
