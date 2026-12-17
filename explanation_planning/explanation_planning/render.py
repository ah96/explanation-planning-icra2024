"""The figure of the study answers."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402 - the backend is chosen before the import
import numpy as np  # noqa: E402

from .studies import SCALE, Comparison, answer_shares  # noqa: E402

#: colours of the answer scale, from disagreement to agreement
_SCALE_COLOURS = ("#b2182b", "#ef8a62", "#cfcfcf", "#67a9cf", "#2166ac")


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
