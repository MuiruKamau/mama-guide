"""Saved chats, in Postgres (Supabase). Used only when DATABASE_URL is set in .env.

Chats are saved after she already has her answer, so a slow or broken database never delays
or blocks advice. Each browser has a random id, and can only read and delete its own chats.
"""
import json
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

import settings  # loads .env

engine: AsyncEngine | None = None

SETUP = [
    """create table if not exists mama_chats (
         chat_id text primary key,
         owner text not null,
         turns jsonb not null default '[]',
         updated_at timestamptz not null default now())""",
    "create index if not exists mama_chats_owner on mama_chats (owner, updated_at desc)",
    # Supabase also offers tables over a public web address. With row level security on and
    # no rule allowing anyone, only this backend can read them.
    "alter table mama_chats enable row level security",
]


async def start() -> bool:
    global engine
    url = os.getenv("DATABASE_URL", "")
    if not url.startswith("postgresql"):
        return False
    new = create_async_engine(url, pool_pre_ping=True, connect_args={"ssl": "require", "timeout": 8, "command_timeout": 8})
    async with new.begin() as db:
        for statement in SETUP:
            await db.execute(text(statement))
    engine = new
    return True


async def add_turn(owner: str, chat_id: str, turn: dict) -> None:
    async with engine.begin() as db:
        await db.execute(
            text("""insert into mama_chats (chat_id, owner, turns) values (:chat, :owner, cast(:turns as jsonb))
                    on conflict (chat_id) do update set turns = mama_chats.turns || excluded.turns, updated_at = now()
                    where mama_chats.owner = excluded.owner"""),
            {"chat": chat_id, "owner": owner, "turns": json.dumps([turn])},
        )


async def load(owner: str, chat_id: str = "") -> list[dict]:
    """Her saved chats, newest first, or just the one asked for."""
    async with engine.connect() as db:
        rows = await db.execute(
            text("""select chat_id, turns from mama_chats where owner = :owner and (:chat = '' or chat_id = :chat)
                    order by updated_at desc limit 30"""),
            {"owner": owner, "chat": chat_id},
        )
        return [{"id": row.chat_id, "turns": row.turns if isinstance(row.turns, list) else json.loads(row.turns)} for row in rows]


async def delete(owner: str, chat_id: str = "") -> None:
    """Delete one chat, or all of hers."""
    async with engine.begin() as db:
        await db.execute(
            text("delete from mama_chats where owner = :owner and (:chat = '' or chat_id = :chat)"),
            {"owner": owner, "chat": chat_id},
        )
