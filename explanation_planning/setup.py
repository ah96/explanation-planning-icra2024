from glob import glob

from setuptools import find_packages, setup

package_name = "explanation_planning"

setup(
    name=package_name,
    version="1.0.0",
    packages=find_packages(exclude=["test"]),
    package_data={package_name: ["*.pddl"]},
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/data/office", glob("data/office/*.csv")),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
        ("share/" + package_name + "/rviz", glob("rviz/*.rviz")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Amar Halilovic",
    maintainer_email="amar.halilovic@uni-ulm.de",
    description="Planned explanations of a robot's navigation.",
    license="MIT",
    extras_require={"test": ["pytest"]},
    entry_points={"console_scripts": [
        "evaluate_studies = explanation_planning.evaluate_studies:main",
        "explanation_node = explanation_planning.node:main",
        "plan_explanation = explanation_planning.plan_explanation:main",
    ]},
)
