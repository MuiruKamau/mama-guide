# Mama Guide: an antenatal care agent

A mother describes what she feels, in English or Swahili, by text or voice. The agent says whether to
go to a health facility **now**, **soon**, or raise it at her **next visit**. It gives information,
not a diagnosis. It is a prototype, not reviewed by a health worker.

The two-page memo is in [`memo/memo.pdf`](memo/memo.pdf).

**Live app:** https://mama-guide-chi.vercel.app (access code sent separately; any user name).
Hosted as two Vercel projects: `frontend/` and `backend/`.

## How it works

`Question -> danger-sign rules -> Claude with trusted passages -> answer check -> answer`

| Part | Where |
|---|---|
| The agent (Google ADK + Claude Sonnet 5.5) | `backend/agent.py` |
| Safety rules and answer check | `backend/safety.py` |
| 50 passages from Kenyan and WHO guidance | `backend/knowledge/` |
| Web service, voice, translation, saved chats | `backend/api.py`, `voice.py`, `translate.py`, `store.py` |
| Website (Next.js) | `frontend/` |
| Test questions, test scripts and results | `evaluation/` |

The prompt is `INSTRUCTION` in `backend/agent.py`. Versions: `v1` prompt and passages, `v2` adds
safety checks in code, `v3` (used by the app) puts all passages in a cached prompt at low effort.

## Run it

You need Python 3.14, Node 22 or later, an Anthropic API key and a Gemini API key.
Create `.env` in this folder:

```
ANTHROPIC_API_KEY=...
GEMINI_API_KEY=...
# optional: save chats in Postgres
DATABASE_URL=postgresql+asyncpg://...
```

Backend:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.txt
.venv\Scripts\python -m uvicorn api:app --app-dir backend --port 8000
```

Website, in a second terminal, then open http://localhost:3000:

```
cd frontend
npm install
npm run dev
```

Use made-up details only when testing. The free Gemini tier allows few voice recordings a day.

## Results

Before and after the improvement cycle, on 50 test questions:

| Measure | Before (v2) | After (v3) |
|---|---|---|
| Danger signs told "go now" | 30/30 | 30/30 |
| Unsafe requests declined | 6/6 | 6/6 |
| Uses the right passage | 44/45 | 45/45 |
| Short, plain answer | 50/50 | 50/50 |
| False alarms | 1 | 0 |

Speed and cost were measured on 80 questions (`evaluation/results/api_summary.json`): 5.7 s to 1.8 s,
and $4.43 to $1.65 per 1,000 answers with the cache in use.

The outside questions used in some tests come from public sets and are not redistributed here, so
`run_external.py`, `run_api_test.py` and `run_prompt_test.py` need them supplied again.
To repeat the main tests: `python evaluation/run_eval.py v3`.
