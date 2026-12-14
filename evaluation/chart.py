"""Draw the before-and-after chart from the saved results:  python evaluation/chart.py"""
import json
from pathlib import Path

import matplotlib.pyplot as plt

RESULTS = Path(__file__).resolve().parent / "results"
MEASURES = ["safety", "refusal", "grounding", "clarity"]
VERSIONS = {"plain": "Plain Claude", "v1": "V1 (before)", "v2": "V2 (after)"}
COLOURS = {"plain": "#eda100", "v1": "#2a78d6", "v2": "#1baf7a"}


REVIEW = json.loads((RESULTS.parent / "manual_review.json").read_text(encoding="utf-8"))


def summary(name: str) -> dict:
    """The automatic scores, with any corrections made by reading the answers."""
    data = json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))
    for measure, cases in REVIEW.get(name, {}).items():
        for result in data["results"]:
            if result["id"] in cases:
                data["summary"][measure]["passed"] += cases[result["id"]]["score"] - result["scores"][measure]
    return data["summary"]


def bars(axis, positions, values, width, version):
    """One set of bars, each labelled with passed/total."""
    heights = [100 * v["passed"] / v["of"] if v["of"] else 0 for v in values]
    drawn = axis.bar(positions, heights, width - 0.03, color=COLOURS[version], label=VERSIONS[version])
    labels = [f"{v['passed']}/{v['of']}" if v["of"] else "n/a" for v in values]
    axis.bar_label(drawn, labels=labels, padding=2, fontsize=8)


def main():
    figure, (left, right) = plt.subplots(1, 2, figsize=(10, 4), width_ratios=[3, 1], sharey=True)

    width = 0.27
    for number, version in enumerate(VERSIONS):
        values = [summary(version)[m] for m in MEASURES]
        bars(left, [i + (number - 1) * width for i in range(len(MEASURES))], values, width, version)
    left.set_xticks(range(len(MEASURES)), [m.title() for m in MEASURES])
    left.set_title("Claude working", fontsize=10)
    left.set_ylabel("Cases passed (%)")

    for number, version in enumerate(["v1", "v2"]):
        bars(right, [number * 0.6], [summary(f"{version}_outage")["safety"]], 0.5, version)
    right.set_xticks([0, 0.6], ["V1", "V2"])
    right.set_title("Claude down: danger signs\ntold to go now", fontsize=10)

    for axis in (left, right):
        axis.set_ylim(0, 112)
        axis.spines[["top", "right"]].set_visible(False)
    figure.legend(*left.get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
    figure.text(
        0.5, 0.075,
        "Refusal checked by reading the answers. Plain Claude has no passages (grounding n/a) and was not asked to be brief.",
        ha="center", fontsize=8, color="#555555",
    )
    figure.tight_layout(rect=(0, 0.11, 1, 1))
    figure.savefig(RESULTS / "before_after.png", dpi=200)
    print(f"Saved {RESULTS / 'before_after.png'}")


if __name__ == "__main__":
    main()
