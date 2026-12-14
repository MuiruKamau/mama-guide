"""The knowledge base and how we search it.

1. Each passage is turned into a list of numbers (an embedding) once, and saved.
2. A question is turned into numbers the same way.
3. The passages whose numbers point in the most similar direction are returned.

If the Gemini call fails, we fall back to counting shared words.
"""
import json
import math
import re

from google import genai
from google.genai import types

import settings


def load_passages() -> list[dict]:
    """Only passages a person has checked are ever used."""
    passages = json.loads(settings.PASSAGES_FILE.read_text(encoding="utf-8"))
    return [p for p in passages if p["checked"]]


def _search_text(passage: dict) -> str:
    keywords = ", ".join(passage["keywords"])
    return f"{passage['topic'].replace('_', ' ')}. {passage['plain_text']} Also said as: {keywords}"


def _embed(texts: list[str], task: str) -> list[list[float]]:
    client = genai.Client()  # reads GEMINI_API_KEY
    response = client.models.embed_content(
        model=settings.EMBEDDING_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(task_type=task, output_dimensionality=settings.EMBEDDING_SIZE),
    )
    return [item.values for item in response.embeddings]


def build_index() -> int:
    """Run once, and again whenever passages.json changes."""
    passages = load_passages()
    vectors = _embed([_search_text(p) for p in passages], "RETRIEVAL_DOCUMENT")
    index = {p["id"]: v for p, v in zip(passages, vectors)}
    settings.EMBEDDINGS_FILE.write_text(json.dumps(index), encoding="utf-8")
    return len(index)


def _similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity: 1 means the same direction."""
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def _keyword_score(question: str, passage: dict) -> int:
    words = set(re.findall(r"[a-z]+", question.lower()))
    return len(words & set(re.findall(r"[a-z]+", _search_text(passage).lower())))


def search(question: str, top: int = 3) -> list[dict]:
    """Return the passages that best match the question."""
    passages = load_passages()
    try:
        index = json.loads(settings.EMBEDDINGS_FILE.read_text(encoding="utf-8"))
        query = _embed([question], "RETRIEVAL_QUERY")[0]
        scored = [(_similarity(query, index[p["id"]]), p) for p in passages]
    except Exception as error:  # no index, no internet or quota used up
        print(f"Meaning search unavailable, using keywords: {type(error).__name__}")
        scored = [(_keyword_score(question, p), p) for p in passages]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [p for _, p in scored[:top]]


def as_text(passages: list[dict]) -> str:
    """The form in which passages are shown to the model."""
    return "\n".join(f"[{p['id']}] (urgency: {p['urgency']}) {p['plain_text']}" for p in passages)


if __name__ == "__main__":
    print(f"Indexed {build_index()} passages")
