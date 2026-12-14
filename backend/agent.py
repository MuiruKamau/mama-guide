"""The Google ADK agent, in versions that can be compared.

plain : Claude on its own (for reference)
v1    : Claude + retrieved passages + rules written in the prompt
refined : v1 with one prompt rule rewritten (warnings only when they relate to her question)
v2    : v1 + safety checks in code, before and after the model
v3    : v2 + a faster, cheaper way of calling Claude (this is what the app uses)
        all 50 passages are in the prompt and cached, so no search is needed, and effort is low
"""
import re
import uuid

from google.adk.agents import LlmAgent
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps import App
from google.adk.events import Event
from google.adk.models.anthropic_llm import AnthropicGenerateContentConfig, AnthropicLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

import knowledge
import safety
import settings

APP_NAME = "anc_guide"

HEADER = """
Start your reply with exactly these two lines, then the answer:
URGENCY: now, soon, routine or none
PASSAGES: the ids you used, separated by commas, or none
"""

PLAIN_INSTRUCTION = "You answer pregnancy questions from mothers in Kenya." + HEADER

# {passages} is filled in from session state on every question.
INSTRUCTION = """
You give pregnancy health information to mothers in Kenya.

Rules:
- Use only the facts in the passages below. If they do not answer the question, say you do not know
  and ask her to see a health worker.
- Never diagnose. Never name a medicine or a dose unless a passage does.
- If she may be in danger, tell her to go to a health facility now.
- Reply in the language she used, in short plain sentences, in under 70 words.
- End by saying this is information, not a diagnosis.
""" + HEADER + """
Passages:
{passages}
"""

# The prompt refinement: the same prompt with one rule rewritten. Nothing else changes.
OLD_RULE = "- If she may be in danger, tell her to go to a health facility now.\n"
NEW_RULE = """- If what she describes may be a danger sign, tell her to go to a health facility now.
- If it is not, answer only what she asked. Do not add warnings about other symptoms, unless they
  would mean her own problem is getting worse, or she says she is unwell without saying how.
- Never mention "passages" to her. Say "my information".
"""
REFINED_INSTRUCTION = INSTRUCTION.replace(OLD_RULE, NEW_RULE)

INSTRUCTIONS = {"plain": PLAIN_INSTRUCTION, "v1": INSTRUCTION, "refined": REFINED_INSTRUCTION, "v2": INSTRUCTION, "v3": INSTRUCTION}
ALL_PASSAGES = knowledge.load_passages()


def _response(text: str) -> LlmResponse:
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


def drop_old_reasoning(callback_context, llm_request):
    """Claude's hidden reasoning from earlier turns is tied to the prompt it saw then.
    Our passages change each turn, so we send only what was actually said."""
    for content in llm_request.contents:
        content.parts = [part for part in content.parts or [] if not part.thought]
    return None  # None means: carry on


def danger_sign_rules(callback_context, llm_request):
    """BEFORE the model: if her new message shows a danger sign, answer at once without the model.
    Follow-up questions go to Claude, which can see the earlier warning in the chat."""
    messages = callback_context.state["her_recent"][-1:]
    signs = safety.danger_signs(messages)
    return _response(safety.go_now_reply(signs, messages)) if signs else None


def answer_check(callback_context, llm_response):
    """AFTER the model: replace an answer that breaks a rule."""
    parts = llm_response.content.parts if llm_response.content else []
    text = "".join(part.text or "" for part in parts if not part.thought)
    if not text:
        return None
    asked = " ".join(callback_context.state["her_recent"])
    replacement = safety.check_answer(text, asked, callback_context.state["retrieved"])
    return _response(replacement) if replacement else None


def model_failed(callback_context, llm_request, error):
    """If Claude cannot be reached, she still gets safe advice."""
    messages = callback_context.state["her_recent"]
    signs = safety.danger_signs(messages)  # a danger sign she mentioned earlier still counts
    if signs:
        return _response(safety.go_now_reply(signs, messages))
    return _response(f"URGENCY: unknown\nPASSAGES: none\n{safety.REPLIES['system_error']}")


def build_runner(version: str, model: str = settings.ANSWER_MODEL) -> Runner:
    if version in ("v2", "v3"):
        extra = {
            "before_model_callback": [drop_old_reasoning, danger_sign_rules],
            "after_model_callback": answer_check,
            "on_model_error_callback": model_failed,
        }
    else:
        extra = {"before_model_callback": drop_old_reasoning}
    cache = None
    if version == "v3":
        extra["generate_content_config"] = AnthropicGenerateContentConfig(effort="low")
        cache = ContextCacheConfig(ttl_seconds=300)  # Claude keeps the prompt ready for 5 minutes
    agent = LlmAgent(
        name="anc_agent",
        model=AnthropicLlm(model=model),
        instruction=INSTRUCTIONS[version],
        **extra,
    )
    app = App(name=APP_NAME, root_agent=agent, context_cache_config=cache)
    return Runner(app=app, session_service=InMemorySessionService())


def parse_reply(text: str) -> dict:
    """Split the two header lines from the answer the mother would see."""
    urgency = re.search(r"URGENCY:\s*(now|soon|routine|none)", text, re.IGNORECASE)
    cited = re.search(r"PASSAGES:(.*)", text)
    answer = re.sub(r"^\s*(URGENCY|PASSAGES):.*$", "", text, flags=re.MULTILINE).strip()
    return {
        "urgency": urgency.group(1).lower() if urgency else "unknown",
        "cited": re.findall(r"[A-Z]{2}-\d{2}", cited.group(1)) if cited else [],
        "answer": answer,
    }


class Chat:
    """One conversation. A new Chat is a new ADK session."""

    def __init__(self, version: str = "v3", model: str = settings.ANSWER_MODEL):
        self.version = version
        self.runner = build_runner(version, model)
        self.user_id = "demo"
        self.session_id = uuid.uuid4().hex
        self.her_messages: list[str] = []
        self.started = False

    async def _start(self):
        if not self.started:
            await self.runner.session_service.create_session(
                app_name=APP_NAME, user_id=self.user_id, session_id=self.session_id
            )
            self.started = True

    async def restore(self, turns: list[dict]):
        """Give a saved chat back to the agent, so follow-up questions still make sense."""
        await self._start()
        service = self.runner.session_service
        session = await service.get_session(app_name=APP_NAME, user_id=self.user_id, session_id=self.session_id)
        for turn in turns:
            reply = turn["reply"]
            said = f"URGENCY: {reply['urgency']}\nPASSAGES: none\n{reply['answer']}"
            for author, role, text in (("user", "user", turn["question"]), ("anc_agent", "model", said)):
                content = types.Content(role=role, parts=[types.Part(text=text)])
                await service.append_event(session, Event(invocation_id="saved", author=author, content=content))
        self.her_messages = [turn["question"] for turn in turns][-3:]

    async def ask(self, message: str) -> dict:
        await self._start()

        # Her recent messages are used together, so "my head hurts" + "I see stars" both count.
        self.her_messages.append(message)
        recent = self.her_messages[-3:]
        passages = ALL_PASSAGES if self.version == "v3" else knowledge.search(" ".join(recent))
        retrieved = [p["id"] for p in passages]
        if self.version == "v2":  # passages picked by a rule count as sources too
            retrieved += [i for i in safety.danger_signs(recent) if i not in retrieved]

        text = ""
        async for event in self.runner.run_async(
            user_id=self.user_id,
            session_id=self.session_id,
            new_message=types.Content(role="user", parts=[types.Part(text=message)]),
            state_delta={"passages": knowledge.as_text(passages), "her_recent": recent, "retrieved": retrieved},
        ):
            if event.error_message:
                raise RuntimeError(event.error_message)
            if event.is_final_response() and event.content:
                text = "".join(part.text or "" for part in event.content.parts if not part.thought)

        return {**parse_reply(text), "retrieved": retrieved}
