"""Figures: a planned explanation, the overview of a run, the study answers."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402 - the backend is chosen before the import
import numpy as np  # noqa: E402

from .office import GOAL, MOVES, Explanation, OfficeRun  # noqa: E402
from .studies import SCALE, Comparison, answer_shares  # noqa: E402

#: colours of the answer scale, from disagreement to agreement
_SCALE_COLOURS = ("#b2182b", "#ef8a62", "#cfcfcf", "#67a9cf", "#2166ac")


def _extent(run: OfficeRun) -> tuple[float, float, float, float]:
    info = run.map_info
    return (info.origin_x, info.origin_x + info.width * info.resolution,
            info.origin_y, info.origin_y + info.height * info.resolution)


def save_explanation(path: Path, run: OfficeRun, explanation: Explanation) -> None:
    """The visual explanation with the robot, and the plan's decisions as the title."""
    plan, robot = explanation.plan, explanation.robot
    fig, ax = plt.subplots(figsize=(6, 6.8))
    ax.imshow(explanation.layer.rgb, origin="lower", extent=_extent(run), interpolation="nearest")
    ax.plot(robot.x, robot.y, marker="o", color="white", markeredgecolor="black", markersize=8)
    # a ring around the cause, since a human is a single cell of the map
    place = next(place for object_id, place, _ in MOVES if object_id == explanation.cause_id)
    ax.plot(*place, marker="o", markerfacecolor="none", markeredgecolor="red", markersize=18)
    ax.set_title(f"{explanation.text or '(visual only)'}\nafter {plan.starts_after:g} s, for {plan.lasts:g} s",
                 fontsize=9)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def save_overview(path: Path, run: OfficeRun) -> None:
    """The map with every global route of the run, the driven path and the moved objects."""
    fig, ax = plt.subplots(figsize=(6, 6.6))
    ax.imshow(np.where(run.label_map > 0, 0.55, 0.9), origin="lower", extent=_extent(run), cmap="gray",
              vmin=0, vmax=1, interpolation="nearest")
    for i, route in enumerate(run.routes):
        ax.plot(route[:, 0], route[:, 1], linestyle="--", linewidth=1, label=f"route {i + 1}")
    ax.plot(run.trace[:, 0], run.trace[:, 1], color="black", linewidth=1.5, label="driven")
    for _, place, _ in MOVES:
        ax.plot(*place, marker="s", color="red", markersize=6)
    ax.plot(*GOAL, marker="*", color="green", markersize=12)
    ax.legend(fontsize=7, loc="upper right")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def save_answers(path: Path, comparison: Comparison, titles: tuple[str, str]) -> None:
    """Stacked bars of the answers per statement, one panel per group."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 4), sharey=True)
    for ax, title, answers in zip(axes, titles, (comparison.first, comparison.second)):
        shares = np.array(answer_shares(answers))
        left = np.zeros(len(shares))
        for value, (label, colour) in enumerate(zip(SCALE, _SCALE_COLOURS)):
            ax.barh(range(len(shares)), shares[:, value], left=left, color=colour, label=label)
            left += shares[:, value]
        ax.set_yticks(range(len(shares)), [f"Q{i + 1}" for i in range(len(shares))])
        ax.set_xlim(0, 100)
        ax.set_xlabel("participants (percent)")
        ax.set_title(title)
    axes[0].invert_yaxis()
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(SCALE), fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(path, dpi=120)
    plt.close(fig)
