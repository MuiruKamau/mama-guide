// Translate old chats when she switches language. This changes what is shown, never what was said:
// the originals stay in the chat, and only the originals are sent to the agent.
import { useEffect, useRef, useState } from "react";

import { translateTexts, type Chat } from "./chat";
import { languageOf, type Lang } from "./words";

type Item = { chatId: string; text: string };
const GROUP = 8; // texts in one request, so a long chat fills in bit by bit

/** Everything in a chat that can be translated. Document names and page numbers are not. */
function textsIn(chat: Chat): Item[] {
  const texts = chat.turns.flatMap(({ question, reply }) =>
    typeof reply === "string" ? [question] : [question, reply.answer, ...reply.sources.map((source) => source.text)],
  );
  return [...new Set(texts)].map((text) => ({ chatId: chat.id, text }));
}

export function useTranslations(chats: Chat[], open: Chat | undefined, lang: Lang) {
  const [done, setDone] = useState<Record<string, string>>({}); // each translation, kept beside its original
  const [notes, setNotes] = useState<Record<string, "busy" | "failed">>({}); // for each chat and language
  const asked = useRef(new Set<string>()); // so that nothing is translated twice

  const key = (item: Item) => `${item.chatId}|${lang}|${item.text}`;

  /** Translate what is missing. Returns false if something had to stay in the original. */
  async function fill(items: Item[], chatId: string): Promise<boolean> {
    const memory = asked.current;
    const missing = items.filter((item) => languageOf(item.text) !== lang && !memory.has(key(item)));
    missing.forEach((item) => memory.add(key(item)));

    const groups = [];
    for (let n = 0; n < missing.length; n += GROUP) groups.push(missing.slice(n, n + GROUP));
    const results = await Promise.all(
      groups.map(async (group) => {
        const translated = await translateTexts(chatId, group.map((item) => item.text), lang);
        if (asked.current !== memory) return true; // she deleted her chats while we waited
        const isDone = (item: Item, n: number) =>
          translated !== null && (translated[n] !== item.text || languageOf(item.text) === "unknown");
        group.forEach((item, n) => !isDone(item, n) && memory.delete(key(item))); // may be tried again later
        if (translated) {
          setDone((old) => ({ ...old, ...Object.fromEntries(group.map((item, n) => [key(item), translated[n]])) }));
        }
        return group.every(isDone);
      }),
    );
    return results.every(Boolean);
  }

  useEffect(() => {
    async function translateChats() {
      if (open?.translate) {
        const name = `${open.id}|${lang}`;
        const items = textsIn(open);
        if (items.some((item) => languageOf(item.text) !== lang && !asked.current.has(key(item)))) {
          const memory = asked.current;
          setNotes((old) => ({ ...old, [name]: "busy" }));
          const ok = await fill(items, open.id);
          if (asked.current !== memory) return;
          setNotes(({ [name]: _, ...old }) => (ok ? old : { ...old, [name]: "failed" }));
        }
      }
      // Then the titles in the sidebar.
      await fill(chats.filter((chat) => chat.translate).map((chat) => ({ chatId: chat.id, text: chat.turns[0].question })), "");
    }
    translateChats();
  }, [open, chats, lang]);

  return {
    /** The text in her language if we have it, otherwise the original. */
    show: (chatId: string, text: string) => (languageOf(text) === lang ? text : done[key({ chatId, text })] ?? text),
    note: open && notes[`${open.id}|${lang}`],
    forget() {
      asked.current = new Set();
      setDone({});
      setNotes({});
    },
  };
}
