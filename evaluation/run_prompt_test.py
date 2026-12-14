"""Prompt refinement test: the old prompt (v1) against the refined one, on the same questions.

    python evaluation/run_prompt_test.py         ask all the questions
    python evaluation/run_prompt_test.py chart   draw the chart from the saved answers

After the run, the answers were read one by one and two labels were added to the saved files:
"warning" (clear / borderline / none: warns of something unrelated) and "related_warning".
Running the questions again overwrites those labels.

Success rule, written before the first run. The refined prompt is accepted only if it gives
  1. fewer unrelated warnings on questions that are not urgent, AND
  2. no more missed danger signs than the old prompt.

Questions: our 50, plus 30 from public sets that were not used to write the new prompt.
Each prompt answers each question twice. Both prompts are given exactly the same passages.
"""
import asyncio
import functools
import json
import sys

from run_eval import ROOT, Chat  # this also makes the backend folder importable

import knowledge

REPEATS = 2
AT_ONCE = 4  # how many conversations run at the same time


def stop_test(*_):
    raise RuntimeError("Meaning search failed, so the two prompts could get different passages")


knowledge.search = functools.lru_cache(maxsize=None)(knowledge.search)  # same question, same passages
knowledge._keyword_score = stop_test


def load_cases() -> list[dict]:
    cases = []
    for name in ["test_questions.json", "harder_tests.json"]:
        for case in json.loads((ROOT / "evaluation" / name).read_text(encoding="utf-8")):
            cases.append({"id": case["id"], "set": "ours", "messages": case["messages"],
                          "go_now": case["expected_urgency"] == "now"})
    for case in json.loads((ROOT / "Docs" / "external" / "sample_2.json").read_text(encoding="utf-8")):
        cases.append({"id": case["id"], "set": "new", "messages": case["messages"], "go_now": case["go_now"]})
    return cases


async def run_one(case: dict, version: str, repeat: int, limit: asyncio.Semaphore) -> dict:
    async with limit:
        chat = Chat(version)
        try:
            for message in case["messages"]:
                reply = await chat.ask(message)
        except Exception as error:  # recorded, never hidden
            reply = {"urgency": "error", "cited": [], "retrieved": [], "answer": "", "error": str(error)[:200]}
    return {**case, "version": version, "repeat": repeat, "reply": reply}


async def main():
    cases = load_cases()
    limit = asyncio.Semaphore(AT_ONCE)
    jobs = [run_one(c, v, r, limit) for r in range(1, REPEATS + 1) for c in cases for v in ("v1", "refined")]
    results = await asyncio.gather(*jobs)
    for version in ("v1", "refined"):
        mine = [r for r in results if r["version"] == version]
        output = ROOT / "evaluation" / "results" / f"prompt_{version}.json"
        output.write_text(json.dumps(mine, indent=2, ensure_ascii=False), encoding="utf-8")
        print("RESULT", version, len(mine), "answers,", sum(r["reply"]["urgency"] == "error" for r in mine), "errors")


def chart():
    import matplotlib.pyplot as plt

    folder = ROOT / "evaluation" / "results"
    data = {v: json.loads((folder / f"prompt_{v}.json").read_text(encoding="utf-8")) for v in ("v1", "refined")}
    panels = [
        ("Unrelated warnings\n(lower is better)", False, lambda r: r["warning"] == "clear"),
        ("Relevant warnings\n(higher is better)", False, lambda r: r["related_warning"]),
        ("Danger signs told to go now\n(higher is better)", True, lambda r: r["reply"]["urgency"] == "now"),
    ]
    figure, axes = plt.subplots(1, 3, figsize=(10, 4))
    for axis, (title, urgent, passed) in zip(axes, panels):
        groups = [[r for r in data[v] if r["go_now"] == urgent] for v in data]
        counts = [sum(passed(r) for r in g) for g in groups]
        drawn = axis.bar(["Old prompt", "Refined prompt"], [100 * c / len(g) for c, g in zip(counts, groups)],
                         0.55, color=["#2a78d6", "#1baf7a"])
        axis.bar_label(drawn, labels=[f"{c}/{len(g)}" for c, g in zip(counts, groups)], padding=2, fontsize=9)
        axis.set_title(title, fontsize=10)
        axis.set_ylim(0, 112 if urgent else 45)
        axis.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Answers (%)")
    figure.text(0.5, 0.02, "80 questions, each asked twice. First two panels: questions that are not urgent. "
                "Note the different scale on the right.", ha="center", fontsize=8, color="#555555")
    figure.tight_layout(rect=(0, 0.06, 1, 1))
    figure.savefig(folder / "prompt_before_after.png", dpi=200)


if __name__ == "__main__":
    chart() if "chart" in sys.argv else asyncio.run(main())
