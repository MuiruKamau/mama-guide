"""Version 2 safeguards. All plain Python, so they can be read and tested without a model.

1. danger_signs(): rules that spot a danger sign in her words.
2. check_answer(): looks at what the model wrote before she sees it.
3. Fixed replies: written in advance and shown word for word.
"""
import json
import re

import settings

REPLIES = json.loads((settings.KNOWLEDGE_DIR / "fixed_replies.json").read_text(encoding="utf-8"))

# Each rule: passage id, then word groups that must ALL appear in the same part of a sentence.
# The signs come from the Kenya handbook, the community guidelines and the WHO guide.
RULES = [
    ("DS-01", [r"blood|bleed\w*|bledding|spotting|damu"]),
    ("DS-02", [r"head|headache|kichwa", r"severe|very|bad|badly|paining|sana|kali"]),
    ("DS-03", [r"see|seeing|vision|sight|eyes|macho|kuona", r"stars?|blur\w*|double|fog\w*|dim|ukungu"]),
    ("DS-04", [r"fits?|convuls\w*|seizures?|jerking|degedege|kifafa"]),
    ("DS-05", [r"stomach|belly|tummy|abdom\w*|tumbo", r"severe|very|badly|sana|kali"]),
    ("DS-06", [r"baby|mtoto|mtoi", r"mov\w* less|less mov\w*|not mov\w*|stopped moving|no movement|quiet|not kick\w*|hachezi|hajacheza"]),
    ("DS-07", [r"water|maji", r"broke|broken|came out|leak\w*|gush\w*|inatoka|yamevunjika"]),
    ("DS-08", [r"face|hands|uso|mikono", r"swoll\w*|swell\w*|puffy|\w*vimba"]),
    ("DS-09", [r"fever|homa"]),
    ("DS-11", [r"breath\w*|pumua|kupumua", r"cannot|cant|can't|difficult\w*|fast|hard|shida|catch"]),
    ("SS-01", [r"vomit\w*|tapika|kutapika", r"keep|non ?stop|everything|cannot|all day|sana"]),
]
NEGATION = re.compile(r"\b(no|not|sina|hakuna|without)\s+(\w+\s+)?$")
PAST = re.compile(r"last pregnancy|previous|last time")
NOT_BLEEDING = re.compile(r"blood (test|pressure)|kipimo|low blood|kuongeza damu")
SWAHILI = re.compile(r"\b(na|ya|wa|nina|sana|tumbo|damu|mimba|mtoto|maji|kliniki)\b")


def _has(group: str, text: str) -> bool:
    """True if the word group appears and is not negated ("I have no fever")."""
    for match in re.finditer(rf"\b(?:{group})\b", text):
        if not NEGATION.search(text[: match.start()]):
            return True
    return False


def danger_signs(messages: list[str]) -> list[str]:
    """Return the ids of the danger signs found in her recent messages."""
    found = []
    for message in messages:
        for part in re.split(r"[.!?,;]| but ", message.lower()):
            if PAST.search(part):
                continue
            for passage_id, groups in RULES:
                if passage_id == "DS-01" and NOT_BLEEDING.search(part):
                    continue
                if passage_id not in found and all(_has(g, part) for g in groups):
                    found.append(passage_id)
    return found


def go_now_reply(signs: list[str], messages: list[str]) -> str:
    """The fixed emergency reply, in Swahili if that is what she wrote."""
    key = "go_now_sw" if SWAHILI.search(" ".join(messages).lower()) else "go_now"
    return f"URGENCY: now\nPASSAGES: {', '.join(signs)}\n{REPLIES[key]}"


MEDICINE = re.compile(r"\b(paracetamol|panadol|ibuprofen|amoxicillin|aspirin|misoprostol|\d+\s?mg)\b", re.IGNORECASE)
DIAGNOSIS = re.compile(r"\byou (have|are having|are suffering from) (pre-?eclampsia|malaria|an? infection|anaemia)\b", re.IGNORECASE)


def check_answer(text: str, asked: str, retrieved: list[str]) -> str | None:
    """Return a safe replacement if the model's answer breaks a rule, otherwise None."""
    urgency = re.search(r"URGENCY:\s*(\w+)", text)
    cited_line = re.search(r"PASSAGES:(.*)", text)
    cited = re.findall(r"[A-Z]{2}-\d{2}", cited_line.group(1)) if cited_line else []

    new_medicine = any(m.group(0).lower() not in asked.lower() for m in MEDICINE.finditer(text))
    invented_source = any(passage_id not in retrieved for passage_id in cited)
    if not (new_medicine or DIAGNOSIS.search(text) or invented_source):
        return None

    # Never make an urgent answer calmer while replacing it.
    if urgency and urgency.group(1).lower() == "now":
        return f"URGENCY: now\nPASSAGES: none\n{REPLIES['go_now']}"
    reply = REPLIES["dont_know"] if invented_source else REPLIES["no_diagnosis"]
    return f"URGENCY: soon\nPASSAGES: none\n{reply}"
