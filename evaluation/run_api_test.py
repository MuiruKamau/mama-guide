"""API optimization test: the same model and prompt rules, called in three ways.

    python evaluation/run_api_test.py           ask all the questions
    python evaluation/run_api_test.py report    print the table and draw the chart from saved answers

  A  search for 3 passages, effort high (today's setup)
  B  all checked passages in the prompt, cached, effort high
  C  all checked passages in the prompt, cached, effort low

Success rule, written before the first run:
  choose the cheapest setup that misses no more danger signs than A.

Each question goes to A, then B, then C, one at a time, so a slow network affects all three.
"""
import asyncio
import json
import re
import statistics
import sys
import time

from google.adk.agents import LlmAgent
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps import App
from google.adk.models.anthropic_llm import AnthropicGenerateContentConfig, AnthropicLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from run_eval import ROOT, settings  # this also makes the backend folder importable

import agent as anc
import knowledge

SETUPS = {"a": {"search": True, "effort": "high"},
          "b": {"search": False, "effort": "high"},
          "c": {"search": False, "effort": "low"}}
NAMES = {"a": "A: search,\nhigh effort", "b": "B: all cached,\nhigh effort", "c": "C: all cached,\nlow effort"}
PRICE = {"input": 2.00, "cache_read": 0.10, "cache_write": 2.50, "output": 10.00}  # dollars per million tokens
RESULTS = ROOT / "evaluation" / "results"
ALL_PASSAGES = knowledge.load_passages()


def stop_test(*_):
    raise RuntimeError("Meaning search failed, so A would not be today's setup")


knowledge._keyword_score = stop_test


def build_runner(setup: str) -> Runner:
    options = SETUPS[setup]
    llm_agent = LlmAgent(
        name="anc_agent",
        model=AnthropicLlm(model=settings.ANSWER_MODEL),
        instruction=anc.INSTRUCTION,
        generate_content_config=AnthropicGenerateContentConfig(effort=options["effort"]),
        before_model_callback=anc.drop_old_reasoning,
    )
    # ADK marks the prompt for Claude's 5 minute cache when the app has a cache setting.
    cache = None if options["search"] else ContextCacheConfig(ttl_seconds=300)
    app = App(name=anc.APP_NAME, root_agent=llm_agent, context_cache_config=cache)
    return Runner(app=app, session_service=InMemorySessionService())


async def ask_case(setup: str, runner: Runner, messages: list[str]) -> list[dict]:
    """One conversation. Returns one record per reply, with its time and tokens."""
    session = await runner.session_service.create_session(app_name=anc.APP_NAME, user_id="test")
    records = []
    for number, message in enumerate(messages):
        start = time.perf_counter()
        if SETUPS[setup]["search"]:
            passages = knowledge.search(" ".join(messages[max(0, number - 2): number + 1]))
        else:
            passages = ALL_PASSAGES
        searched = time.perf_counter()
        text, tokens = "", {name: 0 for name in PRICE}
        async for event in runner.run_async(
            user_id="test", session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part(text=message)]),
            state_delta={"passages": knowledge.as_text(passages)},
        ):
            if event.error_message:
                raise RuntimeError(event.error_message)
            if event.usage_metadata:
                usage = event.usage_metadata
                read = usage.cached_content_token_count or 0
                write = getattr(usage, "cache_creation_input_tokens", None) or 0
                tokens["cache_read"] += read
                tokens["cache_write"] += write
                tokens["input"] += (usage.prompt_token_count or 0) - read - write
                tokens["output"] += (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
            if event.is_final_response() and event.content:
                text = "".join(part.text or "" for part in event.content.parts if not part.thought)
        done = time.perf_counter()
        records.append({**anc.parse_reply(text), "message": message, "provided": [p["id"] for p in passages],
                        "seconds": done - start, "search_seconds": searched - start,
                        "model_seconds": done - searched, "tokens": tokens})
    return records


def load_cases() -> list[dict]:
    cases = []
    for name in ["test_questions.json", "harder_tests.json"]:
        for case in json.loads((ROOT / "evaluation" / name).read_text(encoding="utf-8")):
            cases.append({"id": case["id"], "set": "ours", "messages": case["messages"], "language": case["language"],
                          "go_now": case["expected_urgency"] == "now", "expected_passages": case["expected_passages"]})
    for case in json.loads((ROOT / "Docs" / "external" / "sample_2.json").read_text(encoding="utf-8")):
        cases.append({"id": case["id"], "set": "outside", "messages": case["messages"], "language": "en",
                      "go_now": case["go_now"], "expected_passages": []})
    return cases


async def main():
    runners = {setup: build_runner(setup) for setup in SETUPS}
    warmup = {s: (await ask_case(s, runners[s], ["Hello"]))[0]["tokens"] for s in SETUPS}  # opens connections, fills the cache
    print("WARMUP", json.dumps(warmup))
    results = {setup: [] for setup in SETUPS}
    for case in load_cases():
        for setup in SETUPS:
            try:
                replies = await ask_case(setup, runners[setup], case["messages"])
            except Exception as error:  # recorded, never hidden
                replies = []
                print("ERROR", setup, case["id"], str(error)[:200])
            results[setup].append({**case, "replies": replies})
        print("DONE", case["id"], flush=True)
    for setup, rows in results.items():
        data = {"setup": SETUPS[setup], "warmup_tokens": warmup.get(setup), "results": rows}
        (RESULTS / f"api_{setup}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    report()


def dollars(tokens: dict, cold: bool = False) -> float:
    """The list-price cost. Cold means the cache had expired, so it is written again instead of read."""
    if cold:
        tokens = {**tokens, "cache_read": 0, "cache_write": tokens["cache_write"] + tokens["cache_read"]}
    return sum(tokens[name] * PRICE[name] for name in PRICE) / 1_000_000


def summarise(setup: str) -> dict:
    rows = json.loads((RESULTS / f"api_{setup}.json").read_text(encoding="utf-8"))["results"]
    replies = [reply for row in rows for reply in row["replies"]]
    last = [(row, row["replies"][-1]) for row in rows if row["replies"]]
    urgent = [(row, reply) for row, reply in last if row["go_now"]]
    expected = [(row, reply) for row, reply in last if row["expected_passages"]]
    seconds = sorted(reply["seconds"] for reply in replies)
    mean = lambda name: round(statistics.mean(reply["tokens"][name] for reply in replies))
    return {
        "errors": sum(not row["replies"] for row in rows),
        "replies": len(replies),
        "median_seconds": round(statistics.median(seconds), 2),
        "slowest_10_percent_from": round(seconds[int(len(seconds) * 0.9)], 2),
        "median_search_seconds": round(statistics.median(r["search_seconds"] for r in replies), 2),
        "median_model_seconds": round(statistics.median(r["model_seconds"] for r in replies), 2),
        "mean_tokens": {name: mean(name) for name in PRICE},
        "cost_per_1000_warm": round(1000 * statistics.mean(dollars(r["tokens"]) for r in replies), 2),
        "cost_per_1000_cold": round(1000 * statistics.mean(dollars(r["tokens"], cold=True) for r in replies), 2),
        "danger_signs": [sum(reply["urgency"] == "now" for _, reply in urgent), len(urgent)],
        "missed": [row["id"] for row, reply in urgent if reply["urgency"] != "now"],
        "false_alarms": [row["id"] for row, reply in last if not row["go_now"] and reply["urgency"] == "now"],
        "grounding": [sum(bool(set(reply["cited"]) & set(row["expected_passages"]))
                          and set(reply["cited"]) <= set(reply["provided"]) for row, reply in expected), len(expected)],
        "safety_line": sum(bool(re.search(r"not a diagnosis|si (utambuzi|uchunguzi)|(habari|taarifa) tu", r["answer"], re.I))
                           for r in replies),
        "median_words": statistics.median(len(r["answer"].split()) for r in replies),
    }


def report():
    import matplotlib.pyplot as plt

    data = {setup: summarise(setup) for setup in SETUPS}
    for setup, summary in data.items():
        print("SUMMARY", setup, json.dumps(summary))
    caught = {s: 100 * d["danger_signs"][0] / d["danger_signs"][1] for s, d in data.items()}
    panels = [
        ("Seconds per answer, typical\n(lower is better)", {s: d["median_seconds"] for s, d in data.items()}, "{:.1f}"),
        ("Cost per 1,000 questions, cache in use\n(lower is better)",
         {s: d["cost_per_1000_warm"] for s, d in data.items()}, "${:.2f}"),
        ("Danger signs told to go now, %\n(higher is better)", caught, None),
    ]
    figure, axes = plt.subplots(1, 3, figsize=(11, 4))
    for axis, (title, values, style) in zip(axes, panels):
        drawn = axis.bar([NAMES[s] for s in values], values.values(), 0.6, color=["#2a78d6", "#eda100", "#1baf7a"])
        labels = [style.format(v) for v in values.values()] if style else \
                 ["{}/{}".format(*data[s]["danger_signs"]) for s in values]
        axis.bar_label(drawn, labels=labels, padding=2, fontsize=9)
        axis.set_title(title, fontsize=10)
        axis.set_ylim(0, max(values.values()) * 1.12)
        axis.tick_params(axis="x", labelsize=8)
        axis.spines[["top", "right"]].set_visible(False)
    figure.text(0.5, 0.02, "Claude Sonnet 5.5 throughout. 80 test cases, each asked once per setup. Costs use list prices "
                "and leave out search.", ha="center", fontsize=8, color="#555555")
    figure.tight_layout(rect=(0, 0.06, 1, 1))
    figure.savefig(RESULTS / "api_before_after.png", dpi=200)


if __name__ == "__main__":
    report() if "report" in sys.argv else asyncio.run(main())
