"use client";
import { useEffect, useRef, useState } from "react";

import { Composer } from "@/components/Composer";
import { Details } from "@/components/Details";
import { Icon } from "@/components/Icon";
import { Message } from "@/components/Message";
import { Shoes } from "@/components/Shoes";
import { Sidebar } from "@/components/Sidebar";
import { askAgent, deleteChats, listenTo, loadChats, type Chat, type Turn } from "@/lib/chat";
import { useTranslations } from "@/lib/useTranslations";
import { greeting, SUGGESTIONS, WORDS, type Lang } from "@/lib/words";

// Her name, due date and language are kept on this device (localStorage).
// Chats are saved by the backend (when it has a database), under a random id kept in this browser.
const STORE = "mama-guide";
type Saved = { name: string; due: string; lang: Lang };
const NOTHING: Saved = { name: "", due: "", lang: "en" };

function load(): Saved {
  try {
    return { ...NOTHING, ...JSON.parse(localStorage.getItem(STORE) ?? "{}") };
  } catch {
    return NOTHING;
  }
}

export default function Page() {
  const [saved, setSaved] = useState<Saved | null>(null); // null until the browser has loaded it
  const [chats, setChats] = useState<Chat[]>([]);
  const [openId, setOpenId] = useState<string | null>(null);
  const [sidebar, setSidebar] = useState(false);
  const [editing, setEditing] = useState(false);
  const [voiceProblem, setVoiceProblem] = useState<"nothingHeard" | "voiceFailed" | null>(null);
  const thread = useRef<HTMLDivElement>(null);

  const open = chats.find((chat) => chat.id === openId);
  const { show, note, forget } = useTranslations(chats, open, saved?.lang ?? "en");
  const titleOf = (chat: Chat) => show(chat.id, chat.turns[0].question);

  useEffect(() => {
    setSaved(load());
    setSidebar(window.innerWidth > 760);
    loadChats().then((old) => setChats((now) => [...now, ...old.filter((chat) => !now.some((open) => open.id === chat.id))]));
  }, []);
  useEffect(() => {
    thread.current?.scrollTo({ top: thread.current.scrollHeight });
  }, [open?.turns]);
  useEffect(() => {
    if (saved) document.documentElement.lang = saved.lang;
  }, [saved]);

  if (!saved) return null;
  const words = WORDS[saved.lang];
  const { hello, ask } = greeting(words, new Date().getHours());

  function save(changes: Partial<Saved>) {
    const next = { ...saved!, ...changes };
    setSaved(next);
    try {
      localStorage.setItem(STORE, JSON.stringify(next));
    } catch {} // private browsing: it still works until the page is closed
  }

  function switchTo(lang: Lang) {
    if (lang === saved!.lang) return;
    save({ lang });
    setChats((all) => all.map((chat) => ({ ...chat, translate: true })));
  }

  /** Put a new turn in the open chat, or start a chat with it. */
  function addTurn(turn: Turn) {
    const id = openId ?? crypto.randomUUID();
    if (openId) setChats((all) => all.map((chat) => (chat.id === id ? { ...chat, turns: [...chat.turns, turn] } : chat)));
    else setChats((all) => [{ id, turns: [turn] }, ...all]);
    setOpenId(id);
    setVoiceProblem(null);
    return id;
  }

  function replaceTurn(id: string, old: Turn, next: Turn) {
    setChats((all) => all.map((chat) => (chat.id === id ? { ...chat, turns: chat.turns.map((turn) => (turn === old ? next : turn)) } : chat)));
  }

  /** Take back a turn we could not hear, and the chat too if nothing else is in it. */
  function removeTurn(id: string, old: Turn) {
    setChats((all) =>
      all.map((chat) => (chat.id === id ? { ...chat, turns: chat.turns.filter((turn) => turn !== old) } : chat)).filter((chat) => chat.turns.length),
    );
    if (!openId) setOpenId((current) => (current === id ? null : current));
  }

  async function answer(id: string, waiting: Turn) {
    replaceTurn(id, waiting, { ...waiting, reply: await askAgent(id, waiting.question, waiting.spoken) });
  }

  function send(question: string) {
    const waiting: Turn = { question, reply: "waiting" };
    answer(addTurn(waiting), waiting);
  }

  /** Her message shows in the chat at once, then her words replace it. */
  async function sendVoice(recording: Blob, preview: string) {
    const hearing: Turn = { question: preview || words.writing, spoken: true, hearing: true, reply: "waiting" };
    const id = addTurn(hearing);
    const heard = await listenTo(recording);
    if (heard === "failed" || !heard.text) {
      removeTurn(id, hearing);
      setVoiceProblem(heard === "failed" ? "voiceFailed" : "nothingHeard");
      return;
    }
    const waiting: Turn = { question: heard.text, spoken: true, reply: "waiting" };
    replaceTurn(id, hearing, waiting);
    answer(id, waiting);
  }

  function openChat(id: string | null) {
    setOpenId(id);
    if (window.innerWidth <= 760) setSidebar(false);
  }

  function forgetEverything() {
    deleteChats(chats);
    setChats([]);
    forget();
    setOpenId(null);
    setEditing(false);
    localStorage.removeItem(STORE);
    setSaved({ ...NOTHING, lang: saved!.lang });
  }

  return (
    <div className={`app ${open ? "chatting" : ""} ${sidebar ? "" : "side-closed"}`}>
      <Sidebar
        words={words} chats={chats} titleOf={titleOf} openId={openId} name={saved.name} due={saved.due}
        onOpen={openChat} onDetails={() => setEditing(true)} onHide={() => setSidebar(false)}
      />
      <main>
        <header className="top">
          {!sidebar && <button className="icon-btn" aria-label={words.sidebar} onClick={() => setSidebar(true)}><Icon name="panel" /></button>}
          <h1>{open && titleOf(open)}</h1>
          <div className="lang" role="group" aria-label={words.language}>
            <button aria-pressed={saved.lang === "en"} onClick={() => switchTo("en")}>English</button>
            <button aria-pressed={saved.lang === "sw"} onClick={() => switchTo("sw")}>Kiswahili</button>
          </div>
        </header>

        {!open && <Shoes />}
        <div className="stage">
          {open ? (
            <div className="thread" ref={thread}>
              <div className="col" aria-live="polite">
                {open.turns.map((turn, n) => (
                  <Message key={`${open.id}-${saved.lang}-${n}`} chatId={open.id} turn={turn} lang={saved.lang} words={words} show={show} />
                ))}
              </div>
            </div>
          ) : (
            <div className="hello col">
              <h2>{hello}{saved.name && <>, <span>{saved.name}</span></>}</h2>
              <p>{ask}</p>
              {!saved.name && <button className="link" onClick={() => setEditing(true)}>{words.name}</button>}
            </div>
          )}

          <div className="col">
            {note && <p className="status" role="status">{note === "busy" ? words.translating : words.translateFailed}</p>}
            {voiceProblem && <p className="status" role="alert">{words[voiceProblem]}</p>}
            <Composer key={openId ?? "new"} words={words} busy={open?.turns.at(-1)?.reply === "waiting"} onSend={send} onVoice={sendVoice} />
          </div>
          {!open && (
            <div className="chips col">
              {SUGGESTIONS[saved.lang].map((text) => <button key={text} onClick={() => send(text)}>{text}</button>)}
            </div>
          )}
          <p className="note col">{words.note}</p>
        </div>
      </main>

      {editing && (
        <Details
          words={words} name={saved.name} due={saved.due}
          onSave={(name, due) => { save({ name, due }); setEditing(false); }}
          onForget={forgetEverything} onClose={() => setEditing(false)}
        />
      )}
    </div>
  );
}
