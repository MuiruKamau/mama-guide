"""The web door to the agent:  uvicorn api:app --app-dir backend --port 8000

The website sends her message here, and gets back the urgency, the answer and its sources.
With DATABASE_URL set, chats are saved (see store.py). Recordings are never saved, and nothing she says is logged.
"""
import asyncio
import base64
import os
import secrets
import uuid
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import knowledge
import safety
import store
import translate
from agent import Chat

MAX_CHATS = 200  # the oldest chat is dropped after this, so memory cannot fill up
MAX_AUDIO = 3_000_000  # bytes, well over one minute of speech
AUDIO_TYPES = {"audio/webm", "audio/mp4", "audio/ogg", "audio/wav"}



@asynccontextmanager
async def lifespan(_app):
    try:
        print("Chats are saved" if await store.start() else "Chats are not saved: no DATABASE_URL")
    except Exception as error:  # the agent must still answer without a database
        print(f"Database not available, chats are not saved: {type(error).__name__}")
    yield


app = FastAPI(title="Mama Guide", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Owner"],
)

ACCESS_CODE = os.getenv("ACCESS_CODE", "")  # set on the hosted app only


@app.middleware("http")
async def access_code(request: Request, call_next):
    """The hosted backend has its own web address, so it checks the code as well."""
    if ACCESS_CODE and request.url.path != "/health":
        try:
            sent = base64.b64decode(request.headers.get("authorization", "").removeprefix("Basic ")).decode()
        except ValueError:
            sent = ""
        if not secrets.compare_digest(sent.partition(":")[2].encode(), ACCESS_CODE.encode()):
            return JSONResponse({"detail": "Access code needed"}, status_code=401)
    return await call_next(request)


PASSAGES = {p["id"]: p for p in knowledge.load_passages()}
chats: dict[str, Chat] = {}
locks: dict[str, asyncio.Lock] = {}  # one message at a time in each chat
answers: dict[str, dict[str, str]] = {}  # for each chat, the answers that can be read aloud


class Question(BaseModel):
    chat_id: str = Field(pattern=r"^[0-9a-f-]{36}$")  # a random id made by her browser
    message: str = Field(min_length=1, max_length=1000)
    spoken: bool = False


# A random id made by her browser. Saved chats can only be read with it.
Owner = Header("", alias="X-Owner", pattern=r"^([0-9a-f-]{36})?$")
saving: set[asyncio.Task] = set()  # keeps each save running until it finishes


async def database(action):
    """Run a database step. If it fails, carry on without it."""
    try:
        return await asyncio.wait_for(action, 8)
    except Exception as error:
        print(f"Database failed: {type(error).__name__}")
        return None


async def get_chat(chat_id: str, owner: str) -> Chat:
    if chat_id not in chats:
        if len(chats) >= MAX_CHATS:
            forget(next(iter(chats)))
        chat = Chat("v3")
        if store.engine and owner:  # a chat from before a restart
            found = await database(store.load(owner, chat_id))
            if found:
                await chat.restore(found[0]["turns"])
        chats.setdefault(chat_id, chat)
        locks.setdefault(chat_id, asyncio.Lock())
        answers.setdefault(chat_id, {})
    return chats[chat_id]


def forget(chat_id: str) -> None:
    chats.pop(chat_id, None)
    locks.pop(chat_id, None)
    answers.pop(chat_id, None)


def remember(chat_id: str, answer: str) -> str:
    """Give the answer an id, so that only our own answers can be read aloud."""
    reply_id = uuid.uuid4().hex
    if chat_id in answers:  # she may have deleted the chat while waiting
        answers[chat_id][reply_id] = answer
    return reply_id


def source(passage_id: str) -> dict:
    """What she sees under "Where this comes from"."""
    passage = PASSAGES[passage_id]
    first = passage["sources"][0]
    return {"text": passage["plain_text"], "document": first["doc"], "page": first["page"]}


@app.get("/health")
def health():
    return {"ok": True, "saving": store.engine is not None}


@app.get("/chats")
async def saved_chats(owner: str = Owner):
    found = (await database(store.load(owner))) if store.engine and owner else None
    for chat in found or []:  # so that old answers can still be read aloud
        for turn in chat["turns"]:
            answers.setdefault(chat["id"], {})[turn["reply"]["reply_id"]] = turn["reply"]["answer"]
    return {"chats": found or []}


@app.delete("/chats")
async def delete_all(owner: str = Owner):
    if store.engine and owner:
        await database(store.delete(owner))
    return {"ok": True}


@app.post("/chat")
async def ask(question: Question, owner: str = Owner):
    try:
        chat = await get_chat(question.chat_id, owner)
        async with locks[question.chat_id]:
            reply = await chat.ask(question.message)
        if not reply["answer"]:
            raise ValueError("empty answer")
    except Exception as error:
        print(f"Chat failed: {type(error).__name__}")  # the kind of error only, never her words
        return {"urgency": "unknown", "answer": safety.REPLIES["system_error"], "sources": []}
    result = {
        "reply_id": remember(question.chat_id, reply["answer"]),
        "urgency": reply["urgency"],
        "answer": reply["answer"],
        "sources": [source(i) for i in dict.fromkeys(reply["cited"]) if i in PASSAGES],
    }
    if store.engine and owner:  # saved in the background: she does not wait for it
        turn = {"question": question.message, "spoken": question.spoken, "reply": result}
        task = asyncio.create_task(database(store.add_turn(owner, question.chat_id, turn)))
        saving.add(task)
        task.add_done_callback(saving.discard)
        if os.getenv("VERCEL"):  # a hosted function may pause once it has replied
            await task
    return result


@app.post("/listen")
async def listen(request: Request):
    """Turn her recording into text, and say at once if the words show a danger sign."""
    audio_type = request.headers.get("content-type", "").split(";")[0].strip()
    if audio_type not in AUDIO_TYPES:
        raise HTTPException(415, "Unsupported audio type")
    audio = bytearray()
    async for part in request.stream():
        audio += part
        if len(audio) > MAX_AUDIO:
            raise HTTPException(413, "Recording too long")
    if len(audio) < 200:  # she stopped at once: a file with no sound in it
        return {"text": "", "urgent": False}
    try:
        import voice  # only when needed, so typing still works without a Gemini key

        text = await asyncio.to_thread(voice.transcribe, bytes(audio), audio_type)
    except Exception as error:
        print(f"Listen failed: {type(error).__name__} {getattr(error, 'code', '')}")  # 429 means a usage limit
        raise HTTPException(503, "Voice is not available")
    text = text[:1000]
    return {"text": text, "urgent": bool(safety.danger_signs([text]))}


class Speech(BaseModel):
    chat_id: str
    reply_id: str


@app.post("/speak")
async def speak(speech: Speech, owner: str = Owner):
    """Read one of our own answers aloud."""
    answer = answers.get(speech.chat_id, {}).get(speech.reply_id)
    if answer is None and store.engine and owner:  # asked of a different server than the one that answered
        for chat in await database(store.load(owner, speech.chat_id)) or []:
            answer = next((t["reply"]["answer"] for t in chat["turns"] if t["reply"]["reply_id"] == speech.reply_id), None)
    if answer is None:
        raise HTTPException(404, "Unknown answer")
    try:
        import voice

        sound = await asyncio.to_thread(voice.speak, answer)
    except Exception as error:
        print(f"Speak failed: {type(error).__name__}")
        raise HTTPException(503, "Voice is not available")
    return Response(sound, media_type="audio/wav")


class Translation(BaseModel):
    chat_id: str = ""
    texts: list[str] = Field(min_length=1, max_length=10)
    to: Literal["en", "sw"]


@app.post("/translate")
async def translate_texts(request: Translation):
    """Show an old chat in the other language. The chat with the agent itself does not change."""
    if sum(len(text) for text in request.texts) > 15_000:
        raise HTTPException(413, "Too much text")
    try:
        texts = await asyncio.to_thread(translate.translate, request.texts, request.to)
    except Exception as error:
        print(f"Translate failed: {type(error).__name__}")
        raise HTTPException(503, "Translation is not available")
    # Our own answers can be read aloud in the new language too.
    known = answers.get(request.chat_id, {})
    for reply_id, answer in list(known.items()):
        if answer in request.texts:
            known[f"{reply_id}-{request.to}"] = texts[request.texts.index(answer)]
    return {"texts": texts}


@app.delete("/chat/{chat_id}")
async def delete(chat_id: str, owner: str = Owner):
    forget(chat_id)
    if store.engine and owner:
        await database(store.delete(owner, chat_id))
    return {"ok": True}
