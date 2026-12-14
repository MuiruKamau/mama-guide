"use client";
import { useState } from "react";

import type { Chat } from "@/lib/chat";
import { pregnancyWeek, type Words } from "@/lib/words";
import { Icon } from "./Icon";

type Props = {
  words: Words;
  chats: Chat[];
  titleOf: (chat: Chat) => string;
  openId: string | null;
  name: string;
  due: string;
  onOpen: (id: string | null) => void;
  onDetails: () => void;
  onHide: () => void;
};

export function Sidebar({ words, chats, titleOf, openId, name, due, onOpen, onDetails, onHide }: Props) {
  const [search, setSearch] = useState<string | null>(null); // null means the search box is closed
  const found = chats.filter((chat) => `${chat.turns[0].question} ${titleOf(chat)}`.toLowerCase().includes((search ?? "").toLowerCase()));
  const pregnancy = pregnancyWeek(due);

  return (
    <>
      <aside className="side" aria-label={words.recents}>
        <div className="brand">
          <b>Mama <span>Guide</span></b>
          <button className="icon-btn" aria-label={words.sidebar} onClick={onHide}><Icon name="panel" /></button>
        </div>
        <button className="nav" onClick={() => onOpen(null)}><Icon name="plus" />{words.newChat}</button>
        <button className="nav" onClick={() => setSearch(search === null ? "" : null)}><Icon name="find" />{words.search}</button>
        {search !== null && (
          <input id="search" type="search" autoFocus aria-label={words.search} value={search} onChange={(event) => setSearch(event.target.value)} />
        )}
        <button className="week" onClick={onDetails}>
          <b>{pregnancy ? `${words.week} ${pregnancy.week}` : words.addDue}</b>
          <span>{pregnancy ? `${words.next} ${pregnancy.nextVisit}` : words.addDueHelp}</span>
        </button>
        <div className="label">{words.recents}</div>
        <div className="recents">
          {chats.length === 0 && <p className="empty">{words.noChats}</p>}
          {found.map((chat) => (
            <button key={chat.id} className={chat.id === openId ? "nav on" : "nav"} onClick={() => onOpen(chat.id)}>
              <span>{titleOf(chat)}</span>
            </button>
          ))}
        </div>
        <div className="me">
          <button className="nav" onClick={onDetails}>
            <span className="face">{(name || "?")[0].toUpperCase()}</span>
            {name || words.myDetails}
          </button>
        </div>
      </aside>
      <div className="scrim" onClick={onHide} />
    </>
  );
}
