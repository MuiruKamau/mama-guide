"""The memo's chart, drawn from the saved speed test:  python memo/chart.py"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evaluation"))
from run_api_test import summarise  # noqa: E402

data = [summarise(setup) for setup in "abc"]
names = ["Before", "Step 1", "After"]
colours = ["#2b66c4", "#7aa7e6", "#c43a74"]  # the app's blue and pink
panels = [
    ("Seconds per answer (typical)", [d["median_seconds"] for d in data], ["{:.1f} s".format(d["median_seconds"]) for d in data]),
    ("Cost per 1,000 answers (US$)", [d["cost_per_1000_warm"] for d in data], ["${:.2f}".format(d["cost_per_1000_warm"]) for d in data]),
    ("Danger signs told \"go now\" (%)", [100 * d["danger_signs"][0] / d["danger_signs"][1] for d in data],
     ["{}/{}".format(*d["danger_signs"]) for d in data]),
]
plt.rcParams.update({"font.size": 9, "text.color": "#1f2b47", "axes.labelcolor": "#1f2b47"})
figure, axes = plt.subplots(1, 3, figsize=(7.2, 2.1))
for axis, (title, values, labels) in zip(axes, panels):
    bars = axis.bar(names, values, 0.62, color=colours)
    axis.bar_label(bars, labels=labels, padding=2, fontsize=8.5)
    axis.set_title(title, fontsize=9)
    axis.set_ylim(0, max(values) * 1.18)
    axis.set_yticks([])
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.tick_params(axis="x", length=0)
figure.tight_layout(w_pad=2)
figure.savefig(HERE / "before_after.pdf")
